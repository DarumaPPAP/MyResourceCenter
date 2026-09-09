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

from knowledge_service.index import KnowledgeIndexAdapter
from knowledge_service.embeddings import configured_embedding_provider
from knowledge_service.ingestion import JsonRuntimeStore
from knowledge_service.operations import OperationLeaseUnavailable, RuntimeOperationLease, revision_directory, revision_record_path, write_json_atomic


def execute(args: argparse.Namespace) -> int:
    state_dir = args.runtime_dir
    index = KnowledgeIndexAdapter(
        ROOT,
        state_path=state_dir / ".build-state.json",
        runtime_state_dir=state_dir,
        embedding_provider=configured_embedding_provider(role="index"),
    )
    record = index.revision_record()
    selected_revision = record["hybrid_index_revision"] if args.profile == "hybrid_v1" else record["index_revision"]
    runtime_state = JsonRuntimeStore(state_dir).load()
    record.update(
        {
            "environment": args.environment,
            "profile": args.profile,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "selected_index_revision": selected_revision,
            "validation_status": "pending",
            "evaluation_status": "not_required",
            "current_source_revision": runtime_state.get("current_source_revision"),
        }
    )
    revision_directory(state_dir, selected_revision).mkdir(parents=True, exist_ok=True)
    write_json_atomic(revision_record_path(state_dir, selected_revision), record)
    snapshot = dict(runtime_state)
    write_json_atomic(revision_directory(state_dir, selected_revision) / "runtime.json", snapshot)
    print(
        json.dumps(
            {
                "environment": args.environment,
                "profile": args.profile,
                "selected_index_revision": selected_revision,
                "document_count": index.document_count,
                "chunk_count": index.chunk_count,
                "record": str(revision_record_path(state_dir, selected_revision)),
            },
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a validated candidate Knowledge Index Revision")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")))
    parser.add_argument("--profile", choices=("lexical_baseline_v1", "hybrid_v1"), default="hybrid_v1")
    args = parser.parse_args()
    if os.environ.get("KNOWLEDGE_OPERATION_LEASE_HELD") == "1":
        return execute(args)
    try:
        with RuntimeOperationLease(args.runtime_dir, f"build:{args.environment}"):
            return execute(args)
    except OperationLeaseUnavailable as error:
        print(json.dumps({"status": "lease_unavailable", "error": str(error)}, ensure_ascii=False))
        return 75


if __name__ == "__main__":
    raise SystemExit(main())
