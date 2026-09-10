from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from check_knowledge_deployment_preflight import validate


class KnowledgeDeploymentPreflightTests(unittest.TestCase):
    def write_envs(self, root: Path, *, service: str, sync: str, compose: str) -> tuple[Path, Path, Path]:
        service_path = root / "service.env"
        sync_path = root / "sync.env"
        compose_path = root / "compose.env"
        service_path.write_text(service, encoding="utf-8")
        sync_path.write_text(sync, encoding="utf-8")
        compose_path.write_text(compose, encoding="utf-8")
        return service_path, sync_path, compose_path

    def test_dev_allows_deterministic_local_shape(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            root.mkdir()
            service, sync, compose = self.write_envs(
                root,
                service="KNOWLEDGE_SERVICE_TOKEN=dev-token\nKNOWLEDGE_DENSE_READ_ONLY=true\n",
                sync="KNOWLEDGE_DENSE_READ_ONLY=false\nKNOWLEDGE_DENSE_BACKEND=in-memory\n",
                compose="",
            )
            self.assertEqual(validate(service_env_path=service, sync_env_path=sync, compose_env_path=compose, environment="dev", root=root), [])

    def test_production_requires_provider_and_drive_configuration(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            root.mkdir()
            service, sync, compose = self.write_envs(
                root,
                service="KNOWLEDGE_ENVIRONMENT=production\nKNOWLEDGE_SERVICE_TOKEN=service-token\nKNOWLEDGE_DENSE_READ_ONLY=true\n",
                sync="KNOWLEDGE_DENSE_READ_ONLY=false\n",
                compose="",
            )
            errors = validate(service_env_path=service, sync_env_path=sync, compose_env_path=compose, environment="production", root=root)
            self.assertIn("staging/production requires GOOGLE_DRIVE_SOURCE_FOLDER_ID", errors)
            self.assertIn("staging/production requires KNOWLEDGE_EMBEDDING_QUERY_API_KEY in its owning env", errors)
            self.assertIn("staging/production requires Drive access token or service-account host path", errors)

    def test_other_role_key_and_repository_secret_path_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            root.mkdir()
            secret = root / "identity.json"
            secret.write_text("{}", encoding="utf-8")
            service, sync, compose = self.write_envs(
                root,
                service="KNOWLEDGE_ENVIRONMENT=dev\nKNOWLEDGE_SERVICE_TOKEN=service-token\nKNOWLEDGE_EMBEDDING_INDEX_API_KEY=wrong\nKNOWLEDGE_DENSE_READ_ONLY=true\n",
                sync="KNOWLEDGE_EMBEDDING_QUERY_API_KEY=wrong\nKNOWLEDGE_DENSE_READ_ONLY=false\n",
                compose=f"KNOWLEDGE_IDENTITY_MAP_HOST_FILE={secret}\n",
            )
            errors = validate(service_env_path=service, sync_env_path=sync, compose_env_path=compose, environment="dev", root=root)
            self.assertIn("retrieval service env must not declare index or legacy embedding credentials", errors)
            self.assertIn("sync worker env must not declare query or legacy embedding credentials", errors)
            self.assertIn("KNOWLEDGE_IDENTITY_MAP_HOST_FILE must point outside the repository", errors)

    def test_non_dev_rejects_local_token_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            root.mkdir()
            service, sync, compose = self.write_envs(
                root,
                service="KNOWLEDGE_ENVIRONMENT=production\nKNOWLEDGE_SERVICE_TOKEN=dev-token\nKNOWLEDGE_DENSE_READ_ONLY=true\n",
                sync="KNOWLEDGE_DENSE_READ_ONLY=false\n",
                compose="",
            )
            errors = validate(service_env_path=service, sync_env_path=sync, compose_env_path=compose, environment="production", root=root)
            self.assertIn("dev-token is not permitted outside the dev environment", errors)


if __name__ == "__main__":
    unittest.main()
