from __future__ import annotations

"""Existing-index adapter used by the Knowledge/RAG application service."""

import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable, Mapping

from .contracts import KnowledgeContractError, KnowledgeScope, KnowledgeSearchRequest


ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = ROOT / "tools"
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from generate_evidence_index import build_evidence_index  # noqa: E402
from generate_search_index import build_search_index  # noqa: E402
from knowledge_index import CATALOG, load_json  # noqa: E402


TOKEN_RE = re.compile(r"[A-Za-z0-9_+#.-]+|[\u3040-\u30ff\u3400-\u9fff]+")
SUPPORTED_PROFILES = frozenset({"agent_grounding_v1", "lexical_baseline_v1"})
INDEX_STATES = frozenset({"READY", "STALE", "REBUILDING", "UNAVAILABLE", "BLOCKED_ORIGINAL_UNREADABLE", "VALIDATION_FAILED"})
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "as", "at", "by", "for", "from", "in", "is", "it", "no", "of", "on",
        "or", "source", "that", "the", "this", "to", "with",
    }
)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256(value: Any) -> str:
    return "sha256:" + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _tokens(value: str) -> tuple[str, ...]:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return tuple(token for token in TOKEN_RE.findall(normalized) if token not in _STOPWORDS)


def _values(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(str(item) for item in value if isinstance(item, (str, int, float)))


def _casefold_set(values: Iterable[str]) -> set[str]:
    return {unicodedata.normalize("NFKC", value).casefold() for value in values if value}


def _source_revision(source: Mapping[str, Any], state: Mapping[str, Any] | None = None) -> str:
    """Use source-provided revision fields, with a deterministic metadata fallback."""

    for record in (state or {}, source):
        for key in (
            "sourceRevision",
            "source_revision",
            "modifiedTime",
            "modified_time",
            "lastModified",
            "etag",
            "contentHash",
            "content_hash",
        ):
            value = record.get(key)
            if value:
                return str(value)
    return _sha256(
        {
            "drive_file_id": source.get("driveFileId"),
            "file_name": source.get("fileName"),
            "type": source.get("type"),
        }
    )


def _load_json_if_exists(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return load_json(path)


class KnowledgeIndexAdapter:
    """Build a deterministic, read-only lexical projection of Evidence workspaces."""

    def __init__(
        self,
        root: Path = ROOT,
        *,
        evidence_index: dict[str, Any] | None = None,
        search_index: dict[str, Any] | None = None,
        access_policy_path: Path | None = None,
        state_path: Path | None = None,
    ) -> None:
        self.root = root.resolve()
        self.catalog = self.root / "catalog"
        self.access_policy_path = access_policy_path or self.catalog / "knowledge-access.json"
        self.state_path = state_path or self.catalog / "knowledge-index-state.json"
        self._evidence_input = evidence_index
        self._search_input = search_index
        self._chunks: list[dict[str, Any]] = []
        self._documents: dict[str, dict[str, Any]] = {}
        self._policy: dict[str, Any] = {}
        self._source_snapshots: list[dict[str, Any]] = []
        self._evidence_revisions: list[dict[str, str]] = []
        self.index_revision = ""
        self.state = "UNAVAILABLE"
        self.source_sync_state = "unknown"
        self._build()

    def _build(self) -> None:
        evidence_index = self._evidence_input or build_evidence_index()
        search_index = self._search_input or build_search_index(evidence_index)
        self._policy = _load_json_if_exists(self.access_policy_path, {})
        if not isinstance(self._policy, dict):
            raise ValueError("knowledge access policy must be an object")

        originals = _load_json_if_exists(self.catalog / "originals.json", [])
        original_by_drive = {
            str(item.get("driveId")): item
            for item in originals
            if isinstance(item, dict) and item.get("driveId")
        }
        evidence_documents = {
            str(item.get("documentId")): item
            for item in evidence_index.get("documents", [])
            if isinstance(item, dict) and item.get("documentId")
        }

        source_snapshots: list[dict[str, Any]] = []
        evidence_revisions: list[dict[str, str]] = []
        for document_id in sorted(evidence_documents):
            document = evidence_documents[document_id]
            source = document.get("source") if isinstance(document.get("source"), dict) else {}
            state = self._load_document_state(document)
            source_revision = _source_revision(source, state)
            evidence_revision = _sha256(
                {
                    "document_id": document_id,
                    "title": document.get("title"),
                    "source": source,
                    "evidence": document.get("evidence", []),
                    "state": state.get("coverage", {}) if isinstance(state, dict) else {},
                }
            )
            source_snapshots.append({"document_id": document_id, "source_revision": source_revision})
            evidence_revisions.append({"document_id": document_id, "evidence_revision": evidence_revision})

            drive_id = str(source.get("driveFileId") or "")
            original = original_by_drive.get(drive_id, {})
            source_uri = str(original.get("url") or f"https://drive.google.com/file/d/{drive_id}/view")
            title = str(document.get("title") or source.get("fileName") or document_id)
            source_type = str(source.get("type") or "").upper()
            document_policy = self._policy_for_document(document_id)
            self._documents[document_id] = {
                "document_id": document_id,
                "title": title,
                "source_uri": source_uri,
                "drive_file_id": drive_id,
                "source_revision": source_revision,
                "evidence_revision": evidence_revision,
                "workspace_path": str(document.get("workspacePath") or ""),
                "source_type": source_type,
                "visibility": document_policy["visibility"],
                "allow_subjects": document_policy["allow_subjects"],
                "allow_scopes": document_policy["allow_scopes"],
                "projects": document_policy["projects"],
            }

        raw_chunks = search_index.get("chunks", []) if isinstance(search_index, dict) else []
        if not isinstance(raw_chunks, list):
            raise ValueError("search index chunks must be an array")

        chunks_by_document: dict[str, list[dict[str, Any]]] = {}
        for raw in raw_chunks:
            if not isinstance(raw, dict):
                continue
            document_id = str(raw.get("documentId") or "")
            document = self._documents.get(document_id)
            if document is None:
                continue
            evidence_id = str((raw.get("evidence") or [""])[0] or "")
            source_units = tuple(f"{('slide' if document['source_type'] == 'PPTX' else 'page')}:{unit}" for unit in _values(raw.get("sourceUnits")))
            content = str(raw.get("summary") or "").strip()
            chunk = {
                "chunk_id": str(raw.get("chunkId") or ""),
                "document_id": document_id,
                "title": document["title"],
                "content": content,
                "heading": str(raw.get("heading") or "evidence"),
                "source_uri": document["source_uri"],
                "drive_file_id": document["drive_file_id"],
                "source_revision": document["source_revision"],
                "source_units": source_units,
                "domains": tuple(str(item) for item in raw.get("domains", []) if item is not None),
                "topics": tuple(str(item) for item in raw.get("topics", []) if item is not None),
                "tags": tuple(str(item) for item in raw.get("tags", []) if item is not None),
                "projects": tuple(document["projects"]),
                "visibility": document["visibility"],
                "allow_subjects": tuple(document["allow_subjects"]),
                "allow_scopes": tuple(document["allow_scopes"]),
                "workspace_path": document["workspace_path"],
                "evidence_id": evidence_id,
                "relation_refs": (),
                "source_type": document["source_type"],
            }
            if not chunk["chunk_id"] or not chunk["content"] or not chunk["evidence_id"]:
                # Keep malformed data visible to the service so it can fail
                # closed with PROVENANCE_INCOMPLETE instead of silently
                # returning an untraceable result.
                chunk["provenance_incomplete"] = True
            self._chunks.append(chunk)
            chunks_by_document.setdefault(document_id, []).append(chunk)

        for document_chunks in chunks_by_document.values():
            document_chunks.sort(key=lambda item: (item["source_units"], item["chunk_id"]))
            for index, chunk in enumerate(document_chunks):
                refs = []
                for neighbor_index in (index - 1, index + 1):
                    if 0 <= neighbor_index < len(document_chunks):
                        refs.append(document_chunks[neighbor_index]["chunk_id"])
                chunk["relation_refs"] = tuple(refs)

        self._chunks.sort(key=lambda item: (item["document_id"], item["source_units"], item["chunk_id"]))
        self._source_snapshots = source_snapshots
        self._evidence_revisions = evidence_revisions
        self.index_revision = "idx-" + hashlib.sha256(
            _canonical(
                {
                    "source_snapshot": source_snapshots,
                    "evidence_revisions": evidence_revisions,
                    "chunking_config": {"strategy": "evidence_unit", "preserve_source_units": True},
                    "embedding_model": None,
                    "search_backend": "lexical",
                    "validation_status": "passed" if self._chunks else "failed",
                    "chunks": [
                        {
                            "chunk_id": item["chunk_id"],
                            "content_hash": _sha256(item["content"]),
                            "evidence_id": item["evidence_id"],
                        }
                        for item in self._chunks
                    ],
                }
            ).encode("utf-8")
        ).hexdigest()[:16].upper()
        self.state, self.source_sync_state = self._load_index_state()
        if not self._chunks and self.state == "READY":
            self.state = "UNAVAILABLE"

    def _load_document_state(self, document: Mapping[str, Any]) -> dict[str, Any]:
        workspace = str(document.get("workspacePath") or "")
        path = self.root / workspace / "state.json"
        return _load_json_if_exists(path, {}) if workspace else {}

    def _policy_for_document(self, document_id: str) -> dict[str, Any]:
        default = self._policy.get("default") if isinstance(self._policy.get("default"), dict) else {}
        specific = self._policy.get("documents", {}).get(document_id, {}) if isinstance(self._policy.get("documents"), dict) else {}
        if not isinstance(specific, dict):
            specific = {}
        visibility = str(specific.get("visibility", default.get("visibility", "project")))
        if visibility not in {"public", "project", "private"}:
            raise ValueError(f"invalid visibility for {document_id}: {visibility}")
        return {
            "visibility": visibility,
            "allow_subjects": tuple(str(item) for item in specific.get("allowSubjects", default.get("allowSubjects", [])) if item),
            "allow_scopes": tuple(str(item) for item in specific.get("allowScopes", default.get("allowScopes", ["knowledge:read"])) if item),
            "projects": tuple(str(item) for item in specific.get("projects", default.get("projects", ["*"])) if item),
        }

    def _load_index_state(self) -> tuple[str, str]:
        data = _load_json_if_exists(self.state_path, {})
        if not isinstance(data, dict):
            return "READY", "unknown"
        state = str(data.get("status", "READY")).upper()
        if state not in INDEX_STATES:
            raise ValueError(f"invalid knowledge index status: {state}")
        current_revision = data.get("current_index_revision")
        if current_revision and current_revision != self.index_revision and state == "READY":
            return "STALE", "revision_mismatch"
        return state, str(data.get("source_sync_state", "unknown"))

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    @property
    def document_count(self) -> int:
        return len(self._documents)

    def health(self) -> dict[str, Any]:
        return {
            "ready": self.state in {"READY", "STALE", "REBUILDING"} and bool(self._chunks),
            "index_revision": self.index_revision or None,
            "state": self.state,
            "source_sync_state": self.source_sync_state,
            "backend": "lexical",
            "document_count": self.document_count,
            "chunk_count": self.chunk_count,
        }

    def revision_record(self) -> dict[str, Any]:
        """Return publishable revision metadata without exposing backend payloads."""

        chunking_config = {"strategy": "evidence_unit", "preserve_source_units": True}
        return {
            "index_revision": self.index_revision,
            "source_snapshot": _sha256(self._source_snapshots),
            "source_revisions": self._source_snapshots,
            "evidence_revision": _sha256(self._evidence_revisions),
            "evidence_revisions": self._evidence_revisions,
            "chunking_config_hash": _sha256(chunking_config),
            "chunking_config": chunking_config,
            "embedding_model": None,
            "search_backend": "lexical",
            "validation_status": "passed" if self._chunks else "failed",
            "chunk_count": self.chunk_count,
            "document_count": self.document_count,
        }

    def document(self, document_id: str) -> dict[str, Any] | None:
        item = self._documents.get(document_id)
        if item is None:
            return None
        evidence = [
            {
                "chunk_id": chunk["chunk_id"],
                "evidence_id": chunk["evidence_id"],
                "source_units": list(chunk["source_units"]),
                "citation": self._citation(chunk),
                "provenance": {
                    "workspace_path": chunk["workspace_path"],
                    "evidence_id": chunk["evidence_id"],
                },
            }
            for chunk in self._chunks
            if chunk["document_id"] == document_id
        ]
        result = {key: value for key, value in item.items() if key not in {"allow_subjects", "allow_scopes"}}
        result["index_revision"] = self.index_revision
        result["evidence"] = evidence
        return result

    def chunks_for_document(self, document_id: str) -> list[dict[str, Any]]:
        return [chunk for chunk in self._chunks if chunk["document_id"] == document_id]

    def matches_scope(self, chunk: Mapping[str, Any], scope: KnowledgeScope | None) -> bool:
        if scope is None:
            return True
        if scope.project:
            projects = set(chunk.get("projects") or ())
            if "*" not in projects and scope.project not in projects:
                return False
        if scope.domains:
            expected = _casefold_set(scope.domains)
            actual = _casefold_set(tuple(chunk.get("domains") or ()) + tuple(chunk.get("tags") or ()) + tuple(chunk.get("topics") or ()))
            if not expected.intersection(actual):
                return False
        return True

    def matches_filters(self, chunk: Mapping[str, Any], filters: Mapping[str, tuple[str, ...]]) -> bool:
        field_map = {
            "domains": _casefold_set(chunk.get("domains") or ()),
            "topics": _casefold_set(chunk.get("topics") or ()),
            "tags": _casefold_set(chunk.get("tags") or ()),
            "projects": _casefold_set(chunk.get("projects") or ()),
        }
        for key, values in filters.items():
            if not values:
                continue
            actual = field_map.get(key)
            if actual is None:
                # Unknown filter names are not allowed to widen a query.
                return False
            if not actual.intersection(_casefold_set(values)):
                return False
        return True

    def score(self, chunk: Mapping[str, Any], query: str) -> float:
        query_tokens = set(_tokens(query))
        if not query_tokens:
            return 0.0
        fields = (
            (str(chunk.get("title") or ""), 4.0),
            (str(chunk.get("content") or ""), 3.0),
            (" ".join(str(value) for value in chunk.get("topics") or ()), 2.0),
            (" ".join(str(value) for value in chunk.get("tags") or ()), 2.0),
            (" ".join(str(value) for value in chunk.get("domains") or ()), 1.5),
        )
        total_weight = sum(weight for _, weight in fields)
        matched_weight = 0.0
        for value, weight in fields:
            field_tokens = set(_tokens(value))
            if query_tokens.intersection(field_tokens):
                matched_weight += weight * len(query_tokens.intersection(field_tokens)) / len(query_tokens)
        if matched_weight <= 0:
            return 0.0
        normalized_query = unicodedata.normalize("NFKC", query).casefold()
        combined = " ".join(value for value, _ in fields).casefold()
        phrase_bonus = 0.15 if normalized_query in combined else 0.0
        return min(1.0, (matched_weight / total_weight) * 0.85 + phrase_bonus)

    def search_candidates(self, request: KnowledgeSearchRequest) -> list[dict[str, Any]]:
        if request.retrieval_profile not in SUPPORTED_PROFILES:
            raise KnowledgeContractError("INVALID_QUERY", "retrieval_profile is not supported")
        candidates = []
        for chunk in self._chunks:
            if not self.matches_scope(chunk, request.scope):
                continue
            if not self.matches_filters(chunk, request.filters):
                continue
            score = self.score(chunk, request.query)
            if score <= 0:
                continue
            candidate = dict(chunk)
            candidate["score"] = score
            candidates.append(candidate)
        candidates.sort(key=lambda item: (-float(item["score"]), item["document_id"], item["source_units"], item["chunk_id"]))
        return candidates

    @staticmethod
    def _citation(chunk: Mapping[str, Any]) -> dict[str, str]:
        units = list(chunk.get("source_units") or ())
        locator = "/".join(units) or "source"
        label = f"{chunk.get('title', 'Knowledge')} {locator}"
        return {"label": label, "locator": locator}

    def to_contract_result(self, chunk: Mapping[str, Any], rank: int, *, include_relations: bool) -> dict[str, Any]:
        citation = self._citation(chunk)
        result = {
            "rank": rank,
            "score": float(chunk.get("score", 0.0)),
            "chunk_id": chunk.get("chunk_id"),
            "document_id": chunk.get("document_id"),
            "title": chunk.get("title"),
            "content": chunk.get("content"),
            "source_uri": chunk.get("source_uri"),
            "drive_file_id": chunk.get("drive_file_id"),
            "source_revision": chunk.get("source_revision"),
            "source_units": list(chunk.get("source_units") or ()),
            "citation": citation,
            "provenance": {
                "workspace_path": chunk.get("workspace_path"),
                "evidence_id": chunk.get("evidence_id"),
            },
        }
        if include_relations:
            result["relation_refs"] = list(chunk.get("relation_refs") or ())
        return result
