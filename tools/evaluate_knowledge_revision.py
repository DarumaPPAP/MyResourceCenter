from __future__ import annotations

"""Run the same gold set against a candidate revision and gate promotion."""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluate_knowledge_retrieval import evaluate, load_cases  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from knowledge_service.operations import OperationLeaseUnavailable, RuntimeOperationLease, read_json, revision_record_path, write_json_atomic  # noqa: E402
from knowledge_service.service import KnowledgeService  # noqa: E402


def _gate(hybrid: dict[str, Any], lexical: dict[str, Any]) -> dict[str, Any]:
    hybrid_metrics = hybrid["metrics"]
    lexical_metrics = lexical["metrics"]
    checks = {
        "recall_at_k": float(hybrid_metrics.get("recall_at_k", 0.0)) >= 0.85,
        "mrr": float(hybrid_metrics.get("mrr", 0.0)) >= 0.80,
        "no_answer_false_positive_rate": float(hybrid_metrics.get("no_answer_false_positive_rate", 1.0)) <= 0.10,
        "provenance_completeness": float(hybrid_metrics.get("provenance_completeness", 0.0)) >= 1.0,
        "freshness_correctness": float(hybrid_metrics.get("freshness_correctness", 0.0)) >= 1.0,
        "acl_leakage": int(hybrid_metrics.get("acl_leakage", 1)) == 0,
        "expected_status_accuracy": float(hybrid_metrics.get("expected_status_accuracy", 0.0)) >= 1.0,
        "expected_document_match_accuracy": float(hybrid_metrics.get("expected_document_match_accuracy", 0.0)) >= 1.0,
        "recall_not_below_lexical": float(hybrid_metrics.get("recall_at_k", 0.0))
        >= float(lexical_metrics.get("recall_at_k", 0.0)),
        "mrr_not_below_lexical": float(hybrid_metrics.get("mrr", 0.0))
        >= float(lexical_metrics.get("mrr", 0.0)),
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "thresholds": {
            "recall_at_k_min": 0.85,
            "mrr_min": 0.80,
            "no_answer_false_positive_rate_max": 0.10,
            "provenance_completeness_min": 1.0,
            "freshness_correctness_min": 1.0,
            "acl_leakage_max": 0,
            "expected_status_accuracy_min": 1.0,
            "expected_document_match_accuracy_min": 1.0,
        },
    }


def execute(args: argparse.Namespace) -> int:
    record_path = revision_record_path(args.runtime_dir, args.revision)
    record = read_json(record_path)
    cases = load_cases(args.cases)
    index = KnowledgeIndexAdapter(
        ROOT,
        state_path=args.runtime_dir / ".evaluation-state.json",
        runtime_state_dir=args.runtime_dir,
        runtime_snapshot_mode="latest",
    )
    selected = index.hybrid_index_revision if record.get("profile") == "hybrid_v1" else index.index_revision
    if selected != args.revision:
        message = {
            "status": "failed",
            "error": "candidate revision does not match the evaluation index",
            "expected": args.revision,
            "actual": selected,
        }
        record["evaluation_status"] = "failed"
        record["evaluation"] = message
        write_json_atomic(record_path, record)
        print(json.dumps(message, ensure_ascii=False, indent=2))
        return 1

    service = KnowledgeService(index)
    lexical = evaluate(cases, service, "lexical_baseline_v1")
    hybrid = evaluate(cases, service, "hybrid_v1")
    gate = _gate(hybrid, lexical)
    report: dict[str, Any] = dict(hybrid)
    report["environment"] = args.environment
    report["profiles"] = {"lexical_baseline_v1": lexical, "hybrid_v1": hybrid}
    report["comparison"] = {
        metric: hybrid["metrics"].get(metric) - lexical["metrics"].get(metric)
        for metric in ("recall_at_k", "mrr", "precision_at_k", "source_unit_recall", "freshness_correctness", "ndcg_at_k")
        if isinstance(hybrid["metrics"].get(metric), (int, float))
        and isinstance(lexical["metrics"].get(metric), (int, float))
    }
    report["gate"] = gate
    record["evaluation_status"] = "passed" if gate["passed"] else "failed"
    record["evaluation"] = {
        "environment": args.environment,
        "evaluated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cases": len(cases),
        "gate": gate,
        "metrics": hybrid["metrics"],
    }
    write_json_atomic(record_path, record)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if gate["passed"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate and gate a candidate Knowledge Index Revision")
    parser.add_argument("--environment", default="dev")
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")),
    )
    parser.add_argument("--revision", required=True)
    parser.add_argument("--cases", type=Path, default=ROOT / "catalog/knowledge-evaluation.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if os.environ.get("KNOWLEDGE_OPERATION_LEASE_HELD") == "1":
        return execute(args)
    try:
        with RuntimeOperationLease(args.runtime_dir, f"evaluate:{args.revision}"):
            return execute(args)
    except OperationLeaseUnavailable as error:
        print(json.dumps({"status": "lease_unavailable", "error": str(error)}, ensure_ascii=False))
        return 75


if __name__ == "__main__":
    raise SystemExit(main())
