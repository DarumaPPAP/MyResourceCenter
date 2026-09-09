from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.contracts import KnowledgeIdentity  # noqa: E402
from knowledge_service.http import KnowledgeAuthenticator, create_server  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from knowledge_service.service import KnowledgeAuditLogger, KnowledgeService  # noqa: E402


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
    parser.add_argument("--audit-log", type=Path)
    parser.add_argument("--index-state", type=Path)
    args = parser.parse_args()

    index = KnowledgeIndexAdapter(ROOT, state_path=args.index_state or ROOT / "catalog/knowledge-index-state.json")
    identity = KnowledgeIdentity(args.subject, ("knowledge:read",))
    service = KnowledgeService(index, audit_logger=KnowledgeAuditLogger(args.audit_log))
    server = create_server(
        service,
        KnowledgeAuthenticator({args.token: identity}, require_auth=True),
        host=args.host,
        port=args.port,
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
