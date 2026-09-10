from __future__ import annotations

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from build_reference_snapshot import build_snapshot, render_brief
    from validate_reference_snapshot import validate
except ModuleNotFoundError:  # Allow discovery from the repository root.
    from tools.build_reference_snapshot import build_snapshot, render_brief
    from tools.validate_reference_snapshot import validate


class ReferenceSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshot = build_snapshot()

    def test_snapshot_is_deterministic_and_valid(self):
        self.assertEqual(validate(self.snapshot), [])
        self.assertEqual(self.snapshot, build_snapshot())
        self.assertTrue(self.snapshot["snapshot_revision"].startswith("ref-"))

    def test_snapshot_contains_curated_and_investigation_tiers(self):
        resources = self.snapshot["resources"]
        self.assertGreater(len(resources), 0)
        self.assertTrue(any(item["eligibility"]["default"] for item in resources))
        self.assertTrue(any(item["eligibility"]["investigation"] for item in resources))
        self.assertLessEqual(
            self.snapshot["counts"]["default_eligible_resources"],
            self.snapshot["counts"]["investigation_eligible_resources"],
        )

    def test_evidence_is_compact_and_has_source_units(self):
        documents = self.snapshot["evidence_documents"]
        self.assertTrue(documents)
        for document in documents:
            self.assertTrue(document["untrusted_reference"])
            for fact in document["facts"]:
                self.assertTrue(fact["fact"])
                self.assertTrue(fact["source_units"])
                self.assertLessEqual(len(fact["fact"]), 720)

    def test_brief_explains_local_first_operation(self):
        brief = render_brief(self.snapshot)
        self.assertIn("Read this brief or the JSON snapshot locally", brief)
        self.assertIn("Google Drive `/Sources`", brief)
        self.assertNotIn("Qdrant", brief)


if __name__ == "__main__":
    unittest.main()
