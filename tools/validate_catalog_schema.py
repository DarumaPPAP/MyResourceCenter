from __future__ import annotations

from repository_resource import validate_repository, repository_key
from datetime import date
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
SCHEMA_PATH = CATALOG / "schema-v1.2.json"
TAXONOMY_PATH = CATALOG / "taxonomy.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def iso_date(value) -> date | None:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def requires_registration_metadata(source_id: str, registered_date: date | None, registration_cutover: date | None) -> bool:
    # The intake workflow assigns RES-WEB IDs. Treat those as new registrations
    # regardless of a caller-supplied registeredAt date, and also protect any
    # future catalog row entered on or after the frozen cutover.
    return source_id.startswith("RES-WEB-") or bool(
        registration_cutover and registered_date and registered_date >= registration_cutover
    )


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
    if not isinstance(source_note, str):
        errors.append(f"{source_id}: sourceNote must be a repository-relative string or null")
        return

    path = ROOT / source_note
    try:
        path.resolve().relative_to((ROOT / "sources" / "websites" / "notes").resolve())
    except ValueError:
        errors.append(f"{source_id}: sourceNote must live under sources/websites/notes: {source_note}")
        return

    if not path.is_file():
        errors.append(f"{source_id}: sourceNote file does not exist: {source_note}")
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
    taxonomy = load_json(TAXONOMY_PATH)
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

    allowed_resource_kinds = set(schema["resourceKinds"])
    for row in resources:
        source_id = row.get("id", "<unknown>")
        kind = row.get("kind")
        if kind not in allowed_resource_kinds:
            errors.append(f"{source_id}: invalid resource kind: {kind!r}")

    repository_urls = {}
    for row in resources:
        if row.get('kind') == 'repository':
            errors.extend(validate_repository(row, schema, taxonomy))
        try:
            key = repository_key(row.get('canonicalUrl') or row.get('url'))
            if key in repository_urls: errors.append('duplicate canonical repository URL across Resources')
            repository_urls[key] = row.get('id')
        except ValueError: pass

    website_ids = [row.get("id") for row in websites]
    if len(website_ids) != len(set(website_ids)):
        errors.append("website IDs must be unique")

    enum_rules = schema["enums"]
    category_values = set(taxonomy.get("categories", {}))
    if category_values != set(enum_rules.get("category", [])):
        errors.append("schema Category values must match the canonical taxonomy categories")
    required = schema["website"]["required"]
    registration_required = schema["website"].get("registrationRequired", [])
    registration_cutover = iso_date(schema.get("migrationPolicy", {}).get("websiteRegistrationMetadataRequiredFrom"))
    canonical_urls: dict[str, str] = {}
    resources_by_id = {row.get("id"): row for row in resources}
    legacy_cutoff = schema.get("migrationPolicy", {}).get("legacyWebsiteMetadataMaxId")

    for row in websites:
        source_id = row.get("id", "<unknown>")
        if "status" in row or "topic" in row:
            errors.append(f"{source_id}: legacy status/topic field remains after v1.2 migration")

        for field in required:
            if field not in row:
                errors.append(f"{source_id}: missing required website field: {field}")

        if row.get("kind") != "website":
            errors.append(f"{source_id}: website kind must be 'website'")
        if not isinstance(row.get("category"), str) or row.get("category") not in category_values:
            errors.append(f"{source_id}: category must be Tech or Idea")

        for field in ("reviewState", "useState", "confidence", "freshness"):
            value = row.get(field)
            if value not in enum_rules[field]:
                errors.append(f"{source_id}: invalid {field}: {value!r}")

        for field in ("url", "canonicalUrl"):
            value = row.get(field)
            if not isinstance(value, str) or not value.startswith(("http://", "https://")):
                errors.append(f"{source_id}: {field} must be an http(s) URL")

        canonical = row.get("canonicalUrl")
        if isinstance(canonical, str) and canonical:
            previous = canonical_urls.get(canonical)
            if previous and previous != source_id:
                errors.append(f"canonical URL duplicate: {previous}, {source_id}: {canonical}")
            canonical_urls[canonical] = source_id

        # Existing v1.0 rows may not know their original registration date.
        # New rows after the frozen migration boundary must always record it.
        is_legacy = (
            isinstance(source_id, str)
            and isinstance(legacy_cutoff, str)
            and source_id <= legacy_cutoff
        )
        registered_at = row.get("registeredAt")
        registered_date = iso_date(registered_at)
        if not is_legacy:
            if registered_date is None:
                errors.append(f"{source_id}: new v1.2 website requires registeredAt YYYY-MM-DD")
        elif registered_at is not None and registered_date is None:
            errors.append(f"{source_id}: invalid registeredAt: {registered_at!r}")

        if requires_registration_metadata(str(source_id), registered_date, registration_cutover):
            for field in registration_required:
                value = row.get(field)
                if field not in row or value is None:
                    errors.append(f"{source_id}: new Website registration requires {field}")
            publisher = row.get("publisher")
            if not isinstance(publisher, str) or not publisher.strip():
                errors.append(f"{source_id}: publisher must be a non-empty string")
            authors = row.get("authors")
            if not isinstance(authors, list) or not authors or any(not isinstance(author, str) or not author.strip() for author in authors):
                errors.append(f"{source_id}: authors must be a non-empty list of non-empty strings")
            if iso_date(row.get("publishedAt")) is None:
                errors.append(f"{source_id}: publishedAt must be a real ISO date YYYY-MM-DD")
            content_type = row.get("contentType")
            if not isinstance(content_type, str) or not content_type.strip():
                errors.append(f"{source_id}: contentType must be a non-empty string")
        validate_source_note(row, errors)

        resource = resources_by_id.get(source_id)
        if resource is None:
            errors.append(f"{source_id}: website missing from resources catalog")
        elif resource.get("kind") != "website":
            errors.append(f"{source_id}: resources catalog kind mismatch")
        else:
            for field in (
                "url",
                "canonicalUrl",
                "reviewState",
                "useState",
                "confidence",
                "freshness",
                "registeredAt",
            ):
                if resource.get(field) != row.get(field):
                    errors.append(f"{source_id}: website/resources field mismatch: {field}")
            for field in ("category", "tags"):
                if resource.get(field) != row.get(field):
                    errors.append(f"{source_id}: website/resources field mismatch: {field}")

    return errors


def main() -> None:
    errors = validate()
    if errors:
        print("FAILED: Catalog Schema v1.2")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print("OK: Catalog Schema v1.2")


if __name__ == "__main__":
    main()
