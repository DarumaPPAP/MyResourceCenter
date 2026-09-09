from __future__ import annotations

"""Dense index adapters kept behind the Knowledge service boundary."""

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .embeddings import EmbeddingProvider, EmbeddingProviderError


@dataclass(frozen=True)
class DenseSearchHit:
    chunk_id: str
    score: float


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

    def build(self, records: Sequence[Mapping[str, Any]], provider: EmbeddingProvider) -> None:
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
