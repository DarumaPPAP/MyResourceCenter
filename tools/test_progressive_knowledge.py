from __future__ import annotations

import json
from tempfile import TemporaryDirectory
from pathlib import Path

from knowledge_processing_state import add_evidence, finalize, initialize_workspace, integrate_evidence, mark_unit, verify_source_hash
from validate_progressive_knowledge import validate_workspace


def expect(condition: bool, message: str) -> None:
    if not condition: raise AssertionError(message)


def main() -> None:
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        document_id = initialize_workspace("sources/markdown/test.md", "Drive/test.pdf", "sha256:test", "page", 2, evidence_root=root)
        workspace = root / document_id
        expect(validate_workspace(workspace) == [], "fresh workspace must validate")
        expect(verify_source_hash(document_id, "sha256:test", evidence_root=root), "matching source hash")
        expect(not verify_source_hash(document_id, "sha256:changed", evidence_root=root), "changed source hash must be detected")
        mark_unit(document_id, 1, "complete", evidence_root=root)
        evidence_id = add_evidence(document_id, 1, "decision", "critical", "test-decision", "The source selects design A.", 1, 1, evidence_root=root)
        mark_unit(document_id, 2, "complete", evidence_root=root)
        blocked = False
        try: finalize(document_id, evidence_root=root)
        except RuntimeError: blocked = True
        expect(blocked, "critical evidence must block finalization until integrated")
        integrate_evidence(document_id, evidence_id, "採用案", evidence_root=root)
        blocked_by_representation = False
        try: finalize(document_id, evidence_root=root)
        except RuntimeError: blocked_by_representation = True
        expect(blocked_by_representation, "schema 1.1 must block finalization until representation decision is complete")
        representation = {"schemaVersion":"1.0.0","documentId":document_id,"status":"complete","decisions":[{"id":"REP-001","topic":"test-decision","importance":"critical","evidenceIds":[evidence_id],"informationShape":"reasoning","candidateScores":{"prose":5,"table":2},"bestRepresentation":"prose","visualRequired":False,"diagramType":None,"artifact":None,"reason":"single nuanced decision is clearer in prose"}]}
        (workspace / "representation.json").write_text(json.dumps(representation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        finalize(document_id, evidence_root=root)
        expect(validate_workspace(workspace) == [], "finalized workspace must validate")
    print("OK: Progressive Knowledge behavior tests")


if __name__ == "__main__": main()
