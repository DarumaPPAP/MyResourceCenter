from __future__ import annotations

"""Existing-index adapter used by the Knowledge/RAG application service."""

import hashlib
import json
import os
import re
import sys
import threading
import unicodedata
from pathlib import Path
from typing import Any, Iterable, Mapping

from .contracts import KnowledgeContractError, KnowledgeScope, KnowledgeSearchRequest
from .dense import DenseIndex, configured_dense_index
from .embeddings import CachedEmbeddingProvider, DeterministicEmbeddingProvider, EmbeddingProvider
from .hybrid import reciprocal_rank_fusion
from .ingestion import load_runtime_chunks, load_runtime_chunks_from_state


ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = ROOT / "tools"
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from generate_evidence_index import build_evidence_index  # noqa: E402
from generate_search_index import build_search_index  # noqa: E402
from knowledge_index import CATALOG, load_json  # noqa: E402


TOKEN_RE = re.compile(r"[A-Za-z0-9_+#.-]+|[\u3040-\u30ff\u3400-\u9fff]+")
SUPPORTED_PROFILES = frozenset({"agent_grounding_v1", "lexical_baseline_v1", "hybrid_v1"})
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


def _content_hash(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode("utf-8")).hexdigest()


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
        embedding_provider: EmbeddingProvider | None = None,
        runtime_state_dir: Path | None = None,
        runtime_snapshot_mode: str = "latest",
        hybrid_dense_min_score: float | None = None,
        dense_index: DenseIndex | None = None,
    ) -> None:
        self.root = root.resolve()
        self.catalog = self.root / "catalog"
        self.access_policy_path = access_policy_path or self.catalog / "knowledge-access.json"
        self.state_path = state_path or self.catalog / "knowledge-index-state.json"
        self.runtime_state_dir = runtime_state_dir.resolve() if runtime_state_dir else None
        if runtime_snapshot_mode not in {"latest", "promoted"}:
            raise ValueError("runtime_snapshot_mode must be latest or promoted")
        self.runtime_snapshot_mode = runtime_snapshot_mode
        self._evidence_input = evidence_index
        self._search_input = search_index
        self._chunks: list[dict[str, Any]] = []
        self._documents: dict[str, dict[str, Any]] = {}
        self._policy: dict[str, Any] = {}
        self._source_snapshots: list[dict[str, Any]] = []
        self._evidence_revisions: list[dict[str, str]] = []
        base_embedding_provider = embedding_provider or DeterministicEmbeddingProvider()
        cache_path = (
            self.runtime_state_dir / "embedding-cache.json"
            if self.runtime_state_dir and runtime_snapshot_mode == "latest"
            else None
        )
        cache_entries = int(os.environ.get("KNOWLEDGE_EMBEDDING_CACHE_MAX_ENTRIES", "10000"))
        self.embedding_provider = CachedEmbeddingProvider(base_embedding_provider, cache_path, max_entries=cache_entries)
        configured_min_score = os.environ.get("KNOWLEDGE_HYBRID_DENSE_MIN_SCORE", "0.35")
        self.hybrid_dense_min_score = (
            float(configured_min_score) if hybrid_dense_min_score is None else float(hybrid_dense_min_score)
        )
        if not 0.0 <= self.hybrid_dense_min_score <= 1.0:
            raise ValueError("hybrid_dense_min_score must be between 0 and 1")
        lexical_weight = float(os.environ.get("KNOWLEDGE_HYBRID_LEXICAL_WEIGHT", "0.5"))
        dense_weight = float(os.environ.get("KNOWLEDGE_HYBRID_DENSE_WEIGHT", "0.5"))
        rank_constant = float(os.environ.get("KNOWLEDGE_HYBRID_RANK_CONSTANT", "60"))
        if lexical_weight < 0 or dense_weight < 0 or lexical_weight + dense_weight <= 0 or rank_constant <= 0:
            raise ValueError("invalid hybrid fusion configuration")
        self.hybrid_fusion = {
            "method": "reciprocal_rank_fusion",
            "lexical_weight": lexical_weight,
            "dense_weight": dense_weight,
            "rank_constant": rank_constant,
            "reranker": os.environ.get("KNOWLEDGE_HYBRID_RERANKER", "none").strip() or "none",
            "reranker_version": os.environ.get("KNOWLEDGE_HYBRID_RERANKER_VERSION", "v1").strip() or "v1",
        }
        self.filter_policy_version = "acl-before-dense-v1"
        self.chunking_config = {
            "strategy": "evidence_unit_with_bounded_merge",
            "max_characters": 3200,
            "overlap_characters": 400,
            "preserve_source_units": True,
        }
        self.dense_index = dense_index or configured_dense_index()
        self.hybrid_index_revision = ""
        self.index_revision = ""
        self.active_profile = "lexical_baseline_v1"
        self.state = "UNAVAILABLE"
        self.source_sync_state = "unknown"
        self._index_state_metadata: dict[str, Any] = {}
        self._refresh_lock = threading.RLock()
        self._runtime_input_signature: tuple[Any, ...] | None = None
        self._build()
        self._runtime_input_signature = self._current_runtime_input_signature()

    def _build(self) -> None:
        self._chunks = []
        self._documents = {}
        self._source_snapshots = []
        self._evidence_revisions = []
        evidence_index = self._evidence_input or build_evidence_index()
        search_index = self._search_input or build_search_index(evidence_index)
        self._policy = _load_json_if_exists(self.access_policy_path, {})
        if not isinstance(self._policy, dict):
            raise ValueError("knowledge access policy must be an object")
        runtime_chunks = self._runtime_chunks_for_mode()
        if runtime_chunks is not None:
            self._build_from_runtime(runtime_chunks)
            return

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
                "content_hash": str(raw.get("contentHash") or raw.get("content_hash") or _content_hash(content)),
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

        self._finalize_index(source_snapshots, evidence_revisions)

    @staticmethod
    def _path_signature(path: Path) -> tuple[Any, ...]:
        try:
            stat = path.stat()
        except OSError:
            return (str(path), None, None)
        return (str(path), stat.st_mtime_ns, stat.st_size)

    def _promoted_runtime_snapshot_path(self) -> Path | None:
        if not self.runtime_state_dir:
            return None
        state = _load_json_if_exists(self.state_path, {})
        if not isinstance(state, dict):
            return None
        revision = str(state.get("current_index_revision") or "")
        if not revision or Path(revision).name != revision:
            return None
        return self.runtime_state_dir / "index-revisions" / revision / "runtime.json"

    def _runtime_chunks_for_mode(self) -> list[dict[str, Any]] | None:
        if not self.runtime_state_dir:
            return None
        if self.runtime_snapshot_mode == "latest":
            return load_runtime_chunks(self.runtime_state_dir)
        snapshot_path = self._promoted_runtime_snapshot_path()
        if snapshot_path is None:
            return []
        snapshot = _load_json_if_exists(snapshot_path, {})
        return load_runtime_chunks_from_state(snapshot) if isinstance(snapshot, dict) else []

    def _current_runtime_input_signature(self) -> tuple[Any, ...] | None:
        if not self.runtime_state_dir:
            return None
        if self.runtime_snapshot_mode == "latest":
            return (self._path_signature(self.runtime_state_dir / "knowledge-runtime.json"),)
        snapshot_path = self._promoted_runtime_snapshot_path()
        return (
            self._path_signature(self.state_path),
            self._path_signature(snapshot_path) if snapshot_path else None,
        )

    def refresh_if_changed(self) -> bool:
        """Reload the promoted runtime snapshot after an atomic promotion."""

        if self.runtime_snapshot_mode != "promoted" or not self.runtime_state_dir:
            return False
        with self._refresh_lock:
            current = self._current_runtime_input_signature()
            if current == self._runtime_input_signature:
                return False
            self._build()
            self._runtime_input_signature = self._current_runtime_input_signature()
            return True

    def _finalize_index(
        self,
        source_snapshots: list[dict[str, Any]],
        evidence_revisions: list[dict[str, str]],
    ) -> None:
        self._chunks.sort(key=lambda item: (item["document_id"], item["source_units"], item["chunk_id"]))
        self._source_snapshots = source_snapshots
        self._evidence_revisions = evidence_revisions
        self.index_revision = "idx-" + hashlib.sha256(
            _canonical(
                {
                    "source_snapshot": source_snapshots,
                    "evidence_revisions": evidence_revisions,
                    "chunking_config": self.chunking_config,
                    "embedding_model": None,
                    "search_backend": "lexical",
                    "validation_status": "passed" if self._chunks else "failed",
                    "chunks": [
                        {
                            "chunk_id": item["chunk_id"],
                            "content_hash": item.get("content_hash") or _content_hash(item["content"]),
                            "evidence_id": item["evidence_id"],
                        }
                        for item in self._chunks
                    ],
                }
            ).encode("utf-8")
        ).hexdigest()[:16].upper()
        self.dense_index.build(self._chunks, self.embedding_provider, revision=self.index_revision)
        dense_health = self.dense_index.health()
        self.hybrid_index_revision = "idx-" + hashlib.sha256(
            _canonical(
                {
                    "lexical_index_revision": self.index_revision,
                    "embedding_model": self.embedding_provider.model_version,
                    "embedding_dimensions": self.dense_index.dimensions or self.embedding_provider.dimensions,
                    "search_backend": "hybrid",
                    "dense_backend": dense_health.get("backend"),
                    "dense_min_score": self.hybrid_dense_min_score,
                    "fusion": self.hybrid_fusion,
                    "filter_policy_version": self.filter_policy_version,
                }
            ).encode("utf-8")
        ).hexdigest()[:16].upper()
        self.state, self.source_sync_state = self._load_index_state()
        if not self._chunks and self.state == "READY":
            self.state = "UNAVAILABLE"

    def _build_from_runtime(self, runtime_chunks: list[dict[str, Any]]) -> None:
        """Build the same contract projection from a successful sync run."""

        by_document: dict[str, list[dict[str, Any]]] = {}
        for raw in runtime_chunks:
            document_id = str(raw.get("document_id") or "")
            if not document_id or not raw.get("chunk_id") or not raw.get("content"):
                continue
            by_document.setdefault(document_id, []).append(raw)

        source_snapshots: list[dict[str, Any]] = []
        evidence_revisions: list[dict[str, str]] = []
        for document_id in sorted(by_document):
            first = by_document[document_id][0]
            policy = self._policy_for_document(document_id)
            source_revision = str(first.get("source_revision") or "")
            document_chunks = by_document[document_id]
            evidence_revision = _sha256(
                {
                    "document_id": document_id,
                    "source_revision": source_revision,
                    "chunks": [
                        {
                            "chunk_id": item.get("chunk_id"),
                            "content": item.get("content"),
                            "source_units": item.get("source_units"),
                        }
                        for item in document_chunks
                    ],
                }
            )
            source_snapshots.append({"document_id": document_id, "source_revision": source_revision})
            evidence_revisions.append({"document_id": document_id, "evidence_revision": evidence_revision})
            runtime_subjects = tuple(str(item) for item in first.get("allow_subjects") or () if item)
            runtime_scopes = tuple(str(item) for item in first.get("allow_scopes") or () if item)
            self._documents[document_id] = {
                "document_id": document_id,
                "title": str(first.get("title") or document_id),
                "source_uri": str(first.get("source_uri") or ""),
                "drive_file_id": str(first.get("drive_file_id") or ""),
                "source_revision": source_revision,
                "evidence_revision": evidence_revision,
                "workspace_path": str(first.get("workspace_path") or ""),
                "source_type": str(first.get("source_type") or ""),
                "visibility": policy["visibility"],
                "allow_subjects": policy["allow_subjects"] or runtime_subjects,
                "allow_scopes": policy["allow_scopes"] if policy["allow_subjects"] else (runtime_scopes or policy["allow_scopes"]),
                "projects": policy["projects"],
            }

        chunks_by_document: dict[str, list[dict[str, Any]]] = {}
        for raw in runtime_chunks:
            document_id = str(raw.get("document_id") or "")
            document = self._documents.get(document_id)
            if document is None:
                continue
            source_units = tuple(str(value) for value in raw.get("source_units") or () if value)
            chunk = {
                "chunk_id": str(raw.get("chunk_id") or ""),
                "document_id": document_id,
                "title": document["title"],
                "content": str(raw.get("content") or "").strip(),
                "content_hash": str(
                    raw.get("content_hash")
                    or _content_hash(str(raw.get("content") or "").strip())
                ),
                "heading": str(raw.get("heading") or "evidence"),
                "source_uri": document["source_uri"],
                "drive_file_id": document["drive_file_id"],
                "source_revision": document["source_revision"],
                "source_units": source_units,
                "domains": tuple(str(item) for item in raw.get("domains") or () if item),
                "topics": tuple(str(item) for item in raw.get("topics") or () if item),
                "tags": tuple(str(item) for item in raw.get("tags") or () if item),
                "projects": tuple(document["projects"]),
                "visibility": document["visibility"],
                "allow_subjects": tuple(document["allow_subjects"]),
                "allow_scopes": tuple(document["allow_scopes"]),
                "workspace_path": document["workspace_path"],
                "evidence_id": str(raw.get("evidence_id") or ""),
                "relation_refs": (),
                "source_type": document["source_type"],
            }
            if not chunk["chunk_id"] or not chunk["content"] or not chunk["evidence_id"] or not chunk["source_units"]:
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
        self._finalize_index(source_snapshots, evidence_revisions)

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
            self._index_state_metadata = {}
            return "READY", "unknown"
        self._index_state_metadata = {
            key: data.get(key)
            for key in (
                "updated_at",
                "last_sync_run_id",
                "last_sync_started_at",
                "last_sync_finished_at",
                "last_successful_sync_at",
                "last_sync_duration_ms",
                "sync_counts",
                "last_evaluation_at",
                "rollback_reason",
            )
            if data.get(key) is not None
        }
        state = str(data.get("status", "READY")).upper()
        if state not in INDEX_STATES:
            raise ValueError(f"invalid knowledge index status: {state}")
        current_revision = data.get("current_index_revision")
        self.active_profile = str(data.get("active_profile") or "lexical_baseline_v1")
        valid_revisions = {self.index_revision, self.hybrid_index_revision}
        if current_revision and current_revision not in valid_revisions and state == "READY":
            return "STALE", "revision_mismatch"
        return state, str(data.get("source_sync_state", "unknown"))

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    @property
    def document_count(self) -> int:
        return len(self._documents)

    def health(self, profile: str | None = None) -> dict[str, Any]:
        self.refresh_if_changed()
        selected_profile = profile or self.active_profile
        is_hybrid = selected_profile == "hybrid_v1"
        return {
            "ready": (
                self.state in {"READY", "STALE", "REBUILDING"}
                and bool(self._chunks)
                and (not is_hybrid or self.dense_index.ready)
            ),
            "index_revision": (self.hybrid_index_revision if is_hybrid else self.index_revision) or None,
            "state": self.state,
            "source_sync_state": self.source_sync_state,
            "backend": "hybrid" if is_hybrid else "lexical",
            "active_profile": selected_profile,
            "document_count": self.document_count,
            "chunk_count": self.chunk_count,
            "embedding_model": self.embedding_provider.model_version if is_hybrid else None,
            "embedding_dimensions": self.dense_index.dimensions if is_hybrid else None,
            "dense_min_score": self.hybrid_dense_min_score if is_hybrid else None,
            "dense": self.dense_index.health() if is_hybrid else None,
            "hybrid_fusion": self.hybrid_fusion if is_hybrid else None,
            "filter_policy_version": self.filter_policy_version,
            **self._index_state_metadata,
        }

    def revision_record(self) -> dict[str, Any]:
        """Return publishable revision metadata without exposing backend payloads."""

        chunking_config = self.chunking_config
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
            "hybrid_index_revision": self.hybrid_index_revision,
            "hybrid_embedding_model": self.embedding_provider.model_version,
            "hybrid_embedding_dimensions": self.dense_index.dimensions,
            "hybrid_backend": self.dense_index.health().get("backend"),
            "hybrid_dense_min_score": self.hybrid_dense_min_score,
            "hybrid_fusion": self.hybrid_fusion,
            "filter_policy_version": self.filter_policy_version,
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
        self.refresh_if_changed()
        if request.retrieval_profile not in SUPPORTED_PROFILES:
            raise KnowledgeContractError("INVALID_QUERY", "retrieval_profile is not supported")
        eligible: list[dict[str, Any]] = []
        lexical_candidates: list[dict[str, Any]] = []
        for chunk in self._chunks:
            if not self.matches_scope(chunk, request.scope):
                continue
            if not self.matches_filters(chunk, request.filters):
                continue
            eligible.append(dict(chunk))
            score = self.score(chunk, request.query)
            if score <= 0:
                continue
            candidate = dict(chunk)
            candidate["score"] = score
            lexical_candidates.append(candidate)
        lexical_candidates.sort(
            key=lambda item: (-float(item["score"]), item["document_id"], item["source_units"], item["chunk_id"])
        )
        if request.retrieval_profile != "hybrid_v1":
            return lexical_candidates
        dense_candidates = self.dense_index.search(
            request.query,
            eligible,
            self.embedding_provider,
            max(request.top_k * 4, 20),
        )
        # Dense-only retrieval needs a confidence floor so an arbitrary
        # negative query cannot turn the nearest vector neighbor into a false
        # positive. When lexical evidence exists, lower-score dense neighbors
        # may still contribute to hybrid ordering.
        if not lexical_candidates:
            dense_candidates = [
                item
                for item in dense_candidates
                if float(item.get("dense_score", 0.0)) >= self.hybrid_dense_min_score
            ]
        return reciprocal_rank_fusion(
            lexical_candidates,
            dense_candidates,
            top_k=max(request.top_k * 4, 20),
            lexical_weight=float(self.hybrid_fusion["lexical_weight"]),
            dense_weight=float(self.hybrid_fusion["dense_weight"]),
            rank_constant=float(self.hybrid_fusion["rank_constant"]),
        )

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
