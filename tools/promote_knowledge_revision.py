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

from knowledge_service.operations import index_state_path, read_json, revision_record_path, write_json_atomic
from knowledge_service.ingestion import JsonRuntimeStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Promote a validated Knowledge Index Revision")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")))
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()

    record = read_json(revision_record_path(args.runtime_dir, args.revision))
    if record.get("selected_index_revision") != args.revision:
        raise SystemExit("revision record does not select the requested revision")
    if record.get("validation_status") != "passed":
        raise SystemExit("only a validated revision can be promoted")
    if record.get("evaluation_status") != "passed":
        raise SystemExit("only a revision with a passed evaluation gate can be promoted")
    runtime_state = JsonRuntimeStore(args.runtime_dir).load()
    if runtime_state.get("last_run_status") != "READY":
        raise SystemExit("source sync is not fully ready; partial or blocked sources cannot be promoted")
    previous_path = index_state_path(args.runtime_dir)
    if previous_path.exists():
        write_json_atomic(args.runtime_dir / "index-state.previous.json", read_json(previous_path))
    state = {
        "status": "READY",
        "source_sync_state": "synchronized" if runtime_state.get("last_run_status") == "READY" else "partial",
        "current_index_revision": args.revision,
        "active_profile": record.get("profile", "hybrid_v1"),
        "source_revision": runtime_state.get("current_source_revision"),
        "revision_record": str(revision_record_path(args.runtime_dir, args.revision).name),
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    write_json_atomic(previous_path, state)
    print(json.dumps({"status": "promoted", **state}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
