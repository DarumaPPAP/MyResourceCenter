from __future__ import annotations

"""Validate the checked-in, deterministic v1 -> v1.1 catalog boundary.

The repository already contains the migrated v1.1 manifests.  This checker
keeps the migration contract executable without guessing facts that were not
present in the v1 source: identifiers and source fields must be preserved,
legacy status/topic fields must be absent from migrated website rows, and the
explicitly documented state mapping must remain representable.
"""

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
SCHEMA_VERSION = "1.1.0"
REVIEW_STATES = {"Inbox", "Triaged", "Reviewed", "NeedsReview", "Archived"}
USE_STATES = {"Reference", "ToTry", "Experimental", "Adopted", "Rejected", "Historical"}
MIRRORED_FIELDS = (
    "url",
    "canonicalUrl",
    "reviewState",
    "useState",
    "confidence",
    "freshness",
    "registeredAt",
)


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_manifest(name: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = _read(CATALOG / name)
    rows: list[dict[str, Any]] = []
    for shard_name in manifest.get("shards", []):
        shard = _read(CATALOG / str(shard_name))
        if not isinstance(shard, list):
            raise ValueError(f"{name}: shard is not an array: {shard_name}")
        rows.extend(item for item in shard if isinstance(item, dict))
    return manifest, rows


def validate() -> list[str]:
    errors: list[str] = []
    schema = _read(CATALOG / "schema-v1.1.json")
    if schema.get("schemaVersion") != SCHEMA_VERSION:
        errors.append("schema-v1.1.json is not schema version 1.1.0")

    website_manifest, websites = _load_manifest("websites.json")
    resource_manifest, resources = _load_manifest("resources.json")
    for name, manifest, rows in (
        ("websites.json", website_manifest, websites),
        ("resources.json", resource_manifest, resources),
    ):
        if manifest.get("schemaVersion") != SCHEMA_VERSION:
            errors.append(f"{name}: schemaVersion must be {SCHEMA_VERSION}")
        if manifest.get("count") != len(rows):
            errors.append(f"{name}: count does not match shard rows")

    resource_by_id: dict[str, dict[str, Any]] = {}
    for row in resources:
        source_id = str(row.get("id") or "<unknown>")
        if source_id in resource_by_id:
            errors.append(f"duplicate resource id: {source_id}")
        resource_by_id[source_id] = row
        if row.get("reviewState") not in REVIEW_STATES:
            errors.append(f"{source_id}: invalid reviewState")
        if row.get("useState") not in USE_STATES:
            errors.append(f"{source_id}: invalid useState")

    website_ids: set[str] = set()
    for row in websites:
        source_id = str(row.get("id") or "<unknown>")
        if source_id in website_ids:
            errors.append(f"duplicate website id: {source_id}")
        website_ids.add(source_id)
        if row.get("kind") != "website":
            errors.append(f"{source_id}: website kind must be website")
        if "status" in row or "topic" in row:
            errors.append(f"{source_id}: legacy status/topic field remains")
        if row.get("reviewState") not in REVIEW_STATES:
            errors.append(f"{source_id}: invalid reviewState")
        if row.get("useState") not in USE_STATES:
            errors.append(f"{source_id}: invalid useState")
        resource = resource_by_id.get(source_id)
        if resource is None:
            errors.append(f"{source_id}: missing from resources catalog")
            continue
        for field in MIRRORED_FIELDS:
            if resource.get(field) != row.get(field):
                errors.append(f"{source_id}: website/resources mismatch for {field}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check deterministic catalog v1.1 migration invariants")
    parser.add_argument("--check", action="store_true", help="validate the checked-in migrated catalog")
    args = parser.parse_args()
    del args
    try:
        errors = validate()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"FAILED: deterministic catalog migration ({error})")
        return 1
    if errors:
        print("FAILED: deterministic catalog migration")
        for error in errors:
            print(f"- {error}")
        return 1
    print("OK: deterministic catalog migration (v1.1 checked-in state)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
