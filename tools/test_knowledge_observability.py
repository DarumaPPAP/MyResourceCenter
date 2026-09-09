from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.observability import KnowledgeMetrics
from knowledge_service.rate_limit import KnowledgeRateLimiter


class KnowledgeObservabilityTests(unittest.TestCase):
    def test_metrics_are_content_free_and_report_latency(self):
        metrics = KnowledgeMetrics()
        metrics.record_retrieval(status="success", backend="hybrid", latency_ms=10, filtered_count=2)
        metrics.record_retrieval(status="empty", backend="hybrid", latency_ms=20)
        snapshot = metrics.snapshot()
        self.assertEqual(snapshot["counters"]["retrieval_requests_total|status=success|backend=hybrid"], 1)
        self.assertEqual(snapshot["counters"]["retrieval_acl_filtered_total"], 2)
        self.assertEqual(snapshot["retrieval_latency_ms"]["p95"], 10)
        self.assertIn("p99", snapshot["retrieval_latency_ms"])
        self.assertNotIn("query", json_keys(snapshot))

    def test_rate_limiter_blocks_after_limit(self):
        limiter = KnowledgeRateLimiter(limit=1, window_seconds=60)
        self.assertTrue(limiter.allow("client"))
        self.assertFalse(limiter.allow("client"))
        self.assertTrue(limiter.allow("other-client"))


def json_keys(value):
    if isinstance(value, dict):
        result = set(value)
        for child in value.values():
            result.update(json_keys(child))
        return result
    if isinstance(value, list):
        result = set()
        for child in value:
            result.update(json_keys(child))
        return result
    return set()


if __name__ == "__main__":
    unittest.main()
