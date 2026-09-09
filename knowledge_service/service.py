from __future__ import annotations

"""Application service for retrieval, security trimming, provenance and audit."""

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any

from .contracts import (
    KnowledgeAuthorizationError,
    KnowledgeCitation,
    KnowledgeContractError,
    KnowledgeDiagnostics,
    KnowledgeIdentity,
    KnowledgeProvenance,
    KnowledgeResult,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    error_payload,
    new_query_id,
    new_trace_id,
)
from .index import KnowledgeIndexAdapter
from .observability import KnowledgeMetrics


PROVENANCE_WORKSPACE_PREFIXES = ("sources/evidence/", "runtime/knowledge/")


def _hash_query(query: str) -> str:
    return "sha256:" + hashlib.sha256(query.encode("utf-8")).hexdigest()


class KnowledgeAuditLogger:
    """Append-only safe audit projection; query text and credentials never enter it."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self._lock = threading.Lock()

    def record(
        self,
        *,
        identity: KnowledgeIdentity,
        request: KnowledgeSearchRequest,
        query_id: str,
        index_revision: str | None,
        returned_chunk_ids: list[str],
        filtered_count: int,
        trace_id: str,
    ) -> None:
        if self.path is None:
            return
        event = {
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "subject": identity.subject,
            "client_id": identity.client_id,
            "scope": request.scope.to_dict() if request.scope else {},
            "query_id": query_id,
            "query_hash": _hash_query(request.query),
            "index_revision": index_revision,
            "returned_chunk_ids": returned_chunk_ids,
            "filtered_count": filtered_count,
            "trace_id": trace_id,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


class KnowledgeService:
    """Thin application boundary over a backend-agnostic index adapter."""

    def __init__(
        self,
        index: KnowledgeIndexAdapter,
        *,
        audit_logger: KnowledgeAuditLogger | None = None,
        metrics: KnowledgeMetrics | None = None,
    ) -> None:
        self.index = index
        self.audit = audit_logger or KnowledgeAuditLogger()
        self.metrics = metrics or KnowledgeMetrics()

    def _is_allowed(self, chunk: dict[str, Any], identity: KnowledgeIdentity) -> bool:
        allow_subjects = tuple(chunk.get("allow_subjects") or ())
        if allow_subjects and identity.subject not in allow_subjects and "knowledge:admin" not in identity.scopes:
            # Drive domain/public scopes may authorize a principal that is not
            # listed as an individual user. A generic read scope must never
            # bypass an explicit per-user ACL.
            drive_scopes = tuple(scope for scope in chunk.get("allow_scopes") or () if str(scope).startswith("drive:"))
            if not drive_scopes or not identity.has_scope(*drive_scopes):
                return False
        visibility = str(chunk.get("visibility") or "project")
        if visibility == "private":
            required_scopes = tuple(chunk.get("allow_scopes") or ()) or ("knowledge:read:private",)
        else:
            required_scopes = tuple(chunk.get("allow_scopes") or ()) or ("knowledge:read",)
        if visibility != "public" and not identity.has_scope(*required_scopes):
            return False
        if visibility == "public" and required_scopes and not identity.has_scope(*required_scopes):
            return False
        return True

    @staticmethod
    def _has_complete_provenance(chunk: dict[str, Any]) -> bool:
        required = (
            "chunk_id",
            "document_id",
            "title",
            "content",
            "content_hash",
            "source_uri",
            "drive_file_id",
            "source_revision",
            "workspace_path",
            "evidence_id",
        )
        workspace_path = str(chunk.get("workspace_path") or "")
        return (
            not chunk.get("provenance_incomplete")
            and all(str(chunk.get(field) or "").strip() for field in required)
            and bool(chunk.get("source_units"))
            and workspace_path.startswith(PROVENANCE_WORKSPACE_PREFIXES)
        )

    @staticmethod
    def _result(chunk: dict[str, Any], rank: int, *, include_relations: bool) -> KnowledgeResult:
        citation = chunk.get("citation") or {
            "label": f"{chunk['title']} {'/'.join(chunk['source_units'])}",
            "locator": "/".join(chunk["source_units"]),
        }
        return KnowledgeResult(
            rank=rank,
            score=float(chunk.get("score", 0.0)),
            chunk_id=str(chunk["chunk_id"]),
            document_id=str(chunk["document_id"]),
            title=str(chunk["title"]),
            content=str(chunk["content"]),
            source_uri=str(chunk["source_uri"]),
            drive_file_id=str(chunk["drive_file_id"]),
            source_revision=str(chunk["source_revision"]),
            source_units=tuple(str(unit) for unit in chunk["source_units"]),
            citation=KnowledgeCitation(label=str(citation["label"]), locator=str(citation["locator"])),
            provenance=KnowledgeProvenance(
                workspace_path=str(chunk["workspace_path"]),
                evidence_id=str(chunk["evidence_id"]),
            ),
            relation_refs=tuple(str(ref) for ref in (chunk.get("relation_refs") or ())) if include_relations else (),
        )

    @staticmethod
    def _state_status(state: str) -> tuple[str, str | None]:
        if state == "UNAVAILABLE" or state == "VALIDATION_FAILED":
            return "unavailable", "INDEX_UNAVAILABLE"
        if state == "BLOCKED_ORIGINAL_UNREADABLE":
            return "blocked", "ORIGINAL_UNREADABLE"
        if state == "STALE":
            return "stale", "INDEX_STALE"
        if state == "REBUILDING":
            return "partial", "BACKEND_PARTIAL_FAILURE"
        return "success", None

    def search(self, request: KnowledgeSearchRequest, identity: KnowledgeIdentity) -> KnowledgeSearchResponse:
        query_id = new_query_id()
        trace_id = request.correlation_id or new_trace_id()
        started = time.perf_counter()
        index_health = self.index.health(request.retrieval_profile)
        state_status, state_error = self._state_status(str(index_health["state"]))
        candidates: list[dict[str, Any]] = []
        filtered_count = 0
        visible: list[dict[str, Any]] = []
        error: KnowledgeContractError | None = None

        try:
            candidates = self.index.search_candidates(request)
            for candidate in candidates:
                if self._is_allowed(candidate, identity):
                    visible.append(candidate)
                else:
                    filtered_count += 1

            if candidates and not visible:
                error = KnowledgeContractError(
                    "FORBIDDEN_SCOPE",
                    "no matching knowledge is available for the authenticated scope",
                )
                status = "blocked"
            elif state_status == "unavailable":
                status = "unavailable"
            elif state_status == "blocked":
                status = "blocked"
            elif state_status in {"stale", "partial"}:
                status = state_status
            elif not visible:
                status = "empty"
            else:
                status = "success"

            if error is None and any(not self._has_complete_provenance(item) for item in visible[: request.top_k]):
                error = KnowledgeContractError(
                    "PROVENANCE_INCOMPLETE",
                    "the retrieval index contains a result without complete provenance",
                )
                status = "blocked"

            if error is None and state_error and status in {"stale", "partial", "unavailable", "blocked"}:
                error = KnowledgeContractError(state_error, "the retrieval index is not fully current")

            selected = visible[: request.top_k] if error is None else []
            results = tuple(
                self._result(item, rank, include_relations=request.include_relations)
                for rank, item in enumerate(selected, start=1)
            )
        except KnowledgeContractError as caught:
            error = caught
            status = "blocked" if caught.code in {"FORBIDDEN_SCOPE", "PROVENANCE_INCOMPLETE", "ORIGINAL_UNREADABLE"} else "unavailable"
            results = ()
        except TimeoutError:
            error = KnowledgeContractError("BACKEND_TIMEOUT", "knowledge backend timed out")
            status = "unavailable"
            results = ()
        except Exception:
            # Do not expose adapter internals, paths, credentials or backend
            # payloads through the public contract.
            error = KnowledgeContractError("BACKEND_PARTIAL_FAILURE", "knowledge backend failed")
            status = "unavailable"
            results = ()

        latency_ms = max(0, int((time.perf_counter() - started) * 1000))
        diagnostics = KnowledgeDiagnostics(
            backend=str(index_health.get("backend") or "lexical"),
            latency_ms=latency_ms,
            candidate_count=len(candidates),
            returned_count=len(results),
            filtered_count=filtered_count,
            trace_id=trace_id,
            error_code=error.code if error else (state_error if status in {"stale", "partial"} else None),
        )
        response = KnowledgeSearchResponse(
            status=status,
            query_id=query_id,
            index_revision=index_health.get("index_revision"),
            results=results,
            diagnostics=diagnostics,
            error=error_payload(error) if error else None,
        )
        self.metrics.record_retrieval(
            status=response.status,
            backend=diagnostics.backend,
            latency_ms=diagnostics.latency_ms,
            filtered_count=diagnostics.filtered_count,
            error_code=diagnostics.error_code,
        )
        self.audit.record(
            identity=identity,
            request=request,
            query_id=query_id,
            index_revision=index_health.get("index_revision"),
            returned_chunk_ids=[item.chunk_id for item in results],
            filtered_count=filtered_count,
            trace_id=trace_id,
        )
        return response

    def get_document(self, document_id: str, identity: KnowledgeIdentity) -> dict[str, Any]:
        self.index.refresh_if_changed()
        if not document_id or any(char in document_id for char in "\r\n/"):
            raise KnowledgeContractError("INVALID_QUERY", "document_id is invalid")
        document = self.index.document(document_id)
        if document is None:
            raise KnowledgeContractError("DOCUMENT_NOT_FOUND", "document was not found")
        chunks = self.index.chunks_for_document(document_id)
        visible = [chunk for chunk in chunks if self._is_allowed(chunk, identity)]
        if not visible:
            raise KnowledgeAuthorizationError("FORBIDDEN_SCOPE", "document is not available for the authenticated scope")
        if any(not self._has_complete_provenance(chunk) for chunk in visible):
            raise KnowledgeContractError("PROVENANCE_INCOMPLETE", "document provenance is incomplete")
        document["evidence"] = [
            item for item in document.get("evidence", []) if item.get("chunk_id") in {chunk["chunk_id"] for chunk in visible}
        ]
        document["status"] = "success"
        return document

    def index_status(self) -> dict[str, Any]:
        status = self.index.health()
        status["metrics"] = self.metrics.snapshot()
        return status
