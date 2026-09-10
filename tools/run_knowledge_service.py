from __future__ import annotations

import argparse
import json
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


def resolve_authenticator(identity_map: Path | None, fallback_token: str, fallback_subject: str) -> KnowledgeAuthenticator:
    if identity_map:
        return KnowledgeAuthenticator.from_json_file(identity_map)
    raw_map = os.environ.get("KNOWLEDGE_TOKEN_IDENTITIES", "").strip()
    if raw_map:
        return KnowledgeAuthenticator.from_identity_map(json.loads(raw_map))
    if not fallback_token:
        raise ValueError("KNOWLEDGE_SERVICE_TOKEN or an identity map is required")
    return KnowledgeAuthenticator(
        {fallback_token: KnowledgeIdentity(fallback_subject, ("knowledge:read",))},
        require_auth=True,
    )


def main() -> int:
    configured_environment = os.environ.get("KNOWLEDGE_ENVIRONMENT", "dev").strip().casefold()
    parser = argparse.ArgumentParser(description="Run the MyResourceCenter read-only Knowledge/RAG service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument(
        "--environment",
        choices=("dev", "staging", "production"),
        default=configured_environment,
        help="Deployment environment; non-dev environments never use the local dev token fallback",
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("KNOWLEDGE_SERVICE_TOKEN", "dev-token" if configured_environment == "dev" else ""),
        help="Bearer token for local development; do not use a static token in production",
    )
    parser.add_argument("--subject", default="local-development")
    parser.add_argument(
        "--identity-map",
        type=Path,
        default=Path(os.environ["KNOWLEDGE_IDENTITY_MAP_FILE"]) if os.environ.get("KNOWLEDGE_IDENTITY_MAP_FILE") else None,
        help="JSON secret mapping bearer tokens to server-side subject/scopes/client_id",
    )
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
    if configured_environment not in {"dev", "staging", "production"}:
        parser.error("KNOWLEDGE_ENVIRONMENT must be dev, staging, or production")
    if args.environment != "dev" and args.token.strip() == "dev-token":
        parser.error("dev-token is only permitted in the dev environment")

    embedding_provider = configured_embedding_provider(role="query")
    index = KnowledgeIndexAdapter(
        ROOT,
        state_path=resolve_index_state_path(args.runtime_dir, args.index_state),
        runtime_state_dir=args.runtime_dir,
        runtime_snapshot_mode="promoted" if args.runtime_dir else "latest",
        embedding_provider=embedding_provider,
    )
    service = KnowledgeService(index, audit_logger=KnowledgeAuditLogger(args.audit_log))
    server = create_server(
        service,
        resolve_authenticator(args.identity_map, args.token, args.subject),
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
