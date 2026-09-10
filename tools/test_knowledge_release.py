from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from check_knowledge_release import validate
from knowledge_service.operations import index_state_path, revision_directory, revision_record_path, write_json_atomic


CHECKS = {
    "recall_at_k": True,
    "mrr": True,
    "no_answer_false_positive_rate": True,
    "provenance_completeness": True,
    "freshness_correctness": True,
    "acl_leakage": True,
    "expected_status_accuracy": True,
    "expected_document_match_accuracy": True,
    "recall_not_below_lexical": True,
    "mrr_not_below_lexical": True,
}


def write_revision(runtime_dir: Path, revision: str, *, environment: str = "production", passed: bool = True) -> None:
    record = {
        "environment": environment,
        "profile": "hybrid_v1",
        "selected_index_revision": revision,
        "validation_status": "passed" if passed else "failed",
        "evaluation_status": "passed" if passed else "failed",
        "document_count": 2,
        "chunk_count": 3,
        "current_source_revision": "src-1",
        "validation": {
            "environment": environment,
            "provenance_checked": True,
            "acl_smoke_checked": True,
            "hybrid_checked": True,
        },
        "evaluation": {
            "environment": environment,
            "cases": 7,
            "gate": {"passed": passed, "checks": CHECKS if passed else {**CHECKS, "acl_leakage": False}},
            "metrics": {"recall_at_k": 1.0, "mrr": 1.0, "acl_leakage": 0},
        },
    }
    write_json_atomic(revision_record_path(runtime_dir, revision), record)
    write_json_atomic(
        revision_directory(runtime_dir, revision) / "runtime.json",
        {"last_run_status": "READY", "current_source_revision": "src-1"},
    )


class KnowledgeReleaseGateTests(unittest.TestCase):
    def test_production_requires_explicit_or_current_known_good_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime_dir = Path(directory)
            write_revision(runtime_dir, "idx-candidate", passed=True)
            errors, report = validate(
                runtime_dir,
                "idx-candidate",
                environment="production",
                profile="hybrid_v1",
            )
            self.assertIn("rollback_revision_required", errors)
            self.assertFalse(report["passed"])

    def test_candidate_and_rollback_must_both_pass_the_full_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime_dir = Path(directory)
            write_revision(runtime_dir, "idx-old-good", passed=True)
            write_revision(runtime_dir, "idx-candidate", passed=True)
            write_json_atomic(index_state_path(runtime_dir), {"status": "READY", "current_index_revision": "idx-old-good"})
            errors, report = validate(
                runtime_dir,
                "idx-candidate",
                environment="production",
                profile="hybrid_v1",
                rollback_revision="idx-old-good",
            )
            self.assertEqual(errors, [])
            self.assertTrue(report["passed"])
            self.assertEqual(report["rollback"]["revision"], "idx-old-good")
            self.assertNotIn("content", json.dumps(report))

    def test_failed_evaluation_and_unsafe_revision_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime_dir = Path(directory)
            write_revision(runtime_dir, "idx-old-good", passed=True)
            write_revision(runtime_dir, "idx-candidate", passed=False)
            errors, _report = validate(
                runtime_dir,
                "../idx-candidate",
                environment="production",
                profile="hybrid_v1",
                rollback_revision="idx-old-good",
            )
            self.assertIn("candidate_revision_invalid", errors)

            errors, _report = validate(
                runtime_dir,
                "idx-candidate",
                environment="production",
                profile="hybrid_v1",
                rollback_revision="idx-old-good",
            )
            self.assertTrue(any(item.startswith("candidate_evaluation") for item in errors))

    def test_staging_can_use_current_revision_as_rollback(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime_dir = Path(directory)
            write_revision(runtime_dir, "idx-old-good", environment="staging", passed=True)
            write_revision(runtime_dir, "idx-candidate", environment="staging", passed=True)
            write_json_atomic(index_state_path(runtime_dir), {"status": "READY", "current_index_revision": "idx-old-good"})
            errors, report = validate(
                runtime_dir,
                "idx-candidate",
                environment="staging",
                profile="hybrid_v1",
            )
            self.assertEqual(errors, [])
            self.assertTrue(report["passed"])


if __name__ == "__main__":
    unittest.main()
