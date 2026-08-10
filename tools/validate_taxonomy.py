from __future__ import annotations

import argparse
import json
from pathlib import Path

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


def build_alias_map(
    registry: dict,
    section: str,
    errors: list[str],
) -> tuple[set[str], dict[str, str], dict[str, str]]:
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
        for alias in entry.get("aliases", []):
            if not isinstance(alias, str) or not alias.strip():
                errors.append(f"taxonomy {section}: invalid alias on {key}: {alias!r}")
                continue
            if alias == key:
                errors.append(f"taxonomy {section}: canonical value repeated as alias: {key}")
                continue

            previous = aliases.get(alias)
            if previous and previous != key:
                errors.append(f"taxonomy {section}: duplicate alias {alias!r}: {previous}, {key}")
            aliases[alias] = key

            folded_alias = alias.casefold()
            previous_folded = folded.get(folded_alias)
            if previous_folded and previous_folded != key:
                errors.append(
                    f"taxonomy {section}: case-insensitive collision {alias!r}: "
                    f"{previous_folded}, {key}"
                )
            folded[folded_alias] = key

    return canonical, aliases, folded


def validate_catalog_value(
    source_id: str,
    field: str,
    value: str,
    canonical: set[str],
    aliases: dict[str, str],
    folded: dict[str, str],
    errors: list[str],
) -> bool:
    if value in aliases:
        errors.append(f"{source_id}: alias must not be stored in {field}: {value} -> {aliases[value]}")
        return False
    if value in canonical:
        return True

    folded_match = folded.get(value.casefold())
    if folded_match:
        errors.append(
            f"{source_id}: case/alias variant must not be stored in {field}: "
            f"{value} -> {folded_match}"
        )
        return False
    return False


def is_legacy_unknown_tag_source(source_id: str, row: dict, taxonomy: dict) -> bool:
    cutoff = taxonomy.get("policies", {}).get("legacyUnknownTagMaxWebsiteId")
    if not cutoff or not isinstance(source_id, str):
        return False

    # Explicit migration boundary captured from the v1.0 Website catalog.
    # New registrations receive a newer Resource ID and concrete registeredAt,
    # so registeredAt=null by itself can no longer bypass Taxonomy enforcement.
    return source_id <= cutoff and row.get("registeredAt") is None


def validate(strict_legacy_tags: bool = False) -> tuple[list[str], list[str]]:
    taxonomy = load_json(TAXONOMY_PATH)
    websites = load_manifest_rows("websites.json")
    errors: list[str] = []
    warnings: list[str] = []

    domain_values, domain_aliases, domain_folded = build_alias_map(taxonomy, "domains", errors)
    tag_values, tag_aliases, tag_folded = build_alias_map(taxonomy, "tags", errors)
    engine_values, engine_aliases, engine_folded = build_alias_map(taxonomy, "engines", errors)

    for tag_key, entry in taxonomy.get("tags", {}).items():
        domain = entry.get("domain")
        if domain not in domain_values:
            errors.append(f"taxonomy tags: {tag_key} references unknown domain: {domain!r}")

    for row in websites:
        source_id = row.get("id", "<unknown>")

        for field, canonical, aliases, folded in (
            ("domains", domain_values, domain_aliases, domain_folded),
            ("engines", engine_values, engine_aliases, engine_folded),
        ):
            values = row.get(field) or []
            if not isinstance(values, list):
                errors.append(f"{source_id}: {field} must be an array")
                continue

            seen: set[str] = set()
            seen_folded: dict[str, str] = {}
            for value in values:
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{source_id}: invalid {field} value: {value!r}")
                    continue

                if value in seen:
                    errors.append(f"{source_id}: duplicate {field} value: {value}")
                seen.add(value)

                folded_value = value.casefold()
                previous_case = seen_folded.get(folded_value)
                if previous_case is not None and previous_case != value:
                    errors.append(
                        f"{source_id}: case-only duplicate {field} value: "
                        f"{previous_case}, {value}"
                    )
                seen_folded[folded_value] = value

                valid = validate_catalog_value(
                    source_id,
                    field,
                    value,
                    canonical,
                    aliases,
                    folded,
                    errors,
                )
                if not valid and value not in aliases and value.casefold() not in folded:
                    errors.append(f"{source_id}: unknown {field} value: {value}")

        tags = row.get("tags") or []
        if not isinstance(tags, list):
            errors.append(f"{source_id}: tags must be an array")
            continue

        seen_tags: set[str] = set()
        seen_tags_folded: dict[str, str] = {}
        for tag in tags:
            if not isinstance(tag, str) or not tag.strip():
                errors.append(f"{source_id}: invalid tag: {tag!r}")
                continue

            if tag in seen_tags:
                errors.append(f"{source_id}: duplicate tag: {tag}")
            seen_tags.add(tag)

            folded_tag = tag.casefold()
            previous_case = seen_tags_folded.get(folded_tag)
            if previous_case is not None and previous_case != tag:
                errors.append(f"{source_id}: case-only duplicate tag: {previous_case}, {tag}")
            seen_tags_folded[folded_tag] = tag

            if tag in tag_aliases:
                errors.append(f"{source_id}: alias must not be stored as tag: {tag} -> {tag_aliases[tag]}")
                continue
            if tag in tag_values:
                continue

            folded_match = tag_folded.get(folded_tag)
            if folded_match:
                errors.append(f"{source_id}: case/alias variant must not be stored as tag: {tag} -> {folded_match}")
                continue

            message = f"{source_id}: unknown tag: {tag}"
            if is_legacy_unknown_tag_source(source_id, row, taxonomy) and not strict_legacy_tags:
                warnings.append(message)
            else:
                errors.append(message)

    return errors, warnings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--strict-legacy-tags",
        action="store_true",
        help="treat unknown tags on migrated legacy sources as errors",
    )
    args = parser.parse_args()

    errors, warnings = validate(strict_legacy_tags=args.strict_legacy_tags)
    for warning in warnings:
        print("WARNING:", warning)

    if errors:
        print("FAILED: taxonomy")
        for error in errors:
            print("-", error)
        raise SystemExit(1)

    print(f"OK: taxonomy ({len(warnings)} legacy tag warnings)")


if __name__ == "__main__":
    main()
