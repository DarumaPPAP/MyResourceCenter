# Knowledge/RAG Service v1

MyResourceCenter owns retrieval, provenance, revision reporting, and server-side security trimming. The service reads the existing structured Evidence/Search Index builders; it does not copy Google Drive originals into the repository.

## Run locally

```bash
python tools/run_knowledge_service.py --port 8080
```

The local development token is `dev-token`. Production deployments must replace it with a short-lived identity provider or service-to-service token. The bearer token is resolved by the transport and is never accepted from the JSON request body.

## HTTP contract

- `POST /v1/knowledge/search`
- `GET /v1/knowledge/documents/{document_id}`
- `GET /v1/knowledge/health`

The service exposes no rebuild, publish, rollback, or source-sync endpoint. Those operations belong to a separately authorized control plane.

Every successful result contains `document_id`, `chunk_id`, `source_revision`, `source_units`, `citation`, and `provenance`. A result that cannot be traced to `sources/evidence/` is rejected with `PROVENANCE_INCOMPLETE`.

The current adapter is a deterministic lexical baseline. Dense/Hybrid implementations may be added behind `KnowledgeIndexAdapter`; Qdrant payloads and embedding dimensions are not part of the API.

## MCP adapter

`POST /mcp` provides read-only JSON-RPC tools backed by the same application service:

- `knowledge_search`
- `knowledge_get_document`
- `knowledge_index_status`

No management tool is registered. HTTP and MCP therefore share status, error, citation, and `index_revision` semantics.

## Validation and evaluation

```bash
python tools/test_knowledge_service.py
python tools/test_knowledge_retrieval.py
python tools/evaluate_knowledge_retrieval.py
```

`catalog/knowledge-access.json` is the server-owned default access policy. Document visibility and allowed scopes are not taken from request filters or body fields.
