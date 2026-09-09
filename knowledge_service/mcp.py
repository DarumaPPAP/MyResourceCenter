from __future__ import annotations

"""Read-only MCP adapter over the same Knowledge application service."""

import json
from typing import Any, Mapping

from .contracts import KnowledgeContractError, KnowledgeIdentity, KnowledgeSearchRequest, error_payload
from .service import KnowledgeService


MCP_PROTOCOL_VERSION = "2025-06-18"


def tool_definitions() -> list[dict[str, Any]]:
    return [
        {
            "name": "knowledge_search",
            "description": "MyResourceCenterの権限付きKnowledgeを検索し、出典付き根拠を返す",
            "inputSchema": {
                "type": "object",
                "required": ["query"],
                "additionalProperties": True,
                "properties": {
                    "query": {"type": "string", "minLength": 1},
                    "scope": {"type": "object"},
                    "filters": {"type": "object"},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 20},
                    "retrieval_profile": {"type": "string"},
                    "include_relations": {"type": "boolean"},
                    "correlation_id": {"type": "string"},
                },
            },
        },
        {
            "name": "knowledge_get_document",
            "description": "権限付きDocument概要と出典情報を取得する",
            "inputSchema": {
                "type": "object",
                "required": ["document_id"],
                "additionalProperties": False,
                "properties": {"document_id": {"type": "string", "minLength": 1}},
            },
        },
        {
            "name": "knowledge_index_status",
            "description": "現在のKnowledge IndexRevisionと同期状態を取得する",
            "inputSchema": {"type": "object", "additionalProperties": False, "properties": {}},
        },
    ]


class KnowledgeMcpAdapter:
    """Small JSON-RPC adapter; indexing and management operations are not exposed."""

    def __init__(self, service: KnowledgeService) -> None:
        self.service = service

    @staticmethod
    def _result(request_id: Any, value: Any) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
                "structuredContent": value,
            },
        }

    @staticmethod
    def _error(request_id: Any, code: int, message: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        result: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}
        if data:
            result["error"]["data"] = data
        return result

    def handle(self, payload: Mapping[str, Any], identity: KnowledgeIdentity | None) -> dict[str, Any] | None:
        request_id = payload.get("id")
        method = payload.get("method")
        params = payload.get("params") or {}
        if not isinstance(method, str) or not isinstance(params, Mapping):
            return self._error(request_id, -32600, "invalid JSON-RPC request")
        if method == "notifications/initialized":
            return None
        if method == "initialize":
            return self._result(
                request_id,
                {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "my-resource-center-knowledge", "version": "1.0.0"},
                },
            )
        if method == "tools/list":
            return self._result(request_id, {"tools": tool_definitions()})
        if method != "tools/call":
            return self._error(request_id, -32601, "method not found")
        if identity is None:
            return self._error(request_id, -32001, "authentication is required", {"code": "AUTH_REQUIRED"})

        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not isinstance(arguments, Mapping):
            return self._error(request_id, -32602, "invalid tool call")
        try:
            if name == "knowledge_search":
                request = KnowledgeSearchRequest.from_payload(arguments)
                return self._result(request_id, self.service.search(request, identity).to_dict())
            if name == "knowledge_get_document":
                document_id = arguments.get("document_id")
                if not isinstance(document_id, str):
                    raise KnowledgeContractError("INVALID_QUERY", "document_id is required")
                return self._result(request_id, self.service.get_document(document_id, identity))
            if name == "knowledge_index_status":
                return self._result(request_id, self.service.index_status())
            return self._error(request_id, -32602, "unknown read-only tool")
        except KnowledgeContractError as error:
            return self._error(request_id, -32000, error.message, error_payload(error))
