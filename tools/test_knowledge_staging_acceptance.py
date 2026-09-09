from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.run_knowledge_staging_acceptance import _result_failures, percentile, safe_base_url, summarize_records


class KnowledgeStagingAcceptanceTests(unittest.TestCase):
    def test_safe_base_url_drops_credentials_query_and_fragment(self):
        self.assertEqual(safe_base_url("https://user:secret@example.test:8443/api?token=bad#fragment"), "https://example.test:8443/api")

    def test_percentile_is_deterministic(self):
        self.assertEqual(percentile([3, 1, 2, 4], 0.50), 2)
        self.assertEqual(percentile([], 0.95), 0)

    def test_result_validator_checks_negative_and_provenance(self):
        case = {"id": "negative", "kind": "negative", "query": "unknown", "answerable": False}
        failures, safe = _result_failures(
            {
                "status": "empty",
                "results": [],
                "diagnostics": {"trace_id": "trace-1"},
                "index_revision": "idx-1",
            },
            case,
            "hybrid_v1",
        )
        self.assertEqual(failures, [])
        self.assertTrue(safe["passed"])

    def test_summary_exposes_latency_and_failure_without_content(self):
        summary = summarize_records(
            [
                {"case_id": "a", "passed": True, "latency_ms": 10, "failures": [], "http_status": 200},
                {"case_id": "a", "passed": False, "latency_ms": 20, "failures": ["bad"], "http_status": 503},
            ]
        )
        self.assertEqual(summary["requests"], 2)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["latency_ms"]["p95"], 20)
        self.assertNotIn("content", summary)


if __name__ == "__main__":
    unittest.main()
