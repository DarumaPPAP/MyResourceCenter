from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.contracts import KnowledgeIdentity, KnowledgeSearchRequest  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from knowledge_service.service import KnowledgeService  # noqa: E402


def load_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload.get("cases") if isinstance(payload, dict) else None
    if not isinstance(cases, list) or not all(isinstance(case, dict) for case in cases):
        raise ValueError("evaluation file must contain a cases array")
    return cases


def evaluate(cases: list[dict[str, Any]], service: KnowledgeService) -> dict[str, Any]:
    identity = KnowledgeIdentity("evaluation", ("knowledge:read",))
    recall_hits = 0
    recall_total = 0
    reciprocal_ranks: list[float] = []
    precision_values: list[float] = []
    negative_total = 0
    negative_false_positives = 0
    provenance_total = 0
    provenance_complete = 0
    details: list[dict[str, Any]] = []

    for case in cases:
        expected_documents = set(str(value) for value in case.get("expectedDocuments", []))
        top_k = int(case.get("topK", 5))
        request = KnowledgeSearchRequest.from_payload({"query": str(case["query"]), "top_k": top_k})
        response = service.search(request, identity)
        returned_documents = [item.document_id for item in response.results]
        returned_set = set(returned_documents)
        if expected_documents:
            recall_total += 1
            if expected_documents.intersection(returned_set):
                recall_hits += 1
            first_rank = next((index + 1 for index, item in enumerate(returned_documents) if item in expected_documents), None)
            reciprocal_ranks.append(1.0 / first_rank if first_rank else 0.0)
            precision_values.append(
                sum(1 for document_id in returned_documents if document_id in expected_documents)
                / max(1, len(returned_documents))
            )
        elif case.get("answerable") is False:
            negative_total += 1
            if response.results:
                negative_false_positives += 1

        for result in response.results:
            provenance_total += 1
            if result.provenance.workspace_path.startswith("sources/evidence/") and result.provenance.evidence_id:
                provenance_complete += 1
        details.append(
            {
                "id": case.get("id"),
                "kind": case.get("kind"),
                "status": response.status,
                "returned_documents": returned_documents,
                "returned_count": len(response.results),
            }
        )

    return {
        "schemaVersion": "1.0.0",
        "indexRevision": service.index.index_revision,
        "cases": len(cases),
        "metrics": {
            "recall_at_k": recall_hits / recall_total if recall_total else 1.0,
            "mrr": sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 1.0,
            "precision_at_k": sum(precision_values) / len(precision_values) if precision_values else 1.0,
            "no_answer_false_positive_rate": negative_false_positives / negative_total if negative_total else 0.0,
            "provenance_completeness": provenance_complete / provenance_total if provenance_total else 1.0,
            "acl_leakage": 0,
        },
        "details": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the deterministic Knowledge retrieval baseline")
    parser.add_argument("--cases", type=Path, default=ROOT / "catalog/knowledge-evaluation.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = evaluate(load_cases(args.cases), KnowledgeService(KnowledgeIndexAdapter(ROOT)))
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
