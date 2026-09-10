from __future__ import annotations

"""Validate a Knowledge release candidate before an external rollout.

This is an offline, provider-neutral release gate.  It deliberately does not
start containers or contact Google Drive, Qdrant, an embedding endpoint, or a
model provider.  The deployer may use its content-free result as the gate
immediately before changing the service image or runtime pointer.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.operations import (  # noqa: E402
    OperationLeaseUnavailable,
    RuntimeOperationLease,
    index_state_path,
    read_json,
    revision_directory,
    revision_record_path,
)


ENVIRONMENTS = {"dev", "staging", "production"}
PROFILES = {"lexical_baseline_v1", "hybrid_v1"}
REVISION_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
REQUIRED_EVALUATION_CHECKS = (
    "recall_at_k",
    "mrr",
    "no_answer_false_positive_rate",
    "provenance_completeness",
    "freshness_correctness",
    "acl_leakage",
    "expected_status_accuracy",
    "expected_document_match_accuracy",
    "recall_not_below_lexical",
    "mrr_not_below_lexical",
)
SAFE_METRICS = (
    "recall_at_k",
    "mrr",
    "precision_at_k",
    "ndcg_at_k",
    "source_unit_recall",
    "no_answer_false_positive_rate",
    "provenance_completeness",
    "freshness_correctness",
    "acl_leakage",
    "expected_status_accuracy",
    "expected_document_match_accuracy",
)


def _safe_revision(revision: str) -> bool:
    return bool(revision and REVISION_PATTERN.fullmatch(revision) and revision not in {".", ".."})


def _object(path: Path, label: str, errors: list[str]) -> dict[str, Any]:
    try:
        value = read_json(path)
    except FileNotFoundError:
        errors.append(f"{label}_missing")
        return {}
    except (OSError, ValueError, TypeError):
        errors.append(f"{label}_invalid")
        return {}
    return value


def _snapshot(runtime_dir: Path, revision: str, errors: list[str], label: str) -> dict[str, Any]:
    if not _safe_revision(revision):
        errors.append(f"{label}_revision_invalid")
        return {}
    return _object(revision_directory(runtime_dir, revision) / "runtime.json", f"{label}_runtime_snapshot", errors)


def _record_summary(record: Mapping[str, Any]) -> dict[str, Any]:
    evaluation = record.get("evaluation") if isinstance(record.get("evaluation"), Mapping) else {}
    metrics = evaluation.get("metrics") if isinstance(evaluation.get("metrics"), Mapping) else {}
    return {
        "profile": record.get("profile"),
        "validation_status": record.get("validation_status"),
        "evaluation_status": record.get("evaluation_status"),
        "document_count": record.get("document_count"),
        "chunk_count": record.get("chunk_count"),
        "source_revision": record.get("current_source_revision"),
        "evaluation_cases": evaluation.get("cases"),
        "metrics": {
            key: metrics[key]
            for key in SAFE_METRICS
            if key in metrics and isinstance(metrics[key], (int, float)) and not isinstance(metrics[key], bool)
        },
    }


def _check_revision(
    runtime_dir: Path,
    revision: str,
    *,
    environment: str,
    profile: str,
    label: str,
    require_evaluation: bool = True,
) -> tuple[list[str], dict[str, Any], dict[str, Any]]:
    errors: list[str] = []
    if not _safe_revision(revision):
        return [f"{label}_revision_invalid"], {}, {}

    record = _object(revision_record_path(runtime_dir, revision), f"{label}_record", errors)
    if not record:
        return errors, {}, {}

    if record.get("environment") != environment:
        errors.append(f"{label}_environment_mismatch")
    if record.get("profile") != profile:
        errors.append(f"{label}_profile_mismatch")
    if record.get("selected_index_revision") != revision:
        errors.append(f"{label}_selected_revision_mismatch")
    if record.get("validation_status") != "passed":
        errors.append(f"{label}_validation_not_passed")

    validation = record.get("validation")
    if not isinstance(validation, Mapping):
        errors.append(f"{label}_validation_record_missing")
    else:
        if validation.get("environment") != environment:
            errors.append(f"{label}_validation_environment_mismatch")
        for field in ("provenance_checked", "acl_smoke_checked"):
            if validation.get(field) is not True:
                errors.append(f"{label}_{field}_missing")
        if profile == "hybrid_v1" and validation.get("hybrid_checked") is not True:
            errors.append(f"{label}_hybrid_check_missing")

    evaluation = record.get("evaluation")
    if require_evaluation:
        if record.get("evaluation_status") != "passed":
            errors.append(f"{label}_evaluation_not_passed")
        if not isinstance(evaluation, Mapping):
            errors.append(f"{label}_evaluation_record_missing")
        else:
            if evaluation.get("environment") != environment:
                errors.append(f"{label}_evaluation_environment_mismatch")
            cases = evaluation.get("cases")
            if not isinstance(cases, int) or isinstance(cases, bool) or cases < 1:
                errors.append(f"{label}_evaluation_cases_missing")
            gate = evaluation.get("gate")
            if not isinstance(gate, Mapping) or gate.get("passed") is not True:
                errors.append(f"{label}_evaluation_gate_not_passed")
            else:
                checks = gate.get("checks")
                if not isinstance(checks, Mapping):
                    errors.append(f"{label}_evaluation_checks_missing")
                else:
                    for check in REQUIRED_EVALUATION_CHECKS:
                        if checks.get(check) is not True:
                            errors.append(f"{label}_evaluation_check_failed:{check}")

    snapshot = _snapshot(runtime_dir, revision, errors, label)
    if snapshot:
        if snapshot.get("last_run_status") != "READY":
            errors.append(f"{label}_source_sync_not_ready")
        snapshot_revision = snapshot.get("current_source_revision")
        record_revision = record.get("current_source_revision")
        if record_revision and snapshot_revision and record_revision != snapshot_revision:
            errors.append(f"{label}_source_revision_mismatch")

    for field in ("document_count", "chunk_count"):
        value = record.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            errors.append(f"{label}_{field}_invalid")

    return errors, record, snapshot


def validate(
    runtime_dir: Path,
    revision: str,
    *,
    environment: str,
    profile: str,
    rollback_revision: str | None = None,
    require_rollback: bool | None = None,
) -> tuple[list[str], dict[str, Any]]:
    """Return ``(errors, content_free_report)`` for a release candidate."""

    errors: list[str] = []
    if environment not in ENVIRONMENTS:
        errors.append("environment_invalid")
    if profile not in PROFILES:
        errors.append("profile_invalid")
    if not _safe_revision(revision):
        errors.append("candidate_revision_invalid")

    state_path = index_state_path(runtime_dir)
    current = _object(state_path, "current_index_state", errors) if state_path.exists() else {}
    current_revision = str(current.get("current_index_revision") or "")
    if current and current.get("status") != "READY":
        errors.append("current_index_not_ready")
    if current_revision and not _safe_revision(current_revision):
        errors.append("current_revision_invalid")

    candidate_errors, candidate, _candidate_snapshot = _check_revision(
        runtime_dir,
        revision,
        environment=environment,
        profile=profile,
        label="candidate",
    )
    errors.extend(candidate_errors)

    if require_rollback is None:
        require_rollback = environment == "production"
    selected_rollback = rollback_revision or current_revision or None
    rollback: dict[str, Any] = {}
    if selected_rollback and selected_rollback == revision:
        if rollback_revision:
            errors.append("rollback_revision_equals_candidate")
        else:
            # A post-promotion inspection may see the candidate as the
            # current pointer. It is not a rollback target; production still
            # fails below unless an older known-good revision is supplied.
            selected_rollback = None
    if require_rollback and not selected_rollback:
        errors.append("rollback_revision_required")
    if selected_rollback:
        rollback_errors, rollback_record, _rollback_snapshot = _check_revision(
            runtime_dir,
            selected_rollback,
            environment=environment,
            profile=profile,
            label="rollback",
        )
        errors.extend(rollback_errors)
        rollback = {
            "revision": selected_rollback,
            "available": not rollback_errors,
            "summary": _record_summary(rollback_record) if rollback_record else {},
        }
    else:
        rollback = {"revision": None, "available": False, "summary": {}}

    report = {
        "schemaVersion": "1.0.0",
        "tool": "knowledge-release-gate-v1",
        "environment": environment,
        "profile": profile,
        "candidate": {
            "revision": revision,
            "available": not candidate_errors,
            "summary": _record_summary(candidate) if candidate else {},
        },
        "current": {
            "revision": current_revision or None,
            "status": current.get("status") if current else None,
        },
        "rollback": rollback,
        "checks": {
            "candidate": not candidate_errors,
            "rollback": bool(rollback.get("available")) if selected_rollback else not require_rollback,
            "current_ready": not current or current.get("status") == "READY",
        },
        "errors": errors,
        "passed": not errors,
    }
    return errors, report


def _render(report: Mapping[str, Any]) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def execute(args: argparse.Namespace) -> int:
    errors, report = validate(
        args.runtime_dir,
        args.revision,
        environment=args.environment,
        profile=args.profile,
        rollback_revision=args.rollback_revision,
        require_rollback=args.require_rollback,
    )
    rendered = _render(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if not errors else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a Knowledge release candidate without external calls")
    parser.add_argument("--environment", choices=sorted(ENVIRONMENTS), default="production")
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/production")),
    )
    parser.add_argument("--revision", required=True)
    parser.add_argument("--profile", choices=sorted(PROFILES), default="hybrid_v1")
    parser.add_argument("--rollback-revision", default="")
    parser.add_argument(
        "--require-rollback",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Require a known-good rollback revision; defaults to true for production",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    args.rollback_revision = args.rollback_revision.strip() or None
    try:
        with RuntimeOperationLease(args.runtime_dir, f"release-gate:{args.environment}"):
            return execute(args)
    except OperationLeaseUnavailable as error:
        report = {
            "schemaVersion": "1.0.0",
            "tool": "knowledge-release-gate-v1",
            "environment": args.environment,
            "profile": args.profile,
            "candidate": {"revision": args.revision},
            "passed": False,
            "errors": ["lease_unavailable"],
        }
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(_render(report), encoding="utf-8")
        else:
            print(json.dumps({**report, "detail": str(error)}, ensure_ascii=False, indent=2, sort_keys=True))
        return 75


if __name__ == "__main__":
    raise SystemExit(main())
