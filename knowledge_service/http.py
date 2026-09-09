from __future__ import annotations

"""HTTP transport for the v1 Knowledge API and the read-only MCP adapter."""

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import unquote, urlparse

from .contracts import KnowledgeAuthorizationError, KnowledgeContractError, KnowledgeIdentity, KnowledgeSearchRequest
from .mcp import KnowledgeMcpAdapter
from .rate_limit import KnowledgeRateLimiter
from .service import KnowledgeService


MAX_BODY_BYTES = 1_048_576


class KnowledgeAuthenticator:
    """Bearer-token resolver. Token values are never returned or written to audit logs."""

    def __init__(self, tokens: Mapping[str, KnowledgeIdentity], *, require_auth: bool = True) -> None:
        self._tokens = dict(tokens)
        self.require_auth = require_auth

    @classmethod
    def from_identity_map(cls, payload: Any) -> "KnowledgeAuthenticator":
        """Build a server-side token-to-identity map without exposing tokens."""

        raw_entries: Any = payload.get("tokens") if isinstance(payload, Mapping) and "tokens" in payload else payload
        if isinstance(raw_entries, Mapping):
            entries = [
                {**spec, "token": token}
                for token, spec in raw_entries.items()
                if isinstance(spec, Mapping)
            ]
        elif isinstance(raw_entries, list):
            entries = raw_entries
        else:
            raise ValueError("identity map must contain token entries")

        identities: dict[str, KnowledgeIdentity] = {}
        for entry in entries:
            if not isinstance(entry, Mapping):
                raise ValueError("identity map contains an invalid entry")
            token = str(entry.get("token") or "").strip()
            subject = str(entry.get("subject") or "").strip()
            scopes = entry.get("scopes") or ()
            client_id = str(entry.get("client_id") or "").strip() or None
            if not token or not subject or not isinstance(scopes, (list, tuple)):
                raise ValueError("identity map contains incomplete identity data")
            identities[token] = KnowledgeIdentity(subject, tuple(str(scope) for scope in scopes if scope), client_id)
        if not identities:
            raise ValueError("identity map contains no identities")
        return cls(identities, require_auth=True)

    @classmethod
    def from_json_file(cls, path: Path) -> "KnowledgeAuthenticator":
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ValueError("identity map could not be loaded") from error
        return cls.from_identity_map(payload)

    def resolve(self, headers: Mapping[str, str], *, required: bool | None = None) -> KnowledgeIdentity | None:
        must_authenticate = self.require_auth if required is None else required
        authorization = headers.get("Authorization", "")
        if not authorization:
            if must_authenticate:
                raise KnowledgeAuthorizationError()
            return None
        scheme, _, token = authorization.partition(" ")
        if scheme.casefold() != "bearer" or not token or token not in self._tokens:
            raise KnowledgeAuthorizationError("AUTH_REQUIRED", "authentication is required")
        return self._tokens[token]


class KnowledgeHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        address: tuple[str, int],
        service: KnowledgeService,
        authenticator: KnowledgeAuthenticator,
        rate_limiter: KnowledgeRateLimiter | None = None,
    ):
        self.knowledge_service = service
        self.knowledge_authenticator = authenticator
        self.knowledge_mcp = KnowledgeMcpAdapter(service)
        self.knowledge_rate_limiter = rate_limiter
        super().__init__(address, KnowledgeRequestHandler)


class KnowledgeRequestHandler(BaseHTTPRequestHandler):
    server: KnowledgeHTTPServer
    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *_args: Any) -> None:
        # The service owns structured audit logging. Avoid emitting request
        # headers or query data to the default process log.
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Any:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise KnowledgeContractError("INVALID_QUERY", "invalid request body length") from error
        if length < 0 or length > MAX_BODY_BYTES:
            raise KnowledgeContractError("INVALID_QUERY", "request body is too large")
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise KnowledgeContractError("INVALID_QUERY", "request body must be valid JSON") from error

    def _with_transport_correlation(self, payload: Any) -> Any:
        """Prefer the transport trace over a caller-controlled body value."""

        correlation_id = self.headers.get("X-Correlation-ID") or self.headers.get("X-Trace-ID")
        if not correlation_id or not isinstance(payload, Mapping):
            return payload
        enriched = dict(payload)
        if urlparse(self.path).path == "/mcp":
            params = enriched.get("params")
            if not isinstance(params, Mapping) or params.get("name") != "knowledge_search":
                return enriched
            arguments = params.get("arguments")
            if not isinstance(arguments, Mapping):
                return enriched
            enriched_params = dict(params)
            enriched_arguments = dict(arguments)
            enriched_arguments["correlation_id"] = correlation_id
            enriched_params["arguments"] = enriched_arguments
            enriched["params"] = enriched_params
            return enriched
        enriched["correlation_id"] = correlation_id
        return enriched

    @staticmethod
    def _error_status(error: KnowledgeContractError) -> int:
        if error.code == "AUTH_REQUIRED":
            return HTTPStatus.UNAUTHORIZED
        if error.code == "FORBIDDEN_SCOPE":
            return HTTPStatus.FORBIDDEN
        if error.code == "RATE_LIMITED":
            return HTTPStatus.TOO_MANY_REQUESTS
        if error.code == "DOCUMENT_NOT_FOUND":
            return HTTPStatus.NOT_FOUND
        if error.code in {"BACKEND_TIMEOUT", "BACKEND_PARTIAL_FAILURE", "INDEX_UNAVAILABLE", "ORIGINAL_UNREADABLE"}:
            return HTTPStatus.SERVICE_UNAVAILABLE
        return HTTPStatus.BAD_REQUEST

    def _handle_error(self, error: KnowledgeContractError) -> None:
        self._send_json(self._error_status(error), {"error": {"code": error.code, "message": error.message}})

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/livez":
            self._send_json(HTTPStatus.OK, {"status": "alive"})
            return
        if path == "/readyz":
            health = self.server.knowledge_service.index_status()
            status = HTTPStatus.OK if health.get("ready") else HTTPStatus.SERVICE_UNAVAILABLE
            self._send_json(status, {"status": "ready" if health.get("ready") else "not_ready", "health": health})
            return
        if path == "/v1/knowledge/health":
            self._send_json(HTTPStatus.OK, self.server.knowledge_service.index_status())
            return
        if path.startswith("/v1/knowledge/documents/"):
            try:
                identity = self.server.knowledge_authenticator.resolve(self.headers)
                document_id = unquote(path.removeprefix("/v1/knowledge/documents/"))
                if not identity:
                    raise KnowledgeAuthorizationError()
                self._send_json(HTTPStatus.OK, self.server.knowledge_service.get_document(document_id, identity))
            except KnowledgeContractError as error:
                self._handle_error(error)
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "NOT_FOUND", "message": "endpoint not found"}})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            limiter = self.server.knowledge_rate_limiter
            if limiter and not limiter.allow(self.client_address[0]):
                raise KnowledgeContractError("RATE_LIMITED", "request rate limit exceeded")
            payload = self._with_transport_correlation(self._read_json())
            if path == "/v1/knowledge/search":
                identity = self.server.knowledge_authenticator.resolve(self.headers)
                if identity is None:
                    raise KnowledgeAuthorizationError()
                request = KnowledgeSearchRequest.from_payload(payload)
                self._send_json(HTTPStatus.OK, self.server.knowledge_service.search(request, identity).to_dict())
                return
            if path == "/mcp":
                if not isinstance(payload, Mapping):
                    raise KnowledgeContractError("INVALID_QUERY", "MCP request must be an object")
                method = payload.get("method")
                identity = self.server.knowledge_authenticator.resolve(
                    self.headers,
                    required=method == "tools/call",
                )
                response = self.server.knowledge_mcp.handle(payload, identity)
                if response is None:
                    self.send_response(HTTPStatus.NO_CONTENT)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                else:
                    self._send_json(HTTPStatus.OK, response)
                return
            # Management endpoints intentionally have no route in this
            # process; rebuild/publish/rollback belong to a separately
            # authorized control plane.
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"code": "NOT_FOUND", "message": "endpoint not found"}})
        except KnowledgeContractError as error:
            self._handle_error(error)


def create_server(
    service: KnowledgeService,
    authenticator: KnowledgeAuthenticator,
    host: str = "127.0.0.1",
    port: int = 8080,
    rate_limiter: KnowledgeRateLimiter | None = None,
) -> KnowledgeHTTPServer:
    return KnowledgeHTTPServer((host, port), service, authenticator, rate_limiter)
