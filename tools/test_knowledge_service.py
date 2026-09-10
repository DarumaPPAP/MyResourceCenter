from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generate_evidence_index import build_evidence_index  # noqa: E402
from generate_search_index import build_search_index  # noqa: E402
from knowledge_service.contracts import KnowledgeContractError, KnowledgeIdentity, KnowledgeSearchRequest  # noqa: E402
from knowledge_service.http import KnowledgeAuthenticator, create_server  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from knowledge_service.mcp import KnowledgeMcpAdapter, tool_definitions  # noqa: E402
from knowledge_service.service import KnowledgeService  # noqa: E402
from run_knowledge_service import resolve_index_state_path  # noqa: E402


class KnowledgeServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = build_evidence_index()
        cls.search_index = build_search_index(cls.evidence)

    def make_service(self, **kwargs):
        evidence_index = kwargs.pop("evidence_index", self.evidence)
        search_index = kwargs.pop("search_index", self.search_index)
        adapter = KnowledgeIndexAdapter(ROOT, evidence_index=evidence_index, search_index=search_index, **kwargs)
        return KnowledgeService(adapter), adapter

    def test_runtime_service_uses_promoted_runtime_state(self):
        runtime_dir = ROOT / "var" / "knowledge" / "test-runtime"
        self.assertEqual(
            resolve_index_state_path(runtime_dir, None),
            runtime_dir / "index-state.json",
        )
        explicit = runtime_dir / "custom-state.json"
        self.assertEqual(resolve_index_state_path(runtime_dir, explicit), explicit)

    def test_service_rejects_dev_token_outside_dev_environment(self):
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools" / "run_knowledge_service.py"),
                "--environment",
                "production",
                "--token",
                "dev-token",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("dev-token is only permitted in the dev environment", result.stderr)

    def test_identity_map_resolves_server_side_user_acl(self):
        authenticator = KnowledgeAuthenticator.from_identity_map(
            {
                "tokens": [
                    {
                        "token": "opaque-alice-token",
                        "subject": "alice@example.com",
                        "scopes": ["knowledge:read", "drive:domain:example.com"],
                        "client_id": "unity-agent",
                    }
                ]
            }
        )
        identity = authenticator.resolve({"Authorization": "Bearer opaque-alice-token"})
        self.assertIsNotNone(identity)
        self.assertEqual(identity.subject, "alice@example.com")
        self.assertEqual(identity.client_id, "unity-agent")
        self.assertIn("drive:domain:example.com", identity.scopes)

    def test_success_response_is_provenance_complete_and_revision_aware(self):
        service, adapter = self.make_service()
        response = service.search(
            KnowledgeSearchRequest.from_payload({"query": "precomputed lighting", "top_k": 3, "include_relations": True}),
            KnowledgeIdentity("unity-agent", ("knowledge:read",)),
        )
        self.assertEqual(response.status, "success")
        self.assertEqual(response.index_revision, adapter.index_revision)
        self.assertGreater(len(response.results), 0)
        result = response.results[0].to_dict()
        self.assertTrue(result["source_revision"])
        self.assertTrue(result["citation"]["locator"])
        self.assertTrue(result["provenance"]["workspace_path"].startswith("sources/evidence/"))
        self.assertIn("relation_refs", result)

    def test_json_contract_schema_accepts_request_and_response(self):
        schema = json.loads((ROOT / "contracts/knowledge-retrieval-v1.schema.json").read_text(encoding="utf-8"))
        request = KnowledgeSearchRequest.from_payload({"query": "lighting"})
        validator = Draft202012Validator(schema)
        validator.validate({"request": request.to_dict()})
        service, _ = self.make_service()
        response = service.search(request, KnowledgeIdentity("unity-agent", ("knowledge:read",)))
        validator.validate({"response": response.to_dict()})

        access_schema = json.loads((ROOT / "catalog/knowledge-access.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(access_schema).validate(
            json.loads((ROOT / "catalog/knowledge-access.json").read_text(encoding="utf-8"))
        )

    def test_empty_result_is_not_unavailable(self):
        service, _ = self.make_service()
        response = service.search(
            KnowledgeSearchRequest.from_payload({"query": "term-that-is-not-in-the-corpus", "top_k": 5}),
            KnowledgeIdentity("unity-agent", ("knowledge:read",)),
        )
        self.assertEqual(response.status, "empty")
        self.assertEqual(response.results, ())
        self.assertIsNone(response.error)

    def test_acl_exclusion_is_blocked_without_leaking_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            policy_path = Path(directory) / "knowledge-access.json"
            policy_path.write_text(
                json.dumps(
                    {
                        "default": {"visibility": "private", "allowScopes": ["knowledge:read:private"]},
                        "documents": {},
                    }
                ),
                encoding="utf-8",
            )
            service, _ = self.make_service(access_policy_path=policy_path)
            response = service.search(
                KnowledgeSearchRequest.from_payload({"query": "precomputed lighting"}),
                KnowledgeIdentity("low-privilege", ("knowledge:read",)),
            )
        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.results, ())
        self.assertEqual(response.error["code"], "FORBIDDEN_SCOPE")

    def test_stale_and_unavailable_are_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "state.json"
            state_path.write_text(json.dumps({"status": "STALE", "source_sync_state": "pending"}), encoding="utf-8")
            stale_service, stale_adapter = self.make_service(state_path=state_path)
            stale = stale_service.search(
                KnowledgeSearchRequest.from_payload({"query": "precomputed lighting"}),
                KnowledgeIdentity("unity-agent", ("knowledge:read",)),
            )
            self.assertEqual(stale.status, "stale")
            self.assertEqual(stale.error["code"], "INDEX_STALE")
            self.assertEqual(stale.index_revision, stale_adapter.index_revision)

            state_path.write_text(json.dumps({"status": "UNAVAILABLE"}), encoding="utf-8")
            unavailable_service, _ = self.make_service(state_path=state_path)
            unavailable = unavailable_service.search(
                KnowledgeSearchRequest.from_payload({"query": "precomputed lighting"}),
                KnowledgeIdentity("unity-agent", ("knowledge:read",)),
            )
            self.assertEqual(unavailable.status, "unavailable")
            self.assertEqual(unavailable.error["code"], "INDEX_UNAVAILABLE")

    def test_incomplete_provenance_fails_closed(self):
        malformed = copy.deepcopy(self.search_index)
        malformed["chunks"][0]["evidence"] = []
        service, _ = self.make_service(search_index=malformed)
        response = service.search(
            KnowledgeSearchRequest.from_payload({"query": "precomputed lighting", "top_k": 20}),
            KnowledgeIdentity("unity-agent", ("knowledge:read",)),
        )
        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.error["code"], "PROVENANCE_INCOMPLETE")
        self.assertEqual(response.results, ())

    def test_unknown_provenance_workspace_fails_closed(self):
        malformed = copy.deepcopy(self.evidence)
        malformed["documents"][0]["workspacePath"] = "untrusted/source"
        service, _ = self.make_service(
            evidence_index=malformed,
            search_index=build_search_index(malformed),
        )
        response = service.search(
            KnowledgeSearchRequest.from_payload({"query": "precomputed lighting", "top_k": 20}),
            KnowledgeIdentity("unity-agent", ("knowledge:read",)),
        )
        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.error["code"], "PROVENANCE_INCOMPLETE")

    def test_request_identity_fields_are_rejected(self):
        with self.assertRaises(KnowledgeContractError) as raised:
            KnowledgeSearchRequest.from_payload({"query": "safe", "user_id": "attacker"})
        self.assertEqual(raised.exception.code, "FORBIDDEN_SCOPE")

    def test_mcp_is_read_only_and_uses_same_contract(self):
        service, _ = self.make_service()
        adapter = KnowledgeMcpAdapter(service)
        self.assertEqual({item["name"] for item in tool_definitions()}, {
            "knowledge_search", "knowledge_get_document", "knowledge_index_status"
        })
        result = adapter.handle(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "knowledge_search", "arguments": {"query": "precomputed lighting"}
            }},
            KnowledgeIdentity("unity-agent", ("knowledge:read",)),
        )
        self.assertEqual(result["result"]["structuredContent"]["status"], "success")
        management = adapter.handle(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                "name": "knowledge_rebuild", "arguments": {}
            }},
            KnowledgeIdentity("unity-agent", ("knowledge:read",)),
        )
        self.assertEqual(management["error"]["code"], -32602)

    def test_http_requires_bearer_and_exposes_health_and_search(self):
        service, _ = self.make_service()
        server = create_server(
            service,
            KnowledgeAuthenticator({"test-token": KnowledgeIdentity("unity-agent", ("knowledge:read",))}),
            port=0,
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urlopen(f"{base}/v1/knowledge/health") as response:
                health = json.loads(response.read().decode("utf-8"))
            self.assertTrue(health["ready"])
            with urlopen(f"{base}/livez") as response:
                self.assertEqual(json.loads(response.read().decode("utf-8"))["status"], "alive")
            with urlopen(f"{base}/readyz") as response:
                readiness = json.loads(response.read().decode("utf-8"))
            self.assertEqual(readiness["status"], "ready")
            with self.assertRaises(HTTPError) as raised:
                urlopen(
                    Request(
                        f"{base}/v1/knowledge/search",
                        data=json.dumps({"query": "lighting"}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                )
            self.assertEqual(raised.exception.code, 401)
            request = Request(
                f"{base}/v1/knowledge/search",
                data=json.dumps({"query": "lighting", "top_k": 1}).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer test-token",
                    "X-Correlation-ID": "trace-from-transport",
                },
                method="POST",
            )
            with urlopen(request) as response:
                payload = json.loads(response.read().decode("utf-8"))
            self.assertEqual(payload["status"], "success")
            self.assertEqual(payload["diagnostics"]["trace_id"], "trace-from-transport")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
