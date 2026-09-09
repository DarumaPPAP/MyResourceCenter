from __future__ import annotations

"""Public, backend-agnostic Knowledge Retrieval contract types."""

import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Mapping


KNOWLEDGE_STATUSES = ("success", "empty", "partial", "stale", "blocked", "unavailable")
ERROR_CODES = (
    "AUTH_REQUIRED",
    "FORBIDDEN_SCOPE",
    "INVALID_QUERY",
    "INVALID_TOP_K",
    "INDEX_UNAVAILABLE",
    "INDEX_STALE",
    "ORIGINAL_UNREADABLE",
    "PROVENANCE_INCOMPLETE",
    "BACKEND_TIMEOUT",
    "BACKEND_PARTIAL_FAILURE",
    "RATE_LIMITED",
    "DOCUMENT_NOT_FOUND",
)

_IDENTITY_BODY_FIELDS = frozenset(
    {"identity", "tenant", "roles", "permissions", "user_id", "subject", "client_id"}
)
_SAFE_IDENTIFIER_RE = re.compile(r"^[^\x00\r\n]{1,256}$")


class KnowledgeContractError(ValueError):
    """A safe client-facing contract error."""

    def __init__(self, code: str, message: str):
        if code not in ERROR_CODES:
            raise ValueError(f"unknown Knowledge error code: {code}")
        super().__init__(message)
        self.code = code
        self.message = message


class KnowledgeAuthorizationError(KnowledgeContractError):
    def __init__(self, code: str = "AUTH_REQUIRED", message: str = "authentication is required"):
        super().__init__(code, message)


def _clean_string(value: Any, field_name: str, *, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise KnowledgeContractError("INVALID_QUERY", f"{field_name} is required")
        return None
    if not isinstance(value, str):
        raise KnowledgeContractError("INVALID_QUERY", f"{field_name} must be a string")
    value = value.strip()
    if required and not value:
        raise KnowledgeContractError("INVALID_QUERY", f"{field_name} must not be empty")
    if value and not _SAFE_IDENTIFIER_RE.fullmatch(value):
        raise KnowledgeContractError("INVALID_QUERY", f"{field_name} contains an invalid value")
    return value or None


def _string_tuple(value: Any, field_name: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise KnowledgeContractError("INVALID_QUERY", f"{field_name} must be an array")
    result: list[str] = []
    for item in value:
        clean = _clean_string(item, field_name, required=True)
        assert clean is not None
        if clean not in result:
            result.append(clean)
    return tuple(result)


@dataclass(frozen=True)
class KnowledgeScope:
    project: str | None = None
    domains: tuple[str, ...] = ()

    @classmethod
    def from_payload(cls, value: Any) -> "KnowledgeScope | None":
        if value is None:
            return None
        if not isinstance(value, Mapping):
            raise KnowledgeContractError("INVALID_QUERY", "scope must be an object")
        return cls(
            project=_clean_string(value.get("project"), "scope.project"),
            domains=_string_tuple(value.get("domains"), "scope.domains"),
        )

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        if self.project:
            result["project"] = self.project
        if self.domains:
            result["domains"] = list(self.domains)
        return result


@dataclass(frozen=True)
class KnowledgeSearchRequest:
    query: str
    scope: KnowledgeScope | None = None
    filters: dict[str, tuple[str, ...]] = field(default_factory=dict)
    top_k: int = 8
    retrieval_profile: str = "agent_grounding_v1"
    include_relations: bool = False
    correlation_id: str | None = None

    @classmethod
    def from_payload(cls, payload: Any) -> "KnowledgeSearchRequest":
        if not isinstance(payload, Mapping):
            raise KnowledgeContractError("INVALID_QUERY", "request body must be an object")

        forbidden = sorted(_IDENTITY_BODY_FIELDS.intersection(payload.keys()))
        if forbidden:
            raise KnowledgeContractError(
                "FORBIDDEN_SCOPE",
                "identity and authorization fields must come from the authenticated transport",
            )

        query = _clean_string(payload.get("query"), "query", required=True)
        assert query is not None
        if len(query) > 4096:
            raise KnowledgeContractError("INVALID_QUERY", "query exceeds the maximum length")

        top_k = payload.get("top_k", 8)
        if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
            raise KnowledgeContractError("INVALID_TOP_K", "top_k must be an integer between 1 and 20")

        profile = _clean_string(payload.get("retrieval_profile", "agent_grounding_v1"), "retrieval_profile")
        assert profile is not None
        correlation_id = _clean_string(payload.get("correlation_id"), "correlation_id")

        raw_filters = payload.get("filters")
        if raw_filters is None:
            filters: dict[str, tuple[str, ...]] = {}
        elif not isinstance(raw_filters, Mapping):
            raise KnowledgeContractError("INVALID_QUERY", "filters must be an object")
        else:
            filters = {}
            for key, values in raw_filters.items():
                if not isinstance(key, str) or not key.strip():
                    raise KnowledgeContractError("INVALID_QUERY", "filter names must be strings")
                filters[key] = _string_tuple(values, f"filters.{key}")

        include_relations = payload.get("include_relations", False)
        if not isinstance(include_relations, bool):
            raise KnowledgeContractError("INVALID_QUERY", "include_relations must be boolean")

        return cls(
            query=query,
            scope=KnowledgeScope.from_payload(payload.get("scope")),
            filters=filters,
            top_k=top_k,
            retrieval_profile=profile,
            include_relations=include_relations,
            correlation_id=correlation_id,
        )

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "query": self.query,
            "top_k": self.top_k,
            "retrieval_profile": self.retrieval_profile,
            "include_relations": self.include_relations,
        }
        if self.scope is not None:
            result["scope"] = self.scope.to_dict()
        if self.filters:
            result["filters"] = {key: list(values) for key, values in self.filters.items()}
        if self.correlation_id:
            result["correlation_id"] = self.correlation_id
        return result


@dataclass(frozen=True)
class KnowledgeIdentity:
    subject: str
    scopes: tuple[str, ...] = ()
    client_id: str | None = None

    def __post_init__(self) -> None:
        if not self.subject or not _SAFE_IDENTIFIER_RE.fullmatch(self.subject):
            raise ValueError("identity subject must be a non-empty safe identifier")

    def has_scope(self, *required: str) -> bool:
        available = set(self.scopes)
        return "knowledge:admin" in available or any(scope in available for scope in required)


def new_query_id() -> str:
    return f"qry-{uuid.uuid4().hex}"


def new_trace_id() -> str:
    return f"trace-{uuid.uuid4().hex}"


@dataclass(frozen=True)
class KnowledgeCitation:
    label: str
    locator: str

    def to_dict(self) -> dict[str, str]:
        return {"label": self.label, "locator": self.locator}


@dataclass(frozen=True)
class KnowledgeProvenance:
    workspace_path: str
    evidence_id: str

    def to_dict(self) -> dict[str, str]:
        return {"workspace_path": self.workspace_path, "evidence_id": self.evidence_id}


@dataclass(frozen=True)
class KnowledgeResult:
    rank: int
    score: float
    chunk_id: str
    document_id: str
    title: str
    content: str
    source_uri: str
    drive_file_id: str
    source_revision: str
    source_units: tuple[str, ...]
    citation: KnowledgeCitation
    provenance: KnowledgeProvenance
    relation_refs: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "rank": self.rank,
            "score": round(float(self.score), 6),
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "title": self.title,
            "content": self.content,
            "source_uri": self.source_uri,
            "drive_file_id": self.drive_file_id,
            "source_revision": self.source_revision,
            "source_units": list(self.source_units),
            "citation": self.citation.to_dict(),
            "provenance": self.provenance.to_dict(),
        }
        if self.relation_refs:
            result["relation_refs"] = list(self.relation_refs)
        return result


@dataclass(frozen=True)
class KnowledgeDiagnostics:
    backend: str
    latency_ms: int
    candidate_count: int
    returned_count: int
    filtered_count: int
    trace_id: str
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "backend": self.backend,
            "latency_ms": self.latency_ms,
            "candidate_count": self.candidate_count,
            "returned_count": self.returned_count,
            "filtered_count": self.filtered_count,
            "trace_id": self.trace_id,
        }
        if self.error_code:
            result["error_code"] = self.error_code
        return result


@dataclass(frozen=True)
class KnowledgeSearchResponse:
    status: str
    query_id: str
    index_revision: str | None
    results: tuple[KnowledgeResult, ...]
    diagnostics: KnowledgeDiagnostics
    error: dict[str, str] | None = None

    def __post_init__(self) -> None:
        if self.status not in KNOWLEDGE_STATUSES:
            raise ValueError(f"invalid Knowledge status: {self.status}")

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "status": self.status,
            "query_id": self.query_id,
            "index_revision": self.index_revision,
            "results": [item.to_dict() for item in self.results],
            "diagnostics": self.diagnostics.to_dict(),
        }
        if self.error:
            result["error"] = dict(self.error)
        return result


def error_payload(error: KnowledgeContractError) -> dict[str, str]:
    return {"code": error.code, "message": error.message}
