from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.dense import InMemoryDenseIndex, QdrantDenseConfig, QdrantDenseIndex, cosine_similarity
from knowledge_service.embeddings import DeterministicEmbeddingProvider
from knowledge_service.hybrid import reciprocal_rank_fusion
from knowledge_service.index import KnowledgeIndexAdapter
from knowledge_service.service import KnowledgeService
from knowledge_service.contracts import KnowledgeIdentity, KnowledgeSearchRequest


class KnowledgeHybridTests(unittest.TestCase):
    def test_deterministic_embedding_is_reproducible_and_normalized(self):
        provider = DeterministicEmbeddingProvider(dimensions=32)
        first = provider.embed_query("GPU driven rendering")
        second = provider.embed_query("GPU driven rendering")
        self.assertEqual(first, second)
        self.assertAlmostEqual(cosine_similarity(first, second), 1.0, places=6)
        self.assertEqual(len(first), 32)

    def test_dense_index_filters_to_candidate_records(self):
        provider = DeterministicEmbeddingProvider(dimensions=32)
        records = [
            {"chunk_id": "A", "title": "Rendering", "content": "GPU visibility"},
            {"chunk_id": "B", "title": "Audio", "content": "Music mixing"},
        ]
        dense = InMemoryDenseIndex()
        dense.build(records, provider)
        hits = dense.search("GPU visibility", [records[0]], provider, top_k=5)
        self.assertEqual([item["chunk_id"] for item in hits], ["A"])

    def test_fusion_is_deterministic_and_preserves_source_scores(self):
        lexical = [
            {"chunk_id": "A", "document_id": "D1", "score": 0.9},
            {"chunk_id": "B", "document_id": "D2", "score": 0.8},
        ]
        dense = [
            {"chunk_id": "B", "document_id": "D2", "dense_score": 0.95},
            {"chunk_id": "A", "document_id": "D1", "dense_score": 0.8},
        ]
        first = reciprocal_rank_fusion(lexical, dense, top_k=2)
        second = reciprocal_rank_fusion(lexical, dense, top_k=2)
        self.assertEqual(first, second)
        self.assertEqual({item["chunk_id"] for item in first}, {"A", "B"})
        self.assertIn("lexical_score", first[0])
        self.assertIn("dense_score", first[0])

    def test_service_exposes_hybrid_profile_without_changing_lexical_profile(self):
        index = KnowledgeIndexAdapter(ROOT)
        service = KnowledgeService(index)
        identity = KnowledgeIdentity("hybrid-test", ("knowledge:read",))
        lexical = service.search(
            KnowledgeSearchRequest("rendering", top_k=3, retrieval_profile="lexical_baseline_v1"),
            identity,
        )
        hybrid = service.search(
            KnowledgeSearchRequest("rendering", top_k=3, retrieval_profile="hybrid_v1"),
            identity,
        )
        self.assertEqual(lexical.diagnostics.backend, "lexical")
        self.assertEqual(hybrid.diagnostics.backend, "hybrid")
        self.assertEqual(hybrid.status, "success")
        self.assertTrue(hybrid.index_revision.startswith("idx-"))
        self.assertGreaterEqual(len(hybrid.results), 1)

    def test_hybrid_confidence_floor_keeps_negative_query_empty(self):
        index = KnowledgeIndexAdapter(ROOT, hybrid_dense_min_score=0.35)
        service = KnowledgeService(index)
        response = service.search(
            KnowledgeSearchRequest(
                "quantum banana database with no matching source",
                top_k=5,
                retrieval_profile="hybrid_v1",
            ),
            KnowledgeIdentity("hybrid-negative", ("knowledge:read",)),
        )
        self.assertEqual(response.status, "empty")
        self.assertEqual(response.results, ())

    def test_qdrant_adapter_scopes_collection_to_lexical_revision(self):
        index = QdrantDenseIndex(QdrantDenseConfig("http://qdrant.test"))
        calls = []

        def fake_request(method, path, payload=None):
            calls.append((method, path, payload))
            if method == "GET":
                return None
            if method == "POST":
                return {"result": [{"score": 0.91, "payload": {"chunk_id": "A"}}]}
            return {}

        index._request = fake_request
        provider = DeterministicEmbeddingProvider(dimensions=16)
        records = [{"chunk_id": "A", "title": "Rendering", "content": "GPU visibility"}]
        index.build(records, provider, revision="idx-ABC123")
        self.assertTrue(index.ready)
        self.assertTrue(any("idxABC123" in path for _, path, _ in calls))
        hits = index.search("GPU visibility", records, provider, top_k=1)
        self.assertEqual(hits[0]["chunk_id"], "A")
        self.assertAlmostEqual(hits[0]["dense_score"], 0.91)

    def test_qdrant_read_only_mode_attaches_without_writes(self):
        index = QdrantDenseIndex(QdrantDenseConfig("http://qdrant.test", read_only=True))
        calls = []

        def fake_request(method, path, payload=None):
            calls.append((method, path, payload))
            return {
                "result": {
                    "points_count": 1,
                    "config": {"params": {"vectors": {"size": 16}}},
                }
            }

        index._request = fake_request
        provider = DeterministicEmbeddingProvider(dimensions=16)
        records = [{"chunk_id": "A", "title": "Rendering", "content": "GPU visibility"}]
        index.build(records, provider, revision="idx-ABC123")
        self.assertTrue(index.ready)
        self.assertEqual([method for method, _, _ in calls], ["GET"])
        self.assertEqual(index.health()["record_count"], 1)


if __name__ == "__main__":
    unittest.main()
