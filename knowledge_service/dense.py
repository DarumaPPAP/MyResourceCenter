from __future__ import annotations

"""Dense index adapters kept behind the Knowledge service boundary."""

import math
import hashlib
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping, Protocol, Sequence

from .embeddings import EmbeddingProvider, EmbeddingProviderError


@dataclass(frozen=True)
class DenseSearchHit:
    chunk_id: str
    score: float


class DenseIndex(Protocol):
    model_version: str | None
    dimensions: int | None
    ready: bool
    error: str | None

    def build(
        self,
        records: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
        *,
        revision: str | None = None,
    ) -> None:
        ...

    def search(
        self,
        query: str,
        candidates: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
        top_k: int,
    ) -> list[dict[str, Any]]:
        ...

    def health(self) -> dict[str, Any]:
        ...


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm <= 0 or right_norm <= 0:
        return 0.0
    return max(-1.0, min(1.0, numerator / (left_norm * right_norm)))


class InMemoryDenseIndex:
    """Deterministic dense index suitable for local and small staging data."""

    def __init__(self) -> None:
        self._vectors: dict[str, list[float]] = {}
        self.model_version: str | None = None
        self.dimensions: int | None = None
        self.ready = False
        self.error: str | None = None

    def build(
        self,
        records: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
        *,
        revision: str | None = None,
    ) -> None:
        del revision
        texts = [
            " ".join(
                str(value)
                for value in (
                    record.get("title"),
                    record.get("heading"),
                    record.get("content"),
                    " ".join(str(item) for item in record.get("topics") or ()),
                    " ".join(str(item) for item in record.get("tags") or ()),
                )
                if value
            )
            for record in records
        ]
        try:
            vectors = provider.embed_documents(texts)
        except EmbeddingProviderError as error:
            self.ready = False
            self.error = str(error)
            return
        if len(vectors) != len(records) or not vectors:
            self.ready = False
            self.error = "embedding provider returned incomplete vectors"
            return
        dimensions = len(vectors[0])
        if dimensions == 0 or any(len(vector) != dimensions for vector in vectors):
            self.ready = False
            self.error = "embedding vectors have inconsistent dimensions"
            return
        self._vectors = {
            str(record["chunk_id"]): [float(value) for value in vector]
            for record, vector in zip(records, vectors)
            if record.get("chunk_id")
        }
        self.model_version = provider.model_version
        self.dimensions = dimensions
        self.ready = bool(self._vectors)
        self.error = None if self.ready else "dense index is empty"

    def search(
        self,
        query: str,
        candidates: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
        top_k: int,
    ) -> list[dict[str, Any]]:
        if not self.ready:
            raise RuntimeError(self.error or "dense index is unavailable")
        query_vector = provider.embed_query(query)
        hits: list[dict[str, Any]] = []
        for candidate in candidates:
            chunk_id = str(candidate.get("chunk_id") or "")
            vector = self._vectors.get(chunk_id)
            if vector is None:
                continue
            enriched = dict(candidate)
            enriched["dense_score"] = cosine_similarity(query_vector, vector)
            enriched["score"] = enriched["dense_score"]
            hits.append(enriched)
        hits.sort(key=lambda item: (-float(item["dense_score"]), str(item.get("chunk_id", ""))))
        return hits[:top_k]

    def health(self) -> dict[str, Any]:
        return {
            "ready": self.ready,
            "backend": "in-memory-dense",
            "model_version": self.model_version,
            "dimensions": self.dimensions,
            "record_count": len(self._vectors),
            "error": self.error,
        }


@dataclass(frozen=True)
class QdrantDenseConfig:
    url: str
    collection_prefix: str = "knowledge"
    api_key: str | None = None
    timeout_seconds: float = 15.0
    max_retries: int = 2
    batch_size: int = 128
    read_only: bool = False


class QdrantDenseIndex:
    """Qdrant HTTP adapter kept entirely behind the Knowledge service.

    Collections are revision-scoped. A rebuild therefore writes a new
    collection and leaves older promoted collections intact for rollback; the
    public HTTP/MCP contract never exposes the collection name or payload.
    """

    def __init__(self, config: QdrantDenseConfig) -> None:
        if not config.url.startswith(("http://", "https://")):
            raise ValueError("Qdrant URL must use HTTP or HTTPS")
        if config.timeout_seconds <= 0 or config.max_retries < 0 or config.batch_size < 1:
            raise ValueError("invalid Qdrant client configuration")
        self.config = config
        self.model_version: str | None = None
        self.dimensions: int | None = None
        self.ready = False
        self.error: str | None = None
        self._collection = ""
        self._record_count = 0

    @staticmethod
    def _record_text(record: Mapping[str, Any]) -> str:
        return " ".join(
            str(value)
            for value in (
                record.get("title"),
                record.get("heading"),
                record.get("content"),
                " ".join(str(item) for item in record.get("topics") or ()),
                " ".join(str(item) for item in record.get("tags") or ()),
            )
            if value
        )

    @staticmethod
    def _point_id(chunk_id: str) -> int:
        value = int.from_bytes(hashlib.sha256(chunk_id.encode("utf-8")).digest()[:8], "big")
        return value & ((1 << 63) - 1) or 1

    def _request(self, method: str, path: str, payload: Mapping[str, Any] | None = None) -> Any:
        url = f"{self.config.url.rstrip('/')}/{path.lstrip('/')}"
        headers = {"Accept": "application/json"}
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.config.api_key:
            headers["api-key"] = self.config.api_key
        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                request = urllib.request.Request(url, data=data, headers=headers, method=method)
                with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                    raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else {}
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    return None
                last_error = error
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
                last_error = error
            if attempt < self.config.max_retries:
                continue
        raise RuntimeError("Qdrant request failed") from last_error

    def _collection_name(self, revision: str | None) -> str:
        suffix = "".join(char for char in str(revision or "current") if char.isalnum())[-32:]
        prefix = "".join(char if char.isalnum() or char in "-_" else "-" for char in self.config.collection_prefix)
        return f"{prefix[:24]}-{suffix or 'current'}"[:63]

    def _collection_info(self, collection: str, dimensions: int | None = None) -> Mapping[str, Any] | None:
        encoded = urllib.parse.quote(collection, safe="")
        existing = self._request("GET", f"collections/{encoded}")
        if not isinstance(existing, Mapping):
            return None
        result = existing.get("result")
        if not isinstance(result, Mapping):
            raise RuntimeError("Qdrant returned an invalid collection response")
        vectors = result.get("config", {})
        if isinstance(vectors, Mapping):
            vectors = vectors.get("params", {})
        if isinstance(vectors, Mapping):
            vectors = vectors.get("vectors", {})
        if dimensions is not None and isinstance(vectors, Mapping) and vectors.get("size") not in (None, dimensions):
            raise RuntimeError("Qdrant collection dimensions do not match embedding dimensions")
        return result

    def _ensure_collection(self, collection: str, dimensions: int) -> None:
        existing = self._collection_info(collection, dimensions)
        if existing is not None:
            return
        if self.config.read_only:
            raise RuntimeError("Qdrant collection is not available in read-only mode")
        encoded = urllib.parse.quote(collection, safe="")
        self._request(
            "PUT",
            f"collections/{encoded}",
            {"vectors": {"size": dimensions, "distance": "Cosine"}},
        )

    def _attach_existing_collection(
        self,
        collection: str,
        records: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
    ) -> None:
        result = self._collection_info(collection)
        if result is None:
            raise RuntimeError("Qdrant collection is not available in read-only mode")
        vectors = result.get("config", {})
        if isinstance(vectors, Mapping):
            vectors = vectors.get("params", {})
        if isinstance(vectors, Mapping):
            vectors = vectors.get("vectors", {})
        dimensions = int(vectors.get("size", 0)) if isinstance(vectors, Mapping) else 0
        if dimensions <= 0:
            raise RuntimeError("Qdrant collection dimensions are unavailable")
        expected_records = sum(1 for record in records if record.get("chunk_id"))
        points_count = int(result.get("points_count") or result.get("indexed_vectors_count") or 0)
        if expected_records and points_count and points_count < expected_records:
            raise RuntimeError("Qdrant collection is incomplete for the active revision")
        self._collection = collection
        self._record_count = points_count or expected_records
        self.model_version = provider.model_version
        self.dimensions = dimensions
        self.ready = True
        self.error = None

    def _reset_failed_state(self) -> None:
        self.ready = False
        self.error = None
        self._collection = ""
        self._record_count = 0
        self.dimensions = None

    def build(
        self,
        records: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
        *,
        revision: str | None = None,
    ) -> None:
        self._reset_failed_state()
        self.model_version = provider.model_version
        if not records:
            self.dimensions = provider.dimensions or None
            self.error = "dense index is empty"
            return
        collection = self._collection_name(revision)
        try:
            if self.config.read_only:
                self._attach_existing_collection(collection, records, provider)
                return
            vectors = provider.embed_documents([self._record_text(record) for record in records])
            if len(vectors) != len(records) or not vectors:
                raise RuntimeError("embedding provider returned incomplete vectors")
            dimensions = len(vectors[0])
            if dimensions == 0 or any(len(vector) != dimensions for vector in vectors):
                raise RuntimeError("embedding vectors have inconsistent dimensions")
            self._ensure_collection(collection, dimensions)
            encoded = urllib.parse.quote(collection, safe="")
            for start in range(0, len(records), self.config.batch_size):
                points = [
                    {
                        "id": self._point_id(str(record["chunk_id"])),
                        "vector": [float(value) for value in vector],
                        "payload": {"chunk_id": str(record["chunk_id"])},
                    }
                    for record, vector in zip(
                        records[start : start + self.config.batch_size],
                        vectors[start : start + self.config.batch_size],
                    )
                    if record.get("chunk_id")
                ]
                if points:
                    self._request("PUT", f"collections/{encoded}/points?wait=true", {"points": points})
            self._collection = collection
            self._record_count = sum(1 for record in records if record.get("chunk_id"))
            self.dimensions = dimensions
            self.ready = self._record_count > 0
            self.error = None if self.ready else "dense index is empty"
        except Exception:
            self._reset_failed_state()
            self.model_version = provider.model_version
            self.error = "Qdrant dense index build failed"

    def search(
        self,
        query: str,
        candidates: Sequence[Mapping[str, Any]],
        provider: EmbeddingProvider,
        top_k: int,
    ) -> list[dict[str, Any]]:
        if not self.ready or not self._collection:
            raise RuntimeError(self.error or "dense index is unavailable")
        candidate_by_id = {
            str(candidate.get("chunk_id")): candidate
            for candidate in candidates
            if candidate.get("chunk_id")
        }
        if not candidate_by_id:
            return []
        query_vector = provider.embed_query(query)
        collection = urllib.parse.quote(self._collection, safe="")
        payload = {
            "vector": query_vector,
            "limit": min(max(top_k, len(candidate_by_id)), 1000),
            "with_payload": ["chunk_id"],
            "filter": {"must": [{"key": "chunk_id", "match": {"any": list(candidate_by_id)}}]},
        }
        response = self._request("POST", f"collections/{collection}/points/search", payload)
        hits = response.get("result") if isinstance(response, Mapping) else None
        if not isinstance(hits, list):
            raise RuntimeError("Qdrant returned an invalid search response")
        results: list[dict[str, Any]] = []
        for hit in hits:
            if not isinstance(hit, Mapping):
                continue
            hit_payload = hit.get("payload") if isinstance(hit.get("payload"), Mapping) else {}
            chunk_id = str(hit_payload.get("chunk_id") or "")
            candidate = candidate_by_id.get(chunk_id)
            if candidate is None:
                continue
            enriched = dict(candidate)
            enriched["dense_score"] = float(hit.get("score", 0.0))
            enriched["score"] = enriched["dense_score"]
            results.append(enriched)
        return results[:top_k]

    def health(self) -> dict[str, Any]:
        return {
            "ready": self.ready,
            "backend": "qdrant-dense",
            "model_version": self.model_version,
            "dimensions": self.dimensions,
            "record_count": self._record_count,
            "error": self.error,
        }


def configured_dense_index() -> DenseIndex:
    backend = os.environ.get("KNOWLEDGE_DENSE_BACKEND", "in-memory").strip().casefold()
    if backend in {"qdrant", "qdrant-http"}:
        url = os.environ.get("KNOWLEDGE_QDRANT_URL", "").strip()
        if not url:
            raise ValueError("KNOWLEDGE_QDRANT_URL is required when KNOWLEDGE_DENSE_BACKEND=qdrant")
        read_only = os.environ.get("KNOWLEDGE_DENSE_READ_ONLY", "false").strip().casefold() in {
            "1",
            "true",
            "yes",
            "on",
        }
        return QdrantDenseIndex(
            QdrantDenseConfig(
                url=url,
                collection_prefix=os.environ.get("KNOWLEDGE_QDRANT_COLLECTION_PREFIX", "knowledge").strip() or "knowledge",
                api_key=os.environ.get("KNOWLEDGE_QDRANT_API_KEY", "").strip() or None,
                read_only=read_only,
            )
        )
    if backend not in {"in-memory", "memory", "deterministic"}:
        raise ValueError(f"unsupported dense backend: {backend}")
    return InMemoryDenseIndex()
