from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.contracts import KnowledgeIdentity, KnowledgeSearchRequest  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from knowledge_service.service import KnowledgeService  # noqa: E402


EXPECTED_STATUSES = {"success", "empty", "partial", "stale", "blocked", "unavailable"}
EXPECTED_DOCUMENT_MODES = {"any", "all"}


def load_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload.get("cases") if isinstance(payload, dict) else None
    if not isinstance(cases, list) or not all(isinstance(case, dict) for case in cases):
        raise ValueError("evaluation file must contain a cases array")
    return cases


def _percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(len(ordered) * fraction) - 1))
    return ordered[index]


def _ndcg(relevances: list[int], ideal_count: int, top_k: int, ideal_relevance: int = 1) -> float:
    def dcg(values: list[int]) -> float:
        return sum((2**value - 1) / math.log2(index + 2) for index, value in enumerate(values[:top_k]))

    ideal = [ideal_relevance] * min(ideal_count, top_k)
    ideal_score = dcg(ideal)
    return dcg(relevances) / ideal_score if ideal_score else 1.0


def evaluate(
    cases: list[dict[str, Any]],
    service: KnowledgeService,
    profile: str,
    *,
    provenance_prefixes: tuple[str, ...] = ("sources/evidence/", "runtime/knowledge/"),
) -> dict[str, Any]:
    identity = KnowledgeIdentity("evaluation", ("knowledge:read",))
    recall_sum = 0.0
    recall_total = 0
    reciprocal_ranks: list[float] = []
    precision_values: list[float] = []
    negative_total = 0
    negative_false_positives = 0
    provenance_total = 0
    provenance_complete = 0
    source_unit_total = 0
    source_unit_hits = 0
    freshness_total = 0
    freshness_hits = 0
    acl_leakage = 0
    expected_status_total = 0
    expected_status_hits = 0
    expected_document_match_total = 0
    expected_document_match_hits = 0
    ndcg_values: list[float] = []
    latencies: list[int] = []
    details: list[dict[str, Any]] = []

    for case in cases:
        expected_documents = set(str(value) for value in case.get("expectedDocuments", []))
        top_k = int(case.get("topK", 5))
        document_match_mode = str(case.get("expectedDocumentsMode") or "any")
        if document_match_mode not in EXPECTED_DOCUMENT_MODES:
            raise ValueError(f"expectedDocumentsMode must be any or all: {case.get('id')}")
        expected_status = case.get("expectedStatus")
        if expected_status is not None:
            expected_status = str(expected_status)
            if expected_status not in EXPECTED_STATUSES:
                raise ValueError(f"expectedStatus is not supported: {case.get('id')}")
        case_scopes = case.get("allowedScopes") or ["knowledge:read"]
        if not isinstance(case_scopes, list):
            raise ValueError(f"allowedScopes must be an array: {case.get('id')}")
        identity = KnowledgeIdentity(
            str(case.get("subject") or "evaluation"),
            tuple(str(scope) for scope in case_scopes if scope),
            str(case.get("clientId") or "") or None,
        )
        request = KnowledgeSearchRequest.from_payload(
            {"query": str(case["query"]), "top_k": top_k, "retrieval_profile": profile}
        )
        response = service.search(request, identity)
        returned_documents = [item.document_id for item in response.results]
        returned_set = set(returned_documents)
        status_hit = expected_status is None or response.status == expected_status
        if expected_status is not None:
            expected_status_total += 1
            expected_status_hits += int(status_hit)
        expected_document_match = (
            expected_documents.issubset(returned_set)
            if document_match_mode == "all"
            else bool(expected_documents.intersection(returned_set))
        ) if expected_documents else True
        if expected_documents:
            expected_document_match_total += 1
            expected_document_match_hits += int(expected_document_match)
        expected_source_units = {str(value) for value in case.get("expectedSourceUnits", [])}
        expected_source_revisions = {str(value) for value in case.get("expectedSourceRevisions", [])}
        forbidden_documents = {str(value) for value in case.get("forbiddenDocuments", [])}
        if forbidden_documents:
            acl_leakage += sum(1 for document_id in returned_documents if document_id in forbidden_documents)
        relevances = []
        seen_relevant_documents: set[str] = set()
        for item in response.results:
            relevant = item.document_id in expected_documents and item.document_id not in seen_relevant_documents
            if relevant:
                seen_relevant_documents.add(item.document_id)
            relevances.append(1 if relevant else 0)
        if expected_documents:
            recall_total += 1
            document_hits = expected_documents.intersection(returned_set)
            recall_sum += len(document_hits) / len(expected_documents)
            first_rank = next((index + 1 for index, item in enumerate(returned_documents) if item in expected_documents), None)
            reciprocal_ranks.append(1.0 / first_rank if first_rank else 0.0)
            precision_values.append(
                sum(1 for document_id in returned_documents if document_id in expected_documents)
                / max(1, len(returned_documents))
            )
            ndcg_values.append(_ndcg(relevances, len(expected_documents), top_k))
            if expected_source_units:
                source_unit_total += 1
                if any(expected_source_units.intersection(item.source_units) for item in response.results):
                    source_unit_hits += 1
        if expected_source_revisions:
            freshness_total += 1
            if any(item.source_revision in expected_source_revisions for item in response.results):
                freshness_hits += 1
        elif case.get("answerable") is False:
            negative_total += 1
            if response.results:
                negative_false_positives += 1

        for result in response.results:
            provenance_total += 1
            if result.provenance.workspace_path.startswith(provenance_prefixes) and result.provenance.evidence_id:
                provenance_complete += 1
        latencies.append(int(response.diagnostics.latency_ms))
        details.append(
            {
                "id": case.get("id"),
                "kind": case.get("kind"),
                "status": response.status,
                "expected_status": expected_status,
                "expected_status_hit": status_hit,
                "returned_documents": returned_documents,
                "returned_count": len(response.results),
                "expected_documents_mode": document_match_mode,
                "expected_documents_hit": expected_document_match,
                "expected_document_count": len(expected_documents),
                "returned_expected_document_count": len(expected_documents.intersection(returned_set)),
                "latency_ms": response.diagnostics.latency_ms,
                "expected_source_units_hit": bool(
                    expected_source_units
                    and any(expected_source_units.intersection(item.source_units) for item in response.results)
                ),
                "expected_source_revisions_hit": bool(
                    expected_source_revisions
                    and any(item.source_revision in expected_source_revisions for item in response.results)
                ),
                "acl_leakage": sum(1 for document_id in returned_documents if document_id in forbidden_documents),
            }
        )

    return {
        "schemaVersion": "1.0.0",
        "profile": profile,
        "indexRevision": service.index.hybrid_index_revision if profile == "hybrid_v1" else service.index.index_revision,
        "cases": len(cases),
        "metrics": {
            "recall_at_k": recall_sum / recall_total if recall_total else 1.0,
            "mrr": sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 1.0,
            "precision_at_k": sum(precision_values) / len(precision_values) if precision_values else 1.0,
            "no_answer_false_positive_rate": negative_false_positives / negative_total if negative_total else 0.0,
            "provenance_completeness": provenance_complete / provenance_total if provenance_total else 1.0,
            "source_unit_recall": source_unit_hits / source_unit_total if source_unit_total else 1.0,
            "freshness_correctness": freshness_hits / freshness_total if freshness_total else 1.0,
            "ndcg_at_k": sum(ndcg_values) / len(ndcg_values) if ndcg_values else 1.0,
            "latency_ms": {
                "p50": _percentile(latencies, 0.50),
                "p95": _percentile(latencies, 0.95),
                "p99": _percentile(latencies, 0.99),
                "max": max(latencies, default=0),
            },
            "acl_leakage": acl_leakage,
            "expected_status_accuracy": expected_status_hits / expected_status_total if expected_status_total else 1.0,
            "expected_document_match_accuracy": (
                expected_document_match_hits / expected_document_match_total
                if expected_document_match_total
                else 1.0
            ),
        },
        "details": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Lexical and Hybrid Knowledge retrieval on one gold set")
    parser.add_argument("--cases", type=Path, default=ROOT / "catalog/knowledge-evaluation.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = load_cases(args.cases)
    service = KnowledgeService(KnowledgeIndexAdapter(ROOT))
    lexical = evaluate(cases, service, "lexical_baseline_v1")
    hybrid = evaluate(cases, service, "hybrid_v1")
    report = dict(hybrid)
    report["profiles"] = {
        "lexical_baseline_v1": lexical,
        "hybrid_v1": hybrid,
    }
    report["comparison"] = {
        metric: hybrid["metrics"].get(metric) - lexical["metrics"].get(metric)
        for metric in ("recall_at_k", "mrr", "precision_at_k", "source_unit_recall", "freshness_correctness", "ndcg_at_k")
        if isinstance(hybrid["metrics"].get(metric), (int, float))
        and isinstance(lexical["metrics"].get(metric), (int, float))
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
