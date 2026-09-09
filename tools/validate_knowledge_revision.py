from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.contracts import KnowledgeIdentity, KnowledgeSearchRequest
from knowledge_service.embeddings import configured_embedding_provider
from knowledge_service.index import KnowledgeIndexAdapter
from knowledge_service.operations import OperationLeaseUnavailable, RuntimeOperationLease, read_json, revision_record_path, write_json_atomic
from knowledge_service.service import KnowledgeService


REQUIRED_FIELDS = (
    "chunk_id",
    "document_id",
    "title",
    "content",
    "content_hash",
    "source_uri",
    "drive_file_id",
    "source_revision",
    "source_units",
    "workspace_path",
    "evidence_id",
)


def execute(args: argparse.Namespace) -> int:
    record_path = revision_record_path(args.runtime_dir, args.revision)
    record = read_json(record_path)
    profile = str(record.get("profile") or "hybrid_v1")
    index = KnowledgeIndexAdapter(
        ROOT,
        state_path=args.runtime_dir / ".validate-state.json",
        runtime_state_dir=args.runtime_dir,
        embedding_provider=configured_embedding_provider(role="index"),
    )
    selected = index.hybrid_index_revision if profile == "hybrid_v1" else index.index_revision
    errors: list[str] = []
    if selected != args.revision:
        errors.append("candidate revision does not match the current runtime records")
    if not index.chunk_count or not index.document_count:
        errors.append("candidate index is empty")
    for chunk in index._chunks:
        missing = [field for field in REQUIRED_FIELDS if not chunk.get(field)]
        if missing:
            errors.append(f"chunk {chunk.get('chunk_id') or '<unknown>'} missing {','.join(missing)}")
    if profile == "hybrid_v1" and not index.dense_index.ready:
        errors.append("hybrid dense index is not ready")

    if not errors:
        first_chunk = index._chunks[0]
        response = KnowledgeService(index).search(
            KnowledgeSearchRequest(str(first_chunk["title"]), top_k=1, retrieval_profile=profile),
            KnowledgeIdentity("revision-validator", ("knowledge:admin",)),
        )
        if response.status != "success" or not response.results:
            errors.append("candidate smoke search did not return a result")

    if errors:
        record["validation_status"] = "failed"
        record["validation_errors"] = errors
        write_json_atomic(record_path, record)
        print(json.dumps({"status": "failed", "errors": errors}, ensure_ascii=False, indent=2))
        return 1

    record["validation_status"] = "passed"
    record["validation_errors"] = []
    record["validation"] = {
        "environment": args.environment,
        "document_count": index.document_count,
        "chunk_count": index.chunk_count,
        "provenance_checked": True,
        "acl_smoke_checked": True,
        "hybrid_checked": profile == "hybrid_v1",
    }
    write_json_atomic(record_path, record)
    print(json.dumps({"status": "passed", "revision": args.revision, "validation": record["validation"]}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a candidate Knowledge Index Revision")
    parser.add_argument("--environment", default="dev")
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/dev")))
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    if os.environ.get("KNOWLEDGE_OPERATION_LEASE_HELD") == "1":
        return execute(args)
    try:
        with RuntimeOperationLease(args.runtime_dir, f"validate:{args.revision}"):
            return execute(args)
    except OperationLeaseUnavailable as error:
        print(json.dumps({"status": "lease_unavailable", "error": str(error)}, ensure_ascii=False))
        return 75


if __name__ == "__main__":
    raise SystemExit(main())
