from __future__ import annotations

"""Fail-safe preflight for staging/production Knowledge deployments.

The checker validates configuration shape and host-secret paths without printing
environment values. It does not contact Google Drive, an embedding provider,
Qdrant, or the retrieval service.
"""

import argparse
import os
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy" / "knowledge-service"
PLACEHOLDERS = {
    "",
    "replace-with-short-lived-service-token",
    "replace-with-canonical-sources-folder-id",
    "inject-from-secret-manager",
    "replace-me",
}
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def configured(value: str | None) -> bool:
    normalized = str(value or "").strip()
    return bool(normalized) and normalized.casefold() not in PLACEHOLDERS


def parse_env(path: Path) -> tuple[dict[str, str], list[str]]:
    values: dict[str, str] = {}
    errors: list[str] = []
    if not path.is_file():
        return {}, [f"missing env file: {path.name}"]
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            errors.append(f"{path.name}:{line_number}: expected KEY=VALUE")
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if not ENV_NAME.fullmatch(name):
            errors.append(f"{path.name}:{line_number}: invalid variable name")
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if name in values:
            errors.append(f"{path.name}:{line_number}: duplicate variable {name}")
            continue
        values[name] = value
    return values, errors


def validate_host_secret_path(raw_value: str | None, *, label: str, root: Path) -> list[str]:
    if not configured(raw_value):
        return []
    candidate = Path(str(raw_value).strip()).expanduser()
    try:
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(root.resolve())
    except ValueError:
        resolved = None
    if resolved is not None:
        return [f"{label} must point outside the repository"]
    if not candidate.is_file():
        return [f"{label} must point to an existing file"]
    return []


def validate(
    *,
    service_env_path: Path,
    sync_env_path: Path,
    compose_env_path: Path,
    environment: str,
    root: Path = ROOT,
) -> list[str]:
    service, errors = parse_env(service_env_path)
    sync, sync_errors = parse_env(sync_env_path)
    compose, compose_errors = parse_env(compose_env_path)
    errors.extend(sync_errors)
    errors.extend(compose_errors)

    service_read_only = service.get("KNOWLEDGE_DENSE_READ_ONLY", "").strip().casefold()
    sync_read_only = sync.get("KNOWLEDGE_DENSE_READ_ONLY", "").strip().casefold()
    if service_read_only != "true":
        errors.append("retrieval service must set KNOWLEDGE_DENSE_READ_ONLY=true")
    if sync_read_only != "false":
        errors.append("sync worker must set KNOWLEDGE_DENSE_READ_ONLY=false")

    declared_environment = service.get("KNOWLEDGE_ENVIRONMENT", "").strip().casefold()
    if environment in {"staging", "production"} and declared_environment != environment:
        errors.append("retrieval service must declare the target KNOWLEDGE_ENVIRONMENT")
    if declared_environment and declared_environment not in {"dev", "staging", "production"}:
        errors.append("retrieval service KNOWLEDGE_ENVIRONMENT is invalid")
    if environment in {"staging", "production"} and service.get("KNOWLEDGE_SERVICE_TOKEN", "").strip() == "dev-token":
        errors.append("dev-token is not permitted outside the dev environment")

    if any(name in service for name in ("GOOGLE_DRIVE_ACCESS_TOKEN", "GOOGLE_APPLICATION_CREDENTIALS")):
        errors.append("retrieval service env must not declare Drive credentials")
    if any(name in service for name in ("KNOWLEDGE_EMBEDDING_INDEX_API_KEY", "KNOWLEDGE_EMBEDDING_API_KEY")):
        errors.append("retrieval service env must not declare index or legacy embedding credentials")
    if any(name in sync for name in ("KNOWLEDGE_EMBEDDING_QUERY_API_KEY", "KNOWLEDGE_EMBEDDING_API_KEY")):
        errors.append("sync worker env must not declare query or legacy embedding credentials")

    if environment in {"staging", "production"}:
        service_auth = any(
            configured(service.get(name))
            for name in ("KNOWLEDGE_SERVICE_TOKEN", "KNOWLEDGE_IDENTITY_MAP_FILE", "KNOWLEDGE_TOKEN_IDENTITIES")
        ) or configured(compose.get("KNOWLEDGE_IDENTITY_MAP_HOST_FILE"))
        if not service_auth:
            errors.append("staging/production requires a service token or identity map")
        if not configured(sync.get("GOOGLE_DRIVE_SOURCE_FOLDER_ID")):
            errors.append("staging/production requires GOOGLE_DRIVE_SOURCE_FOLDER_ID")
        if not configured(sync.get("KNOWLEDGE_EVALUATION_CASES")):
            errors.append("staging/production requires KNOWLEDGE_EVALUATION_CASES")

        drive_auth = configured(sync.get("GOOGLE_DRIVE_ACCESS_TOKEN")) or configured(
            compose.get("GOOGLE_SERVICE_ACCOUNT_FILE")
        )
        if not drive_auth:
            errors.append("staging/production requires Drive access token or service-account host path")

        for name, source in (
            ("KNOWLEDGE_EMBEDDING_ENDPOINT", service),
            ("KNOWLEDGE_EMBEDDING_MODEL", service),
            ("KNOWLEDGE_EMBEDDING_DIMENSIONS", service),
            ("KNOWLEDGE_EMBEDDING_QUERY_API_KEY", service),
            ("KNOWLEDGE_EMBEDDING_INDEX_API_KEY", sync),
        ):
            if not configured(source.get(name)):
                errors.append(f"staging/production requires {name} in its owning env")

    service_backend = service.get("KNOWLEDGE_DENSE_BACKEND", "in-memory").strip().casefold()
    sync_backend = sync.get("KNOWLEDGE_DENSE_BACKEND", "in-memory").strip().casefold()
    if service_backend != sync_backend:
        errors.append("service and sync dense backend settings must match")
    if service_backend in {"qdrant", "qdrant-http"}:
        if not configured(service.get("KNOWLEDGE_QDRANT_URL")):
            errors.append("qdrant deployment requires KNOWLEDGE_QDRANT_URL in service env")
        if not configured(sync.get("KNOWLEDGE_QDRANT_URL")):
            errors.append("qdrant deployment requires KNOWLEDGE_QDRANT_URL in sync env")

    service_endpoint = service.get("KNOWLEDGE_EMBEDDING_ENDPOINT", "").strip()
    sync_endpoint = sync.get("KNOWLEDGE_EMBEDDING_ENDPOINT", "").strip()
    if configured(service_endpoint) and configured(sync_endpoint) and service_endpoint != sync_endpoint:
        errors.append("query and index embedding endpoints must match")
    service_model = service.get("KNOWLEDGE_EMBEDDING_MODEL", "").strip()
    sync_model = sync.get("KNOWLEDGE_EMBEDDING_MODEL", "").strip()
    if configured(service_model) and configured(sync_model) and service_model != sync_model:
        errors.append("query and index embedding models must match")

    errors.extend(
        validate_host_secret_path(
            compose.get("GOOGLE_SERVICE_ACCOUNT_FILE"),
            label="GOOGLE_SERVICE_ACCOUNT_FILE",
            root=root,
        )
    )
    errors.extend(
        validate_host_secret_path(
            compose.get("KNOWLEDGE_IDENTITY_MAP_HOST_FILE"),
            label="KNOWLEDGE_IDENTITY_MAP_HOST_FILE",
            root=root,
        )
    )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Knowledge deployment env shape without printing secrets")
    parser.add_argument("--environment", choices=("dev", "staging", "production"), default="dev")
    parser.add_argument("--service-env", type=Path, default=DEPLOY / ".env.service")
    parser.add_argument("--sync-env", type=Path, default=DEPLOY / ".env.sync")
    parser.add_argument("--compose-env", type=Path, default=DEPLOY / ".env")
    args = parser.parse_args()
    errors = validate(
        service_env_path=args.service_env,
        sync_env_path=args.sync_env,
        compose_env_path=args.compose_env,
        environment=args.environment,
    )
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Knowledge deployment preflight passed: environment={args.environment}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
