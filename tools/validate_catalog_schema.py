from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
SCHEMA_PATH = CATALOG / "schema-v1.1.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest(name: str) -> tuple[dict, list[dict]]:
    manifest = load_json(CATALOG / name)
    rows: list[dict] = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(CATALOG / shard))
    return manifest, rows


def validate_source_note(row: dict, errors: list[str]) -> None:
    source_note = row.get("sourceNote")
    if not source_note:
        return

    source_id = row.get("id", "<unknown>")
    path = ROOT / source_note
    try:
        path.resolve().relative_to((ROOT / "sources" / "websites" / "notes").resolve())
    except ValueError:
        errors.append(f"{source_id}: sourceNote must live under sources/websites/notes: {source_note}")
        return

    if not path.exists():
        errors.append(f"{source_id}: sourceNote path does not exist: {source_note}")
        return

    text = path.read_text(encoding="utf-8")
    required = (
        "<!-- WEBSITE_SOURCE_NOTE_V1 -->",
        "## Source",
        "## 情報境界",
        "## Source FactとInference",
    )
    for marker in required:
        if marker not in text:
            errors.append(f"{source_id}: sourceNote missing required marker/section: {marker}")


def validate() -> list[str]:
    schema = load_json(SCHEMA_PATH)
    website_manifest, websites = load_manifest("websites.json")
    resource_manifest, resources = load_manifest("resources.json")
    errors: list[str] = []

    target = schema["schemaVersion"]
    if website_manifest.get("schemaVersion") != target:
        errors.append(
            f"websites manifest schemaVersion must be {target}: {website_manifest.get('schemaVersion')}"
        )
    if resource_manifest.get("schemaVersion") != target:
        errors.append(
            f"resources manifest schemaVersion must be {target}: {resource_manifest.get('schemaVersion')}"
        )

    ids = [row.get("id") for row in resources]
    if len(ids) != len(set(ids)):
        errors.append("resource IDs must be unique")

    website_ids = [row.get("id") for row in websites]
    if len(website_ids) != len(set(website_ids)):
        errors.append("website IDs must be unique")

    enum_rules = schema["enums"]
    required = schema["website"]["required"]
    canonical_urls: dict[str, str] = {}
    resources_by_id = {row.get("id"): row for row in resources}

    for row in websites:
        source_id = row.get("id", "<unknown>")
        if "status" in row or "topic" in row:
            errors.append(f"{source_id}: legacy status/topic field remains after v1.1 migration")

        for field in required:
            if field not in row:
                errors.append(f"{source_id}: missing required website field: {field}")

        if row.get("kind") != "website":
            errors.append(f"{source_id}: website kind must be 'website'")

        for field in ("reviewState", "useState", "confidence", "freshness"):
            value = row.get(field)
            if value not in enum_rules[field]:
                errors.append(f"{source_id}: invalid {field}: {value!r}")

        canonical = row.get("canonicalUrl")
        if canonical:
            previous = canonical_urls.get(canonical)
            if previous and previous != source_id:
                errors.append(f"canonical URL duplicate: {previous}, {source_id}: {canonical}")
            canonical_urls[canonical] = source_id

        validate_source_note(row, errors)

        resource = resources_by_id.get(source_id)
        if resource is None:
            errors.append(f"{source_id}: website missing from resources catalog")
        elif resource.get("kind") != "website":
            errors.append(f"{source_id}: resources catalog kind mismatch")
        else:
            for field in ("url", "canonicalUrl", "reviewState", "useState", "confidence", "freshness"):
                if resource.get(field) != row.get(field):
                    errors.append(f"{source_id}: website/resources field mismatch: {field}")

    return errors


def main() -> None:
    errors = validate()
    if errors:
        print("FAILED: Catalog Schema v1.1")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print("OK: Catalog Schema v1.1")


if __name__ == "__main__":
    main()
