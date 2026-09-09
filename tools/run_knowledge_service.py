from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.contracts import KnowledgeIdentity  # noqa: E402
from knowledge_service.embeddings import configured_embedding_provider  # noqa: E402
from knowledge_service.http import KnowledgeAuthenticator, create_server  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from knowledge_service.rate_limit import KnowledgeRateLimiter  # noqa: E402
from knowledge_service.service import KnowledgeAuditLogger, KnowledgeService  # noqa: E402


def resolve_index_state_path(runtime_dir: Path | None, explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit
    if runtime_dir is not None:
        return runtime_dir / "index-state.json"
    return ROOT / "catalog/knowledge-index-state.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the MyResourceCenter read-only Knowledge/RAG service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument(
        "--token",
        default=os.environ.get("KNOWLEDGE_SERVICE_TOKEN", "dev-token"),
        help="Bearer token for local development; do not use a static token in production",
    )
    parser.add_argument("--subject", default="local-development")
    parser.add_argument(
        "--audit-log",
        type=Path,
        default=Path(os.environ["KNOWLEDGE_AUDIT_LOG"]) if os.environ.get("KNOWLEDGE_AUDIT_LOG") else None,
    )
    parser.add_argument("--index-state", type=Path)
    parser.add_argument("--rate-limit", type=int, default=int(os.environ.get("KNOWLEDGE_RATE_LIMIT", "120")))
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        default=Path(os.environ["KNOWLEDGE_RUNTIME_DIR"]) if os.environ.get("KNOWLEDGE_RUNTIME_DIR") else None,
        help="Derived runtime state directory produced by run_knowledge_sync.py",
    )
    args = parser.parse_args()

    embedding_provider = configured_embedding_provider()
    index = KnowledgeIndexAdapter(
        ROOT,
        state_path=resolve_index_state_path(args.runtime_dir, args.index_state),
        runtime_state_dir=args.runtime_dir,
        runtime_snapshot_mode="promoted" if args.runtime_dir else "latest",
        embedding_provider=embedding_provider,
    )
    identity = KnowledgeIdentity(args.subject, ("knowledge:read",))
    service = KnowledgeService(index, audit_logger=KnowledgeAuditLogger(args.audit_log))
    server = create_server(
        service,
        KnowledgeAuthenticator({args.token: identity}, require_auth=True),
        host=args.host,
        port=args.port,
        rate_limiter=KnowledgeRateLimiter(limit=args.rate_limit),
    )
    print(f"Knowledge service listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
