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


def build_alias_map(registry: dict, section: str, errors: list[str]) -> tuple[set[str], dict[str, str]]:
    values = registry.get(section, {})
    canonical = set(values)
    aliases: dict[str, str] = {}

    for key, entry in values.items():
        for alias in entry.get("aliases", []):
            if alias == key:
                errors.append(f"taxonomy {section}: canonical value repeated as alias: {key}")
                continue
            previous = aliases.get(alias)
            if previous and previous != key:
                errors.append(f"taxonomy {section}: duplicate alias {alias!r}: {previous}, {key}")
            aliases[alias] = key

    return canonical, aliases


def validate(strict_legacy_tags: bool = False) -> tuple[list[str], list[str]]:
    taxonomy = load_json(TAXONOMY_PATH)
    websites = load_manifest_rows("websites.json")
    errors: list[str] = []
    warnings: list[str] = []

    domain_values, domain_aliases = build_alias_map(taxonomy, "domains", errors)
    tag_values, tag_aliases = build_alias_map(taxonomy, "tags", errors)
    engine_values, engine_aliases = build_alias_map(taxonomy, "engines", errors)

    for row in websites:
        source_id = row.get("id", "<unknown>")

        for field, canonical, aliases in (
            ("domains", domain_values, domain_aliases),
            ("engines", engine_values, engine_aliases),
        ):
            seen: set[str] = set()
            for value in row.get(field) or []:
                if value in seen:
                    errors.append(f"{source_id}: duplicate {field} value: {value}")
                seen.add(value)
                if value in aliases:
                    errors.append(
                        f"{source_id}: alias must not be stored in {field}: {value} -> {aliases[value]}"
                    )
                elif value not in canonical:
                    errors.append(f"{source_id}: unknown {field} value: {value}")

        seen_tags: set[str] = set()
        for tag in row.get("tags") or []:
            if tag in seen_tags:
                errors.append(f"{source_id}: duplicate tag: {tag}")
            seen_tags.add(tag)

            if tag in tag_aliases:
                errors.append(f"{source_id}: alias must not be stored as tag: {tag} -> {tag_aliases[tag]}")
                continue
            if tag in tag_values:
                continue

            # Existing sources are intentionally not bulk-normalized by inference.
            # A migrated legacy source has registeredAt=null. New registrations must
            # use the controlled registry and therefore fail on unknown tags.
            is_legacy_migration = row.get("registeredAt") is None
            message = f"{source_id}: unknown tag: {tag}"
            if is_legacy_migration and not strict_legacy_tags:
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
