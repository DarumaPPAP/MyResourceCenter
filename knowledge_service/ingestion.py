from __future__ import annotations

"""Google Drive source synchronization and derived knowledge records.

The synchronizer stores only normalized, derived records in its runtime state
directory. Original binaries remain in Google Drive and are fetched in memory
for each processing run.
"""

import hashlib
import html
import io
import json
import os
import re
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence


class SourceSyncError(RuntimeError):
    """Safe, operator-facing source synchronization error."""


class UnsupportedSourceError(SourceSyncError):
    pass


DEFAULT_CHUNK_SIZE_CHARACTERS = 3200
DEFAULT_OVERLAP_CHARACTERS = 400
GOOGLE_FOLDER_MIME = "application/vnd.google-apps.folder"


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(*values: Any) -> str:
    return hashlib.sha256(_canonical(values).encode("utf-8")).hexdigest()


def _stable_id(prefix: str, *values: Any) -> str:
    return f"{prefix}-{_digest(*values)[:12].upper()}"


def _drive_acl(file: DriveFile) -> dict[str, list[str]]:
    """Project Drive permissions into server-owned, non-public ACL metadata."""

    subjects: list[str] = []
    domain_scopes: list[str] = []
    saw_permission = False
    for permission in file.permissions:
        role = str(permission.get("role") or "").casefold()
        if role not in {"reader", "commenter", "writer", "organizer", "fileorganizer", "owner"}:
            continue
        saw_permission = True
        email = str(permission.get("emailAddress") or "").strip().casefold()
        if email and email not in subjects:
            subjects.append(email)
        permission_type = str(permission.get("type") or "").casefold()
        domain = str(permission.get("domain") or "").strip().casefold()
        if permission_type == "domain" and domain:
            scope = f"drive:domain:{domain}"
            if scope not in domain_scopes:
                domain_scopes.append(scope)
    if domain_scopes:
        scopes = list(domain_scopes)
        if subjects:
            # Drive permissions are additive: an explicitly shared external
            # user remains valid even when a domain permission is also present.
            scopes.append("knowledge:read")
        return {"allow_subjects": subjects, "allow_scopes": scopes}
    if subjects:
        return {"allow_subjects": subjects, "allow_scopes": ["knowledge:read"]}
    return {"allow_subjects": [], "allow_scopes": ["knowledge:read"] if not saw_permission else ["drive:public"]}


def _clean_text(value: str) -> str:
    value = html.unescape(value).replace("\r\n", "\n").replace("\r", "\n")
    value = re.sub(r"[ \t]+\n", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


@dataclass(frozen=True)
class DriveFile:
    file_id: str
    name: str
    mime_type: str
    modified_time: str
    version: str | None = None
    md5_checksum: str | None = None
    web_view_link: str | None = None
    trashed: bool = False
    permissions: tuple[Mapping[str, Any], ...] = ()
    parents: tuple[str, ...] | None = None

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "DriveFile":
        file_id = str(payload.get("id") or "").strip()
        name = str(payload.get("name") or file_id).strip()
        mime_type = str(payload.get("mimeType") or "application/octet-stream").strip()
        if not file_id:
            raise SourceSyncError("Drive file did not include an id")
        raw_permissions = payload.get("permissions") or ()
        permissions = tuple(item for item in raw_permissions if isinstance(item, Mapping))
        raw_parents = payload.get("parents")
        parents = (
            tuple(str(item).strip() for item in raw_parents if str(item).strip())
            if isinstance(raw_parents, (list, tuple))
            else None
        )
        return cls(
            file_id=file_id,
            name=name,
            mime_type=mime_type,
            modified_time=str(payload.get("modifiedTime") or ""),
            version=str(payload["version"]) if payload.get("version") is not None else None,
            md5_checksum=str(payload["md5Checksum"]) if payload.get("md5Checksum") else None,
            web_view_link=str(payload["webViewLink"]) if payload.get("webViewLink") else None,
            trashed=bool(payload.get("trashed", False)),
            permissions=permissions,
            parents=parents,
        )

    @property
    def source_revision(self) -> str:
        return "drive:" + _digest(
            self.file_id,
            self.version,
            self.modified_time,
            self.md5_checksum,
        )[:24]

    @property
    def source_uri(self) -> str:
        return self.web_view_link or f"https://drive.google.com/file/d/{self.file_id}/view"

    @property
    def is_folder(self) -> bool:
        return self.mime_type == GOOGLE_FOLDER_MIME


class DriveClient(Protocol):
    def get_start_page_token(self) -> str:
        ...

    def list_files(self, folder_id: str, page_token: str | None = None) -> tuple[list[DriveFile], str | None]:
        ...

    def list_changes(self, page_token: str) -> tuple[list[DriveFile], str | None]:
        ...

    def download(self, file: DriveFile) -> bytes:
        ...


class GoogleServiceAccountTokenProvider:
    """Refresh a Google service-account token without persisting it."""

    def __init__(self, credentials_path: str, *, scopes: Sequence[str] | None = None) -> None:
        if not credentials_path:
            raise ValueError("Google credentials path is required")
        try:
            from google.auth.transport.requests import Request
            from google.oauth2 import service_account
        except ImportError as error:
            raise SourceSyncError("google-auth dependency is unavailable") from error
        self._request_type = Request
        self._credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=list(scopes or ("https://www.googleapis.com/auth/drive.readonly",)),
        )
        self._lock = threading.Lock()

    def __call__(self) -> str:
        with self._lock:
            if not self._credentials.valid or self._credentials.expired:
                self._credentials.refresh(self._request_type())
            token = str(self._credentials.token or "")
            if not token:
                raise SourceSyncError("Google credential refresh returned no access token")
            return token


class GoogleDriveRestClient:
    """Minimal Drive v3 client using a caller-provided short-lived token."""

    API_ROOT = "https://www.googleapis.com/drive/v3"
    GOOGLE_DOC_MIMES = frozenset(
        {
            "application/vnd.google-apps.document",
            "application/vnd.google-apps.presentation",
            "application/vnd.google-apps.spreadsheet",
        }
    )

    def __init__(
        self,
        access_token: str | Callable[[], str],
        *,
        api_root: str | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        if not access_token:
            raise ValueError("Google Drive access token is required")
        self._token_source = access_token
        self.api_root = (api_root or self.API_ROOT).rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    @classmethod
    def from_environment(cls) -> "GoogleDriveRestClient":
        access_token = os.environ.get("GOOGLE_DRIVE_ACCESS_TOKEN", "").strip()
        if access_token:
            return cls(access_token)
        credentials_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        if credentials_path:
            return cls(GoogleServiceAccountTokenProvider(credentials_path))
        raise SourceSyncError(
            "GOOGLE_DRIVE_ACCESS_TOKEN or GOOGLE_APPLICATION_CREDENTIALS is required"
        )

    def _access_token(self) -> str:
        token = self._token_source() if callable(self._token_source) else self._token_source
        if not token:
            raise SourceSyncError("Google Drive token source returned no token")
        return token

    def _get_json(self, path: str, params: Mapping[str, Any]) -> Mapping[str, Any]:
        query = urllib.parse.urlencode(
            [(key, value) for key, value in params.items() if value is not None],
            doseq=True,
        )
        request = urllib.request.Request(
            f"{self.api_root}/{path.lstrip('/')}?{query}",
            headers={
                "Authorization": f"Bearer {self._access_token()}",
                "Accept": "application/json",
            },
            method="GET",
        )
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if not isinstance(payload, Mapping):
                    raise SourceSyncError("Google Drive returned a non-object response")
                return payload
            except SourceSyncError:
                raise
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
                last_error = error
                if attempt >= self.max_retries:
                    break
        raise SourceSyncError("Google Drive request failed") from last_error

    def list_files(self, folder_id: str, page_token: str | None = None) -> tuple[list[DriveFile], str | None]:
        query = f"'{folder_id}' in parents and trashed = false"
        payload = self._get_json(
            "files",
            {
                "q": query,
                "pageToken": page_token,
                "pageSize": 1000,
                "orderBy": "modifiedTime",
                "includeItemsFromAllDrives": "true",
                "supportsAllDrives": "true",
                "fields": "nextPageToken,files(id,name,mimeType,modifiedTime,version,md5Checksum,webViewLink,trashed,parents,permissions(id,type,emailAddress,role,domain))",
            },
        )
        files = [DriveFile.from_payload(item) for item in payload.get("files", []) if isinstance(item, Mapping)]
        return files, str(payload["nextPageToken"]) if payload.get("nextPageToken") else None

    def get_start_page_token(self) -> str:
        payload = self._get_json(
            "changes/startPageToken",
            {"supportsAllDrives": "true"},
        )
        token = payload.get("startPageToken")
        if not token:
            raise SourceSyncError("Google Drive did not return a start page token")
        return str(token)

    def list_changes(self, page_token: str) -> tuple[list[DriveFile], str | None]:
        payload = self._get_json(
            "changes",
            {
                "pageToken": page_token,
                "pageSize": 1000,
                "includeRemoved": "true",
                "supportsAllDrives": "true",
                "includeItemsFromAllDrives": "true",
                "fields": "nextPageToken,newStartPageToken,changes(fileId,removed,file(id,name,mimeType,modifiedTime,version,md5Checksum,webViewLink,trashed,parents,permissions(id,type,emailAddress,role,domain)))",
            },
        )
        files: list[DriveFile] = []
        for item in payload.get("changes", []):
            if not isinstance(item, Mapping):
                continue
            if item.get("removed") and item.get("fileId"):
                files.append(
                    DriveFile(
                        file_id=str(item["fileId"]),
                        name=str(item["fileId"]),
                        mime_type="application/octet-stream",
                        modified_time="",
                        trashed=True,
                    )
                )
                continue
            file_payload = item.get("file")
            if isinstance(file_payload, Mapping):
                files.append(DriveFile.from_payload(file_payload))
        next_token = payload.get("nextPageToken") or payload.get("newStartPageToken")
        return files, str(next_token) if next_token else None

    def download(self, file: DriveFile) -> bytes:
        if file.mime_type in self.GOOGLE_DOC_MIMES:
            export_type = "text/plain"
            path = f"files/{urllib.parse.quote(file.file_id, safe='')}/export"
            params = {"mimeType": export_type}
        else:
            path = f"files/{urllib.parse.quote(file.file_id, safe='')}"
            params = {"alt": "media", "supportsAllDrives": "true"}
        query = urllib.parse.urlencode(params)
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            request = urllib.request.Request(
                f"{self.api_root}/{path}?{query}",
                headers={"Authorization": f"Bearer {self._access_token()}"},
                method="GET",
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    return response.read()
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as error:
                last_error = error
                if attempt >= self.max_retries:
                    break
        raise SourceSyncError("Google Drive file download failed") from last_error


@dataclass(frozen=True)
class NormalizedSourceUnit:
    source_unit_id: str
    unit_type: str
    ordinal: int
    heading_path: tuple[str, ...]
    text: str
    source_locator: str
    extraction_quality: str = "high"


@dataclass(frozen=True)
class DerivedChunk:
    chunk_id: str
    document_id: str
    title: str
    content: str
    heading: str
    source_units: tuple[str, ...]
    source_uri: str
    drive_file_id: str
    source_revision: str
    workspace_path: str
    evidence_id: str
    content_hash: str
    domains: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    visibility: str = "project"
    allow_subjects: tuple[str, ...] = ()
    allow_scopes: tuple[str, ...] = ("knowledge:read",)
    projects: tuple[str, ...] = ("*",)

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "title": self.title,
            "content": self.content,
            "heading": self.heading,
            "source_units": list(self.source_units),
            "source_uri": self.source_uri,
            "drive_file_id": self.drive_file_id,
            "source_revision": self.source_revision,
            "workspace_path": self.workspace_path,
            "evidence_id": self.evidence_id,
            "content_hash": self.content_hash,
            "domains": list(self.domains),
            "topics": list(self.topics),
            "tags": list(self.tags),
            "visibility": self.visibility,
            "allow_subjects": list(self.allow_subjects),
            "allow_scopes": list(self.allow_scopes),
            "projects": list(self.projects),
        }


def parse_source_units(file: DriveFile, content: bytes) -> list[NormalizedSourceUnit]:
    """Parse supported formats without persisting the Original binary."""

    if file.mime_type == "application/pdf" or file.name.casefold().endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as error:
            raise UnsupportedSourceError("PDF parser dependency is unavailable") from error
        units: list[NormalizedSourceUnit] = []
        for ordinal, page in enumerate(PdfReader(io.BytesIO(content)).pages, start=1):
            text = _clean_text(page.extract_text() or "")
            if not text:
                continue
            units.append(
                NormalizedSourceUnit(
                    source_unit_id=_stable_id("UNIT", file.file_id, file.source_revision, "page", ordinal, text),
                    unit_type="page",
                    ordinal=ordinal,
                    heading_path=(),
                    text=text,
                    source_locator=f"page:{ordinal}",
                    extraction_quality="high",
                )
            )
        if not units:
            raise UnsupportedSourceError("PDF contained no extractable text")
        return units

    if file.mime_type == "application/vnd.openxmlformats-officedocument.presentationml.presentation" or file.name.casefold().endswith(".pptx"):
        try:
            from pptx import Presentation
        except ImportError as error:
            raise UnsupportedSourceError("PPTX parser dependency is unavailable") from error
        units = []
        presentation = Presentation(io.BytesIO(content))
        for ordinal, slide in enumerate(presentation.slides, start=1):
            slide_text = _clean_text("\n".join(shape.text for shape in slide.shapes if hasattr(shape, "text")))
            if slide_text:
                units.append(
                    NormalizedSourceUnit(
                        source_unit_id=_stable_id("UNIT", file.file_id, file.source_revision, "slide", ordinal, slide_text),
                        unit_type="slide",
                        ordinal=ordinal,
                        heading_path=(),
                        text=slide_text,
                        source_locator=f"slide:{ordinal}",
                        extraction_quality="high",
                    )
                )
            notes_text = ""
            try:
                notes_frame = slide.notes_slide.notes_text_frame
                notes_text = _clean_text(notes_frame.text or "") if notes_frame is not None else ""
            except (AttributeError, IndexError, ValueError):
                notes_text = ""
            if notes_text:
                units.append(
                    NormalizedSourceUnit(
                        source_unit_id=_stable_id("UNIT", file.file_id, file.source_revision, "notes", ordinal, notes_text),
                        unit_type="notes",
                        ordinal=ordinal,
                        heading_path=(),
                        text=notes_text,
                        source_locator=f"notes:{ordinal}",
                        extraction_quality="high",
                    )
                )
        if not units:
            raise UnsupportedSourceError("PPTX contained no extractable text")
        return units

    if file.mime_type.startswith("text/") or file.name.casefold().endswith((".md", ".txt", ".html", ".json")) or file.mime_type in {
        "application/vnd.google-apps.document",
        "application/vnd.google-apps.presentation",
        "application/vnd.google-apps.spreadsheet",
    }:
        text = _clean_text(content.decode("utf-8"))
        if not text:
            raise UnsupportedSourceError("source contained no text")
        blocks = [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]
        units = []
        offset = 0
        heading_path: tuple[str, ...] = ()
        for ordinal, block in enumerate(blocks, start=1):
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", block.splitlines()[0])
            if heading_match:
                heading_path = (heading_match.group(2).strip(),)
            source_locator = f"block:{ordinal}"
            units.append(
                NormalizedSourceUnit(
                    source_unit_id=_stable_id("UNIT", file.file_id, file.source_revision, "block", ordinal, block),
                    unit_type="section",
                    ordinal=ordinal,
                    heading_path=heading_path,
                    text=block,
                    source_locator=source_locator,
                    extraction_quality="high",
                )
            )
            offset += len(block)
        return units

    raise UnsupportedSourceError(f"unsupported source format: {file.mime_type}")


def chunk_source_units(
    file: DriveFile,
    units: Sequence[NormalizedSourceUnit],
    *,
    chunk_size_characters: int = DEFAULT_CHUNK_SIZE_CHARACTERS,
    overlap_characters: int = DEFAULT_OVERLAP_CHARACTERS,
) -> list[DerivedChunk]:
    if chunk_size_characters < 256:
        raise ValueError("chunk_size_characters must be at least 256")
    if overlap_characters < 0 or overlap_characters >= chunk_size_characters:
        raise ValueError("overlap_characters must be smaller than chunk_size_characters")
    document_id = _stable_id("DOC", file.file_id)
    chunks: list[DerivedChunk] = []
    for unit in units:
        text = unit.text
        start = 0
        ordinal = 0
        while start < len(text):
            end = min(len(text), start + chunk_size_characters)
            piece = text[start:end].strip()
            if piece:
                evidence_id = _stable_id("EVD", document_id, file.source_revision, unit.source_unit_id, ordinal, piece)
                chunks.append(
                    DerivedChunk(
                        chunk_id=_stable_id("CHK", evidence_id),
                        document_id=document_id,
                        title=file.name,
                        content=piece,
                        heading=" / ".join(unit.heading_path) or unit.unit_type,
                        source_units=(unit.source_locator,),
                        source_uri=file.source_uri,
                        drive_file_id=file.file_id,
                        source_revision=file.source_revision,
                        workspace_path=f"runtime/knowledge/{document_id}",
                        evidence_id=evidence_id,
                        content_hash="sha256:" + hashlib.sha256(piece.encode("utf-8")).hexdigest(),
                    )
                )
            if end >= len(text):
                break
            start = end - overlap_characters
            ordinal += 1
    return chunks


class JsonRuntimeStore:
    """Atomic JSON state store for derived runtime records."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.path = directory / "knowledge-runtime.json"

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"schema_version": 1, "files": {}, "change_cursor": None}
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise SourceSyncError("runtime knowledge state is unreadable") from error
        if not isinstance(value, dict) or not isinstance(value.get("files", {}), dict):
            raise SourceSyncError("runtime knowledge state has an invalid shape")
        return value

    def save(self, value: Mapping[str, Any]) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(prefix=".knowledge-runtime-", suffix=".json", dir=self.directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, self.path)
        finally:
            if os.path.exists(temporary_name):
                os.unlink(temporary_name)


@dataclass(frozen=True)
class SyncRunResult:
    run_id: str
    mode: str
    source_revision: str
    changed_count: int
    unchanged_count: int
    deleted_count: int
    failed_count: int
    blocked_count: int
    status: str
    duration_ms: int
    started_at: str
    finished_at: str


class KnowledgeSyncEngine:
    def __init__(
        self,
        client: DriveClient,
        *,
        source_folder_id: str,
        store: JsonRuntimeStore,
        chunk_size_characters: int = DEFAULT_CHUNK_SIZE_CHARACTERS,
        overlap_characters: int = DEFAULT_OVERLAP_CHARACTERS,
    ) -> None:
        if not source_folder_id:
            raise ValueError("source_folder_id is required")
        self.client = client
        self.source_folder_id = source_folder_id
        self.store = store
        self.chunk_size_characters = chunk_size_characters
        self.overlap_characters = overlap_characters

    def _discover(
        self,
        state: Mapping[str, Any],
        mode: str,
    ) -> tuple[list[DriveFile], str | None, tuple[str, ...], dict[str, tuple[str, ...]]]:
        if mode == "incremental" and state.get("change_cursor"):
            files, next_cursor = self.client.list_changes(str(state["change_cursor"]))
            raw_folder_ids = state.get("source_folder_ids") or ()
            if isinstance(raw_folder_ids, str):
                raw_folder_ids = (raw_folder_ids,)
            folder_ids = {
                str(folder_id).strip()
                for folder_id in raw_folder_ids
                if str(folder_id).strip()
            }
            folder_ids.add(self.source_folder_id)
            raw_folder_parents = state.get("source_folder_parents") or {}
            folder_parent_ids: dict[str, tuple[str, ...]] = {}
            if isinstance(raw_folder_parents, Mapping):
                for folder_id, parents in raw_folder_parents.items():
                    if isinstance(parents, str):
                        parents = (parents,)
                    if not isinstance(parents, Sequence):
                        parents = ()
                    normalized = tuple(sorted({str(parent).strip() for parent in parents if str(parent).strip()}))
                    folder_parent_ids[str(folder_id).strip()] = normalized
            folder_parent_ids.setdefault(self.source_folder_id, ())
            return files, next_cursor, tuple(sorted(folder_ids)), folder_parent_ids
        initial_cursor = None
        if hasattr(self.client, "get_start_page_token"):
            initial_cursor = self.client.get_start_page_token()
        discovered_files: dict[str, DriveFile] = {}
        folder_ids: set[str] = set()
        folder_parent_ids: dict[str, tuple[str, ...]] = {self.source_folder_id: ()}
        pending_folder_ids = [self.source_folder_id]
        while pending_folder_ids:
            folder_id = pending_folder_ids.pop(0)
            if folder_id in folder_ids:
                continue
            folder_ids.add(folder_id)
            page_token: str | None = None
            while True:
                page, page_token = self.client.list_files(folder_id, page_token)
                for file in page:
                    if file.is_folder:
                        folder_parent_ids[file.file_id] = tuple(file.parents or (folder_id,))
                        if file.file_id not in folder_ids and file.file_id not in pending_folder_ids:
                            pending_folder_ids.append(file.file_id)
                    else:
                        discovered_files[file.file_id] = file
                if not page_token:
                    break
        return (
            [discovered_files[file_id] for file_id in sorted(discovered_files)],
            initial_cursor or state.get("change_cursor"),
            tuple(sorted(folder_ids)),
            folder_parent_ids,
        )

    def _resolve_incremental_source_folders(
        self,
        files: Sequence[DriveFile],
        known_folder_ids: set[str],
        known_folder_parents: Mapping[str, Any] | None = None,
    ) -> tuple[set[str], dict[str, tuple[str, ...]], set[str], int]:
        """Update the registered folder closure from folder changes.

        Drive's changes feed is global, so a changed nested folder can add or
        remove an entire subtree from the registered source. Unknown parent
        metadata on a known folder is treated as a fail-closed removal.
        """

        scope = set(known_folder_ids)
        scope.add(self.source_folder_id)
        folder_parent_ids: dict[str, tuple[str, ...]] = {self.source_folder_id: ()}
        for folder_id in scope:
            raw_parents = (known_folder_parents or {}).get(folder_id, ())
            if isinstance(raw_parents, str):
                raw_parents = (raw_parents,)
            if not isinstance(raw_parents, Sequence):
                raw_parents = ()
            folder_parent_ids[folder_id] = tuple(
                sorted({str(parent).strip() for parent in raw_parents if str(parent).strip()})
            )
        removed: set[str] = set()
        blocked = 0
        blocked_folder_ids: set[str] = set()
        folder_changes = {
            file.file_id: file
            for file in files
            if file.is_folder or file.file_id in scope
        }

        def remove_subtree(folder_id: str) -> set[str]:
            pending = [folder_id]
            removed_now: set[str] = set()
            while pending:
                current = pending.pop()
                if current in removed_now or current == self.source_folder_id:
                    continue
                removed_now.add(current)
                for child_id, parents in folder_parent_ids.items():
                    if child_id not in removed_now and any(parent in removed_now for parent in parents):
                        pending.append(child_id)
            for current in removed_now:
                scope.discard(current)
                folder_parent_ids.pop(current, None)
            removed.update(removed_now)
            return removed_now

        changed = True
        while changed:
            changed = False
            for file in sorted(folder_changes.values(), key=lambda item: item.file_id):
                if file.file_id == self.source_folder_id:
                    if file.trashed:
                        blocked += 1
                    continue
                if file.trashed:
                    if file.file_id in scope:
                        changed = bool(remove_subtree(file.file_id)) or changed
                    continue
                in_scope = file.parents is not None and any(parent in scope for parent in file.parents)
                if in_scope:
                    if file.file_id not in scope:
                        scope.add(file.file_id)
                        changed = True
                    normalized_parents = tuple(sorted(set(file.parents)))
                    if folder_parent_ids.get(file.file_id) != normalized_parents:
                        folder_parent_ids[file.file_id] = normalized_parents
                        changed = True
                elif file.file_id in scope:
                    removed_now = remove_subtree(file.file_id)
                    if file.parents is None and file.file_id not in blocked_folder_ids:
                        blocked_folder_ids.add(file.file_id)
                        blocked += 1
                    changed = bool(removed_now) or changed
        return scope, folder_parent_ids, removed, blocked

    def sync(self, *, mode: str = "incremental") -> SyncRunResult:
        if mode not in {"full", "incremental"}:
            raise ValueError("mode must be full or incremental")
        started = time.perf_counter()
        started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        state = self.store.load()
        files, next_cursor, discovered_folder_ids, discovered_folder_parents = self._discover(state, mode)
        runtime_files = dict(state.get("files") or {})
        run_id = f"sync-{uuid.uuid4().hex}"
        changed = unchanged = deleted = failed = blocked = 0
        source_folder_ids = set(discovered_folder_ids)
        source_folder_parents = dict(discovered_folder_parents)

        if mode == "incremental":
            source_folder_ids, source_folder_parents, removed_folder_ids, folder_blocked = self._resolve_incremental_source_folders(
                files,
                source_folder_ids,
                source_folder_parents,
            )
            blocked += folder_blocked
            if removed_folder_ids:
                for file_id, previous in list(runtime_files.items()):
                    parent_ids = {
                        str(parent_id).strip()
                        for parent_id in (previous.get("parent_ids") or ())
                        if str(parent_id).strip()
                    }
                    if parent_ids.intersection(removed_folder_ids):
                        del runtime_files[file_id]
                        deleted += 1

        if mode == "full":
            # A successful full listing is authoritative for the registered
            # source folder. Remove runtime records that no longer appear so
            # deleted or moved Drive files cannot remain searchable forever.
            discovered_ids = {file.file_id for file in files if not file.trashed}
            for file_id in set(runtime_files) - discovered_ids:
                del runtime_files[file_id]
                deleted += 1

        for file in files:
            if file.is_folder:
                continue
            previous = runtime_files.get(file.file_id)
            if file.trashed:
                if file.file_id in runtime_files:
                    del runtime_files[file.file_id]
                    deleted += 1
                continue
            if file.parents is None:
                # A changes response without parents cannot prove that the
                # file belongs to the registered source. Fail closed rather
                # than silently adding an unscoped document.
                blocked += 1
                if file.file_id in runtime_files:
                    del runtime_files[file.file_id]
                    deleted += 1
                continue
            if not any(parent in source_folder_ids for parent in file.parents):
                # The Drive changes feed is not folder-scoped. Enforce the
                # registered /Sources boundary before downloading or indexing
                # a changed file.
                if file.file_id in runtime_files:
                    del runtime_files[file.file_id]
                    deleted += 1
                continue
            if previous and previous.get("source_revision") == file.source_revision and previous.get("status") == "READY":
                unchanged += 1
                continue
            try:
                raw_content = self.client.download(file)
                units = parse_source_units(file, raw_content)
                chunks = chunk_source_units(
                    file,
                    units,
                    chunk_size_characters=self.chunk_size_characters,
                    overlap_characters=self.overlap_characters,
                )
                if not chunks:
                    raise UnsupportedSourceError("source produced no chunks")
                acl = _drive_acl(file)
                chunk_payloads = []
                for chunk in chunks:
                    payload = chunk.to_dict()
                    payload["allow_subjects"] = list(acl["allow_subjects"])
                    payload["allow_scopes"] = list(acl["allow_scopes"])
                    chunk_payloads.append(payload)
                runtime_files[file.file_id] = {
                    "status": "READY",
                    "file_id": file.file_id,
                    "name": file.name,
                    "mime_type": file.mime_type,
                    "source_revision": file.source_revision,
                    "source_uri": file.source_uri,
                    "modified_time": file.modified_time,
                    "parent_ids": list(file.parents),
                    "document_id": chunks[0].document_id,
                    "chunks": chunk_payloads,
                    "acl": acl,
                    "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
                changed += 1
            except UnsupportedSourceError as error:
                blocked += 1
                if previous:
                    previous = dict(previous)
                    previous["status"] = "BLOCKED_ORIGINAL_UNREADABLE"
                    previous["last_error_code"] = "ORIGINAL_UNREADABLE"
                    previous["last_error_message_safe"] = str(error)
                    runtime_files[file.file_id] = previous
            except (SourceSyncError, OSError, UnicodeError) as error:
                failed += 1
                if previous:
                    previous = dict(previous)
                    previous["status"] = "FETCH_FAILED"
                    previous["last_error_code"] = "BACKEND_PARTIAL_FAILURE"
                    previous["last_error_message_safe"] = str(error)
                    runtime_files[file.file_id] = previous

        source_revisions = sorted(
            str(item.get("source_revision"))
            for item in runtime_files.values()
            if isinstance(item, Mapping) and item.get("status") == "READY"
        )
        aggregate_revision = "src-" + _digest(source_revisions)[:16].upper()
        finished_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        next_state = {
            "schema_version": 1,
            "source_folder_id": self.source_folder_id,
            "source_folder_ids": sorted(source_folder_ids),
            "source_folder_parents": {
                folder_id: list(source_folder_parents[folder_id])
                for folder_id in sorted(source_folder_parents)
                if folder_id in source_folder_ids
            },
            "change_cursor": next_cursor,
            "last_run_id": run_id,
            "last_run_mode": mode,
            "last_run_status": "FAILED" if failed else ("BLOCKED" if blocked else "READY"),
            "last_run_at": finished_at,
            "last_run_started_at": started_at,
            "last_run_finished_at": finished_at,
            "last_run_duration_ms": max(0, int((time.perf_counter() - started) * 1000)),
            "last_run_changed_count": changed,
            "last_run_unchanged_count": unchanged,
            "last_run_deleted_count": deleted,
            "last_run_failed_count": failed,
            "last_run_blocked_count": blocked,
            "current_source_revision": aggregate_revision,
            "files": runtime_files,
        }
        if not failed and not blocked:
            next_state["last_successful_sync_at"] = next_state["last_run_at"]
        elif state.get("last_successful_sync_at"):
            next_state["last_successful_sync_at"] = state["last_successful_sync_at"]
        self.store.save(next_state)
        status = "FAILED" if failed else ("PARTIAL" if blocked else "READY")
        return SyncRunResult(
            run_id=run_id,
            mode=mode,
            source_revision=aggregate_revision,
            changed_count=changed,
            unchanged_count=unchanged,
            deleted_count=deleted,
            failed_count=failed,
            blocked_count=blocked,
            status=status,
            duration_ms=int(next_state["last_run_duration_ms"]),
            started_at=started_at,
            finished_at=finished_at,
        )


def load_runtime_chunks_from_state(state: Mapping[str, Any]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for item in state.get("files", {}).values():
        if not isinstance(item, Mapping) or item.get("status") != "READY":
            continue
        raw_chunks = item.get("chunks") or []
        chunks.extend(dict(chunk) for chunk in raw_chunks if isinstance(chunk, Mapping))
    return chunks


def load_runtime_chunks(state_dir: Path) -> list[dict[str, Any]]:
    return load_runtime_chunks_from_state(JsonRuntimeStore(state_dir).load())
