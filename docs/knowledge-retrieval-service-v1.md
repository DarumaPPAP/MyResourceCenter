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
- `GET /livez`（プロセス生存確認、認証不要）
- `GET /readyz`（promoted index / dense backendのreadiness、認証不要）

The service exposes no rebuild, publish, rollback, or source-sync endpoint. Those operations belong to a separately authorized control plane.

Health includes the promoted revision plus safe operational fields such as `last_successful_sync_at`, `last_sync_duration_ms`, sync counts, and `last_evaluation_at` when the control plane has recorded them. It never includes source text, tokens, API keys, or backend connection strings.

Every successful result contains `document_id`, `chunk_id`, `source_revision`, `source_units`, `citation`, and `provenance`. A result that cannot be traced to the logical `sources/evidence/` or `runtime/knowledge/` workspace is rejected with `PROVENANCE_INCOMPLETE`.

The service resolves identity only at the authenticated transport boundary. For local operation, `KNOWLEDGE_SERVICE_TOKEN` maps to `--subject`; for per-user ACLs, production injects `KNOWLEDGE_IDENTITY_MAP_FILE` or `KNOWLEDGE_TOKEN_IDENTITIES`, whose entries map bearer tokens to server-side `subject`, `scopes`, and optional `client_id`. Request-body identity fields are rejected and never override this map. `X-Correlation-ID` or `X-Trace-ID` is preferred over a body correlation value and is propagated to diagnostics and safe audit records. With Compose, `docker-compose.identity-map.yml` mounts the map as a Docker Secret; combine it with the service-account overlay when both are required.

The service supports the deterministic lexical_baseline_v1 profile and a provider-backed hybrid_v1 profile. The default local provider is a reproducible hash embedding for tests; production deployments configure an OpenAI-compatible embedding endpoint through secrets. Dense payloads and embedding dimensions remain behind KnowledgeIndexAdapter and are not part of the client contract. `KNOWLEDGE_HYBRID_DENSE_MIN_SCORE` is recorded in the hybrid revision and prevents dense-only negative queries from becoming false positives. For larger deployments, set `KNOWLEDGE_DENSE_BACKEND=qdrant` and provide the internal `KNOWLEDGE_QDRANT_URL`/API key; the adapter creates revision-scoped collections so validated revisions remain rollbackable without exposing Qdrant details to UnityAgent. The retrieval container uses `KNOWLEDGE_DENSE_READ_ONLY=true` and consumes only `KNOWLEDGE_EMBEDDING_QUERY_API_KEY`; the scheduled sync worker sets it to `false` while building a candidate and consumes only `KNOWLEDGE_EMBEDDING_INDEX_API_KEY`. A query process never falls back to the index or legacy key, and an index process never falls back to the query or legacy key.

Document embeddings are cached by provider model and SHA-256 input hash under the runtime volume during candidate builds. The cache contains vectors and opaque hashes only; source text and query text are not persisted. Query vectors are process-local.

Embedding provider calls use bounded retry plus a circuit breaker (`KNOWLEDGE_EMBEDDING_CIRCUIT_FAILURE_THRESHOLD` / `KNOWLEDGE_EMBEDDING_CIRCUIT_COOLDOWN_SECONDS`). An open circuit makes hybrid candidate builds fail closed; it never promotes a partial dense index.

## Operational source sync and index promotion

The source worker keeps only derived normalized records in the runtime directory. Google Drive Original files are fetched in memory and remain the Source of Truth.

The registered `/Sources` folder and its recursively discovered child folders are the ingestion boundary. A full listing traverses that folder closure, records the folder IDs and parent relationships in runtime state, and removes records that are no longer present. The incremental Drive changes feed is broader than one folder, so every changed file is checked against its returned `parents` before download; known out-of-scope files are ignored, and a non-deleted change without parent metadata is blocked fail-closed. A moved or removed child folder removes its stored descendants from the next candidate. No unregistered file is silently added to the index.

~~~bash
python tools/run_knowledge_sync.py --environment staging --mode full
python tools/run_knowledge_sync.py --environment staging --mode incremental
python tools/run_knowledge_pipeline.py --environment staging --mode incremental --profile hybrid_v1 --cases /secure/gold/knowledge-evaluation.json
# 手動実行する場合も、validate → evaluate → promote の順序を守る
python tools/build_knowledge_index.py --environment staging --profile hybrid_v1
python tools/validate_knowledge_revision.py --environment staging --revision <revision>
python tools/evaluate_knowledge_revision.py --environment staging --revision <revision> --cases /secure/gold/knowledge-evaluation.json
python tools/promote_knowledge_revision.py --environment staging --revision <revision>
python tools/rollback_knowledge_revision.py --environment staging --to <known-good-revision> --reason <incident-id>
~~~

The control-plane commands write to KNOWLEDGE_RUNTIME_DIR or the --runtime-dir argument. They are not exposed through HTTP or MCP.

Sync/build/validate/evaluate/promote/rollback CLIはruntime directoryのプロセスleaseを共有し、同一runtimeへの並行更新を拒否します。pipeline実行時はsyncからpromotionまで同じleaseを保持します。OSがプロセス終了時にleaseを解放するため、異常終了後も手動でlock fileを削除する必要はありません。promotionとrollbackは本文・credentialを含まない`operation-audit.jsonl`へrevision、前revision、reasonを追記します。

## Local container

deploy/knowledge-service/docker-compose.yml provides a local/staging shape with a read-only service and a scheduled sync worker. Production must replace the example env files with managed secrets. The retrieval service receives no Google Drive credential. Drive access belongs only to the sync worker, either as a short-lived `GOOGLE_DRIVE_ACCESS_TOKEN` or a service-account JSON supplied through `docker-compose.service-account.yml`; the host-side `GOOGLE_SERVICE_ACCOUNT_FILE` is used only to create the Docker Secret, while the worker reads `/run/secrets/google-service-account.json`. The credential is refreshed in memory through `google-auth` and is never written to runtime state. Query embedding uses a role-separated least-privilege key when hybrid search is enabled; the indexing key remains sync-worker-only.

For the compose deployment, copy `.env.example` to `.env` for host-path interpolation, `.env.service.example` to `.env.service`, and `.env.sync.example` to `.env.sync`. Set the sync-only Drive values and the service-only query embedding values in their respective files, then start token mode with `docker compose up --build`. The base file mounts the checked-in evaluation set into the sync worker; production should replace that mount with an approved, versioned gold set. For service-account mode, leave the sync access token empty, set `GOOGLE_SERVICE_ACCOUNT_FILE` in `.env` to an absolute path outside the repository, and start with `docker compose -f docker-compose.yml -f docker-compose.service-account.yml up --build`. For server-side per-user ACL identity mapping, set `KNOWLEDGE_IDENTITY_MAP_HOST_FILE` in `.env` and add `-f docker-compose.identity-map.yml`; combine both overlays if needed. The sync worker runs the fail-closed pipeline every 15 minutes: Drive sync → derived hybrid index build → provenance/ACL validation → evaluation gate → promotion. A failed, partial, or blocked run leaves the previous promoted revision active. The service reads the promoted `index-state.json` and its revision snapshot, refreshes after atomic promotion without restarting, and writes content-free audit events under `/var/lib/knowledge`; the image health check reports readiness from the same state.

Before starting staging or production, run `python tools/check_knowledge_deployment_preflight.py --environment staging --service-env .env.service --sync-env .env.sync --compose-env .env`. The preflight checks required Drive, identity, Embedding, Qdrant, evaluation, and read-only settings, verifies that host secret files exist outside the repository, requires the service `KNOWLEDGE_ENVIRONMENT` to match the target, and rejects cross-role or legacy embedding keys. The service rejects the local `dev-token` fallback outside `dev`. It never prints secret values and never contacts an external provider.

## Release gate and gradual rollout

The deployment preflight validates configuration shape; the release gate validates the runtime artifact that is about to be exposed. It is intentionally provider-neutral: it does not start Docker, call a cloud API, or change traffic. An external deployment system must treat a non-zero result as a hard stop.

Run the gate against the target environment after the candidate has completed `validate → evaluate` and before changing the service image or traffic:

```bash
python tools/check_knowledge_release.py \
  --environment staging \
  --runtime-dir /var/lib/knowledge \
  --revision <candidate-revision> \
  --rollback-revision <known-good-revision> \
  --output /secure/reports/knowledge-release-gate.json
```

Production requires an explicit, separately named known-good rollback revision. The candidate and rollback records must both have passed provenance, ACL, hybrid-readiness, evaluation, and source-sync checks; the gate also rejects a revision path that is not a single safe identifier. The JSON report contains only revision IDs, statuses, counts, numeric evaluation metrics, and error codes. It contains no source text, query text, credentials, or provider payloads. The gate takes the same runtime lease as sync and promotion, so it fails closed when another operation is mutating the runtime.

The rollout operator should use the following sequence and retain each report with the immutable application image digest:

1. Run the deployment preflight and release gate in staging.
2. Roll out one staging service instance, wait for `/readyz`, then run retrieval smoke, ACL smoke, load, and the required soak window. UnityAgent must also pass its grounded-answer smoke/load/soak acceptance with the real AnswerModel provider.
3. Obtain the change approval, run the production deployment preflight and release gate, and deploy the immutable image to one canary instance. Increase traffic only after readiness and acceptance remain green; stop the rollout on any readiness, error-rate, latency, ACL, provenance, or grounding failure.
4. Complete the rollout and keep the previous image digest and rollback revision available for the defined retention period.

If a release or index must be reverted, stop further traffic increase, restore the prior application image through the deployment system if the code changed, and restore the known-good index through the control-plane command. The service reloads the atomically written promoted state without requiring a process restart:

```bash
python tools/rollback_knowledge_revision.py \
  --environment production \
  --runtime-dir /var/lib/knowledge \
  --to <known-good-revision> \
  --reason <incident-id>
```

After rollback, verify `/readyz`, `/v1/knowledge/health`, retrieval/ACL smoke, and UnityAgent answer acceptance before reopening traffic. A failed sync, build, validation, evaluation, release gate, or rollout leaves the last promoted revision active; none of those management actions is exposed through HTTP or MCP.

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

The evaluation command runs the same gold set against `lexical_baseline_v1` and `hybrid_v1`, returning both profiles plus a numeric comparison. It records Recall@k, MRR, Precision@k, nDCG@k, source-unit recall, no-answer false positives, provenance completeness, ACL leakage, expected-status accuracy, and latency P50/P95/P99.

The checked-in gold set contains the seven required evaluation groups: `exact_term`, `semantic`, `cross_document`, `negative`, `ambiguous`, `permission`, and `freshness`. Cross-document and ambiguous cases use `expectedDocumentsMode: all`, so every expected source document must appear within top-k. Permission cases specify an expected `blocked` status and a low-privilege scope; they are excluded from the normal privileged staging workload and can be run with the separate restricted-token option below. Freshness cases pin the expected Source Revision and fail when a source update is not reflected.

```bash
python tools/validate_knowledge_evaluation.py
```

`catalog/knowledge-access.json` is the server-owned default access policy. Document visibility and allowed scopes are not taken from request filters or body fields.

## Staging acceptance runner

After the real staging service is connected, run the read-boundary acceptance runner. The bearer token is read only from `KNOWLEDGE_SMOKE_TOKEN`; it is never accepted as a command-line argument and is not written to the report. Reports contain health, status, document IDs, revision IDs, safe provenance flags, security check results, and latency summaries, but no query text, retrieved content, or response body.

```bash
export KNOWLEDGE_SMOKE_TOKEN="<injected-by-secret-manager>"
python tools/run_knowledge_staging_acceptance.py \
  --base-url https://knowledge-staging.example.internal \
  --mode smoke \
  --output reports/knowledge-staging-smoke.json

export KNOWLEDGE_LIMITED_TOKEN="<injected-low-privilege-token>"
python tools/run_knowledge_staging_acceptance.py \
  --base-url https://knowledge-staging.example.internal \
  --permission-token-env KNOWLEDGE_LIMITED_TOKEN \
  --mode smoke --output reports/knowledge-staging-acl-smoke.json

python tools/run_knowledge_staging_acceptance.py \
  --base-url https://knowledge-staging.example.internal \
  --mode load --requests 1000 --concurrency 20 --p95-slo-ms 500 \
  --output reports/knowledge-staging-load.json

python tools/run_knowledge_staging_acceptance.py \
  --base-url https://knowledge-staging.example.internal \
  --mode soak --duration-seconds 86400 --interval-seconds 60 \
  --output reports/knowledge-staging-soak.json
```

The smoke pass checks `/livez`, `/readyz`, `/v1/knowledge/health`, the gold retrieval cases, HTTP authentication, request-body identity rejection, management-route absence, the read-only MCP tool list, and an authenticated MCP search. When `--permission-token-env` is supplied, the permission cases are replayed with that low-privilege token and must return the declared `blocked` status without results or metadata. Load and soak modes repeat the gold retrieval cases and latency checks; every run still performs the initial health and security boundary checks, and fails when the optional P95 threshold or any contract/security check fails.
