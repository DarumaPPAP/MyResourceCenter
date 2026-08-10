from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
TARGET_SCHEMA = "1.1.0"

STATUS_MAP = {
    "Inbox": ("Inbox", "Reference"),
    "Reviewed": ("Reviewed", "Reference"),
    "ToTry": ("Triaged", "ToTry"),
    "Experimental": ("Reviewed", "Experimental"),
    "Adopted": ("Reviewed", "Adopted"),
    "Rejected": ("Reviewed", "Rejected"),
    "Historical": ("Archived", "Historical"),
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def migrate_status(row: dict) -> None:
    if "reviewState" in row and "useState" in row:
        row.pop("status", None)
        return

    legacy = row.pop("status", None)
    if legacy is None:
        return
    if legacy not in STATUS_MAP:
        raise ValueError(f"unknown legacy status {legacy!r} on {row.get('id', '<unknown>')}")
    row["reviewState"], row["useState"] = STATUS_MAP[legacy]


def migrate_website(row: dict) -> dict:
    migrated = deepcopy(row)
    migrate_status(migrated)

    url = migrated.get("url")
    if url and "canonicalUrl" not in migrated:
        # The registered URL is retained as the initial canonical candidate.
        # No redirect, author, date, language, engine, or content facts are inferred.
        migrated["canonicalUrl"] = url

    legacy_topic = migrated.pop("topic", None)
    if "topics" not in migrated and legacy_topic:
        migrated["topics"] = [legacy_topic]

    migrated["kind"] = "website"
    migrated.setdefault("confidence", "Unverified")
    migrated.setdefault("freshness", "Unknown")
    migrated.setdefault("sourceNote", None)
    migrated.setdefault("tags", [])
    return migrated


def migrate_resource(row: dict, websites_by_id: dict[str, dict]) -> dict:
    if row.get("kind") == "website" and row.get("id") in websites_by_id:
        return deepcopy(websites_by_id[row["id"]])

    migrated = deepcopy(row)
    migrate_status(migrated)
    return migrated


def migrate_manifest(name: str, row_migrator) -> tuple[dict, dict[str, list[dict]]]:
    manifest = load_json(CATALOG / name)
    shard_values: dict[str, list[dict]] = {}
    for shard in manifest.get("shards", []):
        rows = load_json(CATALOG / shard)
        shard_values[shard] = [row_migrator(row) for row in rows]
    manifest["schemaVersion"] = TARGET_SCHEMA
    return manifest, shard_values


def build_migration() -> dict[Path, object]:
    website_manifest, website_shards = migrate_manifest("websites.json", migrate_website)
    websites_by_id = {
        row["id"]: row
        for rows in website_shards.values()
        for row in rows
    }

    resource_manifest, resource_shards = migrate_manifest(
        "resources.json",
        lambda row: migrate_resource(row, websites_by_id),
    )

    before_resource_ids = {
        row["id"]
        for shard in load_json(CATALOG / "resources.json").get("shards", [])
        for row in load_json(CATALOG / shard)
    }
    after_resource_ids = {
        row["id"]
        for rows in resource_shards.values()
        for row in rows
    }
    if before_resource_ids != after_resource_ids:
        raise RuntimeError("migration must not add/remove/change existing Resource IDs")

    meta = load_json(CATALOG / "meta.json")
    meta["schemaVersion"] = TARGET_SCHEMA

    outputs: dict[Path, object] = {
        CATALOG / "websites.json": website_manifest,
        CATALOG / "resources.json": resource_manifest,
        CATALOG / "meta.json": meta,
    }
    outputs.update({CATALOG / name: value for name, value in website_shards.items()})
    outputs.update({CATALOG / name: value for name, value in resource_shards.items()})
    return outputs


def changed_outputs(outputs: dict[Path, object]) -> list[Path]:
    return [path for path, value in outputs.items() if load_json(path) != value]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write the deterministic migration")
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero when the checked-in catalog still needs migration",
    )
    args = parser.parse_args()

    outputs = build_migration()
    changed = changed_outputs(outputs)

    if args.apply:
        for path, value in outputs.items():
            write_json(path, value)
        print(f"Migrated {len(changed)} catalog files to schema {TARGET_SCHEMA}")
        return

    if changed:
        print("Catalog migration required:")
        for path in changed:
            print("-", path.relative_to(ROOT))
        if args.check:
            raise SystemExit(1)
        print("Run with --apply to materialize the migration.")
        return

    print(f"OK: catalog already uses schema {TARGET_SCHEMA}")


if __name__ == "__main__":
    main()
