from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.ingestion import GoogleDriveRestClient, JsonRuntimeStore, KnowledgeSyncEngine


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize Google Drive knowledge sources into derived runtime records")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--mode", choices=("full", "incremental"), default="incremental")
    parser.add_argument("--folder-id", default=os.environ.get("GOOGLE_DRIVE_SOURCE_FOLDER_ID", ""))
    parser.add_argument("--state-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge")))
    args = parser.parse_args()
    access_token = os.environ.get("GOOGLE_DRIVE_ACCESS_TOKEN", "")
    if not access_token:
        raise SystemExit("GOOGLE_DRIVE_ACCESS_TOKEN is required; credentials are never accepted from source files")
    if not args.folder_id:
        raise SystemExit("GOOGLE_DRIVE_SOURCE_FOLDER_ID or --folder-id is required")

    engine = KnowledgeSyncEngine(
        GoogleDriveRestClient(access_token),
        source_folder_id=args.folder_id,
        store=JsonRuntimeStore(args.state_dir / args.environment),
    )
    result = engine.sync(mode=args.mode)
    print(json.dumps(result.__dict__, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result.status in {"READY", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
