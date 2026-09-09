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

    def test_result_validator_checks_all_documents_status_and_freshness(self):
        case = {
            "id": "cross",
            "kind": "cross_document",
            "expectedDocuments": ["DOC-A", "DOC-B"],
            "expectedDocumentsMode": "all",
            "expectedSourceRevisions": ["source-2"],
            "expectedStatus": "success",
        }
        failures, safe = _result_failures(
            {
                "status": "success",
                "results": [
                    {"document_id": "DOC-A", "source_revision": "source-1", "provenance": {"workspace_path": "sources/evidence/DOC-A", "evidence_id": "E-A"}},
                    {"document_id": "DOC-B", "source_revision": "source-2", "provenance": {"workspace_path": "sources/evidence/DOC-B", "evidence_id": "E-B"}},
                ],
                "diagnostics": {"trace_id": "trace-2"},
                "index_revision": "idx-2",
            },
            case,
            "hybrid_v1",
        )
        self.assertEqual(failures, [])
        self.assertTrue(safe["expected_documents_hit"])
        self.assertTrue(safe["expected_source_revision_hit"])

    def test_result_validator_accepts_explicit_permission_block(self):
        case = {
            "id": "permission",
            "kind": "permission",
            "expectedDocuments": [],
            "expectedStatus": "blocked",
            "answerable": False,
        }
        failures, safe = _result_failures(
            {
                "status": "blocked",
                "results": [],
                "diagnostics": {"trace_id": "trace-3"},
                "index_revision": "idx-3",
            },
            case,
            "hybrid_v1",
        )
        self.assertEqual(failures, [])
        self.assertTrue(safe["expected_status_hit"])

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
