from __future__ import annotations

"""Static validation for the Knowledge service deployment shape."""

from pathlib import Path

try:
    import yaml
except ImportError as error:  # pragma: no cover - dependency is installed by CI
    raise SystemExit("PyYAML is required for deployment validation") from error


ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy" / "knowledge-service"


def load_yaml(path: Path) -> dict:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"{path.name} must contain a YAML object")
    return value


def main() -> int:
    base = load_yaml(DEPLOY / "docker-compose.yml")
    service_account = load_yaml(DEPLOY / "docker-compose.service-account.yml")
    identity_map = load_yaml(DEPLOY / "docker-compose.identity-map.yml")
    services = base.get("services")
    if not isinstance(services, dict) or set(services) != {"knowledge-service", "knowledge-sync"}:
        raise AssertionError("base compose must define exactly knowledge-service and knowledge-sync")

    service = services["knowledge-service"]
    sync = services["knowledge-sync"]
    if service.get("environment", {}).get("KNOWLEDGE_DENSE_READ_ONLY") != "true":
        raise AssertionError("retrieval service must be dense read-only")
    if sync.get("environment", {}).get("KNOWLEDGE_DENSE_READ_ONLY") != "false":
        raise AssertionError("sync worker must be allowed to build dense indexes")
    if service.get("environment", {}).get("KNOWLEDGE_RUNTIME_DIR") != "/var/lib/knowledge":
        raise AssertionError("retrieval service runtime directory is not canonical")
    if sync.get("environment", {}).get("KNOWLEDGE_RUNTIME_DIR") != "/var/lib/knowledge":
        raise AssertionError("sync worker runtime directory is not canonical")
    if "knowledge-runtime:/var/lib/knowledge" not in service.get("volumes", []):
        raise AssertionError("retrieval service must use the shared runtime volume")
    if "knowledge-runtime:/var/lib/knowledge" not in sync.get("volumes", []):
        raise AssertionError("sync worker must use the shared runtime volume")
    gold_mount = "catalog/knowledge-evaluation.json:/var/lib/knowledge/gold/knowledge-evaluation.json:ro"
    if not any(str(value).endswith(gold_mount) for value in sync.get("volumes", [])):
        raise AssertionError("gold evaluation set must be mounted only into the sync worker")
    if any(gold_mount in str(value) for value in service.get("volumes", [])):
        raise AssertionError("gold evaluation set must not be mounted into the retrieval service")
    entrypoint = " ".join(str(value) for value in sync.get("entrypoint", []))
    if "run_knowledge_pipeline.py" not in entrypoint or "--profile hybrid_v1" not in entrypoint:
        raise AssertionError("sync worker must run the gated hybrid pipeline")

    if service.get("env_file") != [".env.service"]:
        raise AssertionError("retrieval service must load only .env.service")
    if sync.get("env_file") != [".env.sync"]:
        raise AssertionError("sync worker must load only .env.sync")

    service_account_services = service_account.get("services")
    if not isinstance(service_account_services, dict) or set(service_account_services) != {"knowledge-sync"}:
        raise AssertionError("service-account overlay must configure only the sync worker")
    identity_map_services = identity_map.get("services")
    if not isinstance(identity_map_services, dict) or set(identity_map_services) != {"knowledge-service"}:
        raise AssertionError("identity-map overlay must configure only the retrieval service")

    for overlay, name in ((service_account, "service-account"), (identity_map, "identity-map")):
        overlay_services = overlay.get("services")
        if not isinstance(overlay_services, dict):
            raise AssertionError(f"{name} overlay must define services")
        secrets = overlay.get("secrets")
        if not isinstance(secrets, dict) or len(secrets) != 1:
            raise AssertionError(f"{name} overlay must define exactly one host secret")
        for definition in secrets.values():
            if not isinstance(definition, dict) or "file" not in definition or ":?set " not in str(definition["file"]):
                raise AssertionError(f"{name} overlay secret must require an external host file")

    dockerfile = (DEPLOY / "Dockerfile").read_text(encoding="utf-8")
    if "/readyz" not in dockerfile:
        raise AssertionError("Dockerfile healthcheck must use /readyz")
    env_example = (DEPLOY / ".env.example").read_text(encoding="utf-8")
    service_env = (DEPLOY / ".env.service.example").read_text(encoding="utf-8")
    sync_env = (DEPLOY / ".env.sync.example").read_text(encoding="utf-8")
    if "GOOGLE_DRIVE_ACCESS_TOKEN" in env_example or "KNOWLEDGE_EMBEDDING" in env_example:
        raise AssertionError(".env.example must not contain runtime credentials")
    for required in ("KNOWLEDGE_SERVICE_TOKEN", "KNOWLEDGE_DENSE_READ_ONLY", "KNOWLEDGE_EMBEDDING_QUERY_API_KEY"):
        if required not in service_env:
            raise AssertionError(f".env.service.example is missing {required}")
    for required in ("GOOGLE_DRIVE_ACCESS_TOKEN", "GOOGLE_DRIVE_SOURCE_FOLDER_ID", "KNOWLEDGE_EVALUATION_CASES", "KNOWLEDGE_DENSE_READ_ONLY", "KNOWLEDGE_EMBEDDING_INDEX_API_KEY"):
        if required not in sync_env:
            raise AssertionError(f".env.sync.example is missing {required}")
    if "GOOGLE_DRIVE" in service_env or "GOOGLE_APPLICATION_CREDENTIALS" in service_env:
        raise AssertionError("retrieval service env must not contain Drive credentials")
    if "KNOWLEDGE_EMBEDDING_INDEX_API_KEY" in service_env or "KNOWLEDGE_EMBEDDING_API_KEY" in service_env:
        raise AssertionError("retrieval service env must not contain index or legacy embedding credentials")
    if "KNOWLEDGE_EMBEDDING_QUERY_API_KEY" in sync_env:
        raise AssertionError("sync worker env must not contain query embedding credentials")
    if "KNOWLEDGE_EMBEDDING_API_KEY" in sync_env:
        raise AssertionError("sync worker env must not contain legacy embedding credentials")

    print("Knowledge deployment static validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
