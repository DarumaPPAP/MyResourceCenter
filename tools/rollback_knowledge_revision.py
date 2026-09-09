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
from knowledge_service.operations import index_state_path, read_json, revision_directory, revision_record_path, write_json_atomic


def main() -> int:
    parser = argparse.ArgumentParser(description="Rollback runtime Knowledge records and Current pointer")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")))
    parser.add_argument("--to", dest="revision", required=True)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()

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
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    write_json_atomic(index_state_path(args.runtime_dir), state)
    print(json.dumps({"status": "rolled_back", **state}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
