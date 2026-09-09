from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.index import KnowledgeIndexAdapter
from knowledge_service.embeddings import configured_embedding_provider


def main() -> int:
    parser = argparse.ArgumentParser(description="Show runtime Knowledge Index status")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")))
    args = parser.parse_args()
    index = KnowledgeIndexAdapter(
        ROOT,
        state_path=args.runtime_dir / "index-state.json",
        runtime_state_dir=args.runtime_dir,
        runtime_snapshot_mode="promoted",
        embedding_provider=configured_embedding_provider(role="query"),
    )
    print(json.dumps(index.health(), ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if index.health().get("ready") else 1


if __name__ == "__main__":
    raise SystemExit(main())
