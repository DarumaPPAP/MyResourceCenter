from __future__ import annotations

import argparse
import json
from pathlib import Path

from taxonomy_contract import CANONICAL_TAGS, CATEGORIES
from document_domains import validate_document_domains

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
TAXONOMY_PATH = CATALOG / "taxonomy.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest_rows(manifest_name: str) -> list[dict]:
    manifest = load_json(CATALOG / manifest_name)
    rows: list[dict] = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(CATALOG / shard))
    return rows


def build_alias_map(registry: dict, section: str, errors: list[str]):
    values = registry.get(section, {})
    canonical = set(values)
    aliases: dict[str, str] = {}
    folded: dict[str, str] = {}
    for key in canonical:
        folded_key = key.casefold()
        previous = folded.get(folded_key)
        if previous and previous != key:
            errors.append(f"taxonomy {section}: case-only canonical collision: {previous}, {key}")
        folded[folded_key] = key
    for key, entry in values.items():
        if not isinstance(entry, dict):
            errors.append(f"taxonomy {section}: entry must be an object: {key}")
            continue
        for alias in entry.get("aliases", []):
            if not isinstance(alias, str) or not alias.strip():
                errors.append(f"taxonomy {section}: invalid alias on {key}: {alias!r}")
                continue
            if alias == key:
                errors.append(f"taxonomy {section}: canonical value repeated as alias: {key}")
            previous = aliases.get(alias)
            if previous and previous != key:
                errors.append(f"taxonomy {section}: duplicate alias {alias!r}: {previous}, {key}")
            aliases[alias] = key
            folded_alias = alias.casefold()
            previous_folded = folded.get(folded_alias)
            if previous_folded and previous_folded != key:
                errors.append(f"taxonomy {section}: case-insensitive collision {alias!r}: {previous_folded}, {key}")
            folded[folded_alias] = key
    return canonical, aliases, folded


def validate_compat_values(source_id, field, values, canonical, aliases, folded, errors):
    if not isinstance(values, list):
        errors.append(f"{source_id}: {field} must be an array")
        return
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{source_id}: invalid {field} value: {value!r}")
            continue
        if value in seen:
            errors.append(f"{source_id}: duplicate {field} value: {value}")
        seen.add(value)
        if value in aliases:
            errors.append(f"{source_id}: alias must not be stored in {field}: {value} -> {aliases[value]}")
        elif value not in canonical:
            folded_match = folded.get(value.casefold())
            if folded_match:
                errors.append(f"{source_id}: case/alias variant must not be stored in {field}: {value} -> {folded_match}")
            else:
                errors.append(f"{source_id}: unknown {field} value: {value}")


def validate() -> tuple[list[str], list[str]]:
    taxonomy = load_json(TAXONOMY_PATH)
    websites = load_manifest_rows("websites.json")
    errors: list[str] = []
    warnings: list[str] = []

    if taxonomy.get("schemaVersion") != "2.0.0":
        errors.append("taxonomy schemaVersion must be 2.0.0")
    if set(taxonomy.get("categories", {})) != CATEGORIES:
        errors.append("taxonomy categories must be exactly Tech and Idea")
    for key, entry in taxonomy.get("categories", {}).items():
        if entry != {"displayName": key}:
            errors.append(f"taxonomy category {key}: expected only its displayName")
    if set(taxonomy.get("tags", {})) != set(CANONICAL_TAGS):
        errors.append("taxonomy tags must exactly match the 50 canonical Website tags")
    for key, entry in taxonomy.get("tags", {}).items():
        if not isinstance(entry, dict) or set(entry) != {"displayName", "aliases"}:
            errors.append(f"taxonomy tag {key}: flat entries require only displayName and aliases")
            continue
        if entry.get("displayName") != key or entry.get("aliases") != []:
            errors.append(f"taxonomy tag {key}: v2 canonical entries require matching displayName and no aliases")

    domain_values, domain_aliases, domain_folded = build_alias_map(taxonomy, "domains", errors)
    engine_values, engine_aliases, engine_folded = build_alias_map(taxonomy, "engines", errors)

    presentation = load_json(CATALOG / "document-presentation.json")
    errors.extend(validate_document_domains(presentation, domain_values))

    for row in websites:
        source_id = row.get("id", "<unknown>")
        if not isinstance(row.get("category"), str) or row.get("category") not in CATEGORIES:
            errors.append(f"{source_id}: Website category must be Tech or Idea")
        for field, canonical, aliases, folded in (
            ("domains", domain_values, domain_aliases, domain_folded),
            ("engines", engine_values, engine_aliases, engine_folded),
        ):
            validate_compat_values(source_id, field, row.get(field) or [], canonical, aliases, folded, errors)

        tags = row.get("tags") or []
        if not isinstance(tags, list):
            errors.append(f"{source_id}: tags must be an array")
            continue
        valid_tags = [tag for tag in tags if isinstance(tag, str)]
        if len(valid_tags) != len(set(valid_tags)):
            errors.append(f"{source_id}: duplicate tag")
        for tag in tags:
            if not isinstance(tag, str) or not tag.strip():
                errors.append(f"{source_id}: invalid tag: {tag!r}")
            elif tag not in CANONICAL_TAGS:
                errors.append(f"{source_id}: unknown v2 canonical tag: {tag}")

    return errors, warnings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    errors, warnings = validate()
    for warning in warnings:
        print("WARNING:", warning)
    if errors:
        print("FAILED: taxonomy v2")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print("OK: taxonomy v2 (2 categories, 50 flat tags)")


if __name__ == "__main__":
    main()
