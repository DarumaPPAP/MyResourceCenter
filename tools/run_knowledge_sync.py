from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.ingestion import GoogleDriveRestClient, JsonRuntimeStore, KnowledgeSyncEngine, SourceSyncError
from knowledge_service.operations import OperationLeaseUnavailable, RuntimeOperationLease


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize Google Drive knowledge sources into derived runtime records")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--mode", choices=("full", "incremental"), default="incremental")
    parser.add_argument("--folder-id", default=os.environ.get("GOOGLE_DRIVE_SOURCE_FOLDER_ID", ""))
    parser.add_argument("--state-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge")))
    args = parser.parse_args()
    if not args.folder_id:
        raise SystemExit("GOOGLE_DRIVE_SOURCE_FOLDER_ID or --folder-id is required")

    runtime_dir = args.state_dir / args.environment
    try:
        with RuntimeOperationLease(runtime_dir, f"sync:{args.environment}"):
            engine = KnowledgeSyncEngine(
                GoogleDriveRestClient.from_environment(),
                source_folder_id=args.folder_id,
                store=JsonRuntimeStore(runtime_dir),
            )
            result = engine.sync(mode=args.mode)
    except OperationLeaseUnavailable as error:
        print(json.dumps({"status": "lease_unavailable", "error": str(error)}, ensure_ascii=False))
        return 75
    except SourceSyncError as error:
        print(json.dumps({"status": "source_unavailable", "error": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps(result.__dict__, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result.status in {"READY", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
