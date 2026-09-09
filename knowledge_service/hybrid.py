from __future__ import annotations

"""Deterministic lexical/dense rank fusion."""

from typing import Any, Mapping, Sequence


def reciprocal_rank_fusion(
    lexical: Sequence[Mapping[str, Any]],
    dense: Sequence[Mapping[str, Any]],
    *,
    top_k: int,
    lexical_weight: float = 0.5,
    dense_weight: float = 0.5,
    rank_constant: float = 60.0,
) -> list[dict[str, Any]]:
    if lexical_weight < 0 or dense_weight < 0 or lexical_weight + dense_weight <= 0:
        raise ValueError("fusion weights must be non-negative and not both zero")
    by_chunk: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}
    for rank, item in enumerate(lexical, start=1):
        chunk_id = str(item.get("chunk_id") or "")
        if not chunk_id:
            continue
        by_chunk.setdefault(chunk_id, dict(item))
        scores[chunk_id] = scores.get(chunk_id, 0.0) + lexical_weight * rank_constant / (rank_constant + rank)
        by_chunk[chunk_id]["lexical_score"] = float(item.get("score", 0.0))
    for rank, item in enumerate(dense, start=1):
        chunk_id = str(item.get("chunk_id") or "")
        if not chunk_id:
            continue
        by_chunk.setdefault(chunk_id, dict(item))
        scores[chunk_id] = scores.get(chunk_id, 0.0) + dense_weight * rank_constant / (rank_constant + rank)
        by_chunk[chunk_id]["dense_score"] = float(item.get("dense_score", item.get("score", 0.0)))

    max_score = max(scores.values(), default=1.0)
    fused: list[dict[str, Any]] = []
    for chunk_id, item in by_chunk.items():
        item["score"] = scores[chunk_id] / max_score if max_score else 0.0
        item["retrieval_backend"] = "hybrid"
        fused.append(item)
    fused.sort(key=lambda item: (-float(item["score"]), str(item.get("document_id", "")), str(item.get("chunk_id", ""))))
    return fused[:top_k]
