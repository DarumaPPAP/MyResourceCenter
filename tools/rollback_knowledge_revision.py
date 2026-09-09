from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.ingestion import JsonRuntimeStore
from knowledge_service.operations import (
    OperationLeaseUnavailable,
    RuntimeOperationLease,
    append_operation_audit,
    index_state_path,
    read_json,
    revision_directory,
    revision_record_path,
    write_json_atomic,
)


def execute(args: argparse.Namespace) -> int:
    previous_path = index_state_path(args.runtime_dir)
    previous_revision = read_json(previous_path).get("current_index_revision") if previous_path.exists() else None
    record = read_json(revision_record_path(args.runtime_dir, args.revision))
    if record.get("validation_status") != "passed":
        raise SystemExit("only a validated revision can be restored")
    snapshot_path = revision_directory(args.runtime_dir, args.revision) / "runtime.json"
    snapshot = read_json(snapshot_path)
    JsonRuntimeStore(args.runtime_dir).save(snapshot)
    state = {
        "status": "READY",
        "source_sync_state": "rollback",
        "current_index_revision": args.revision,
        "active_profile": record.get("profile", "hybrid_v1"),
        "source_revision": record.get("current_source_revision"),
        "revision_record": str(revision_record_path(args.runtime_dir, args.revision).name),
        "rollback_reason": args.reason,
        "last_sync_run_id": snapshot.get("last_run_id"),
        "last_sync_started_at": snapshot.get("last_run_started_at"),
        "last_sync_finished_at": snapshot.get("last_run_finished_at"),
        "last_successful_sync_at": snapshot.get("last_successful_sync_at"),
        "last_sync_duration_ms": snapshot.get("last_run_duration_ms"),
        "sync_counts": {
            "changed": snapshot.get("last_run_changed_count", 0),
            "unchanged": snapshot.get("last_run_unchanged_count", 0),
            "deleted": snapshot.get("last_run_deleted_count", 0),
            "failed": snapshot.get("last_run_failed_count", 0),
            "blocked": snapshot.get("last_run_blocked_count", 0),
        },
        "last_evaluation_at": record.get("evaluation", {}).get("evaluated_at") if isinstance(record.get("evaluation"), dict) else None,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    write_json_atomic(index_state_path(args.runtime_dir), state)
    append_operation_audit(
        args.runtime_dir,
        {
            "event": "index_rolled_back",
            "environment": args.environment,
            "revision": args.revision,
            "previous_revision": previous_revision,
            "reason": args.reason,
            "profile": state["active_profile"],
        },
    )
    print(json.dumps({"status": "rolled_back", **state}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Rollback runtime Knowledge records and Current pointer")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")))
    parser.add_argument("--to", dest="revision", required=True)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    if os.environ.get("KNOWLEDGE_OPERATION_LEASE_HELD") == "1":
        return execute(args)
    try:
        with RuntimeOperationLease(args.runtime_dir, f"rollback:{args.revision}"):
            return execute(args)
    except OperationLeaseUnavailable as error:
        print(json.dumps({"status": "lease_unavailable", "error": str(error)}, ensure_ascii=False))
        return 75


if __name__ == "__main__":
    raise SystemExit(main())
