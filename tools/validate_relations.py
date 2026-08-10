from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
RELATIONS_PATH = CATALOG / "relations.json"

RELATION_TYPES = {
    "related",
    "extends",
    "contrasts",
    "alternative",
    "implements",
    "derivedFrom",
    "supersedes",
    "validates",
}
SYMMETRIC_RELATIONS = {"related", "contrasts", "alternative"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_resource_ids() -> set[str]:
    manifest = load_json(CATALOG / "resources.json")
    ids: set[str] = set()
    for shard in manifest.get("shards", []):
        for row in load_json(CATALOG / shard):
            source_id = row.get("id")
            if isinstance(source_id, str):
                ids.add(source_id)
    return ids


def relation_identity(source: str, target: str, relation: str) -> tuple[str, str, str]:
    if relation in SYMMETRIC_RELATIONS:
        left, right = sorted((source, target))
        return left, right, relation
    return source, target, relation


def validate() -> list[str]:
    data = load_json(RELATIONS_PATH)
    resource_ids = load_resource_ids()
    meta = load_json(CATALOG / "meta.json")
    errors: list[str] = []

    if not isinstance(data, list):
        return ["relations.json must be an array"]

    if meta.get("relationCount") != len(data):
        errors.append(
            f"meta relationCount mismatch: {meta.get('relationCount')} != {len(data)}"
        )

    seen: set[tuple[str, str, str]] = set()
    for index, row in enumerate(data):
        label = f"relations[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{label}: relation must be an object")
            continue

        unknown_fields = set(row) - {"from", "to", "relation"}
        if unknown_fields:
            errors.append(f"{label}: unknown fields: {sorted(unknown_fields)}")

        source = row.get("from")
        target = row.get("to")
        relation = row.get("relation")

        if not isinstance(source, str) or not source:
            errors.append(f"{label}: from must be a Resource ID")
            continue
        if not isinstance(target, str) or not target:
            errors.append(f"{label}: to must be a Resource ID")
            continue
        if relation not in RELATION_TYPES:
            errors.append(f"{label}: unknown relation type: {relation!r}")
            continue

        if source not in resource_ids:
            errors.append(f"{label}: unknown from Resource ID: {source}")
        if target not in resource_ids:
            errors.append(f"{label}: unknown to Resource ID: {target}")
        if source == target:
            errors.append(f"{label}: self relation is not allowed: {source}")

        identity = relation_identity(source, target, relation)
        if identity in seen:
            errors.append(f"{label}: duplicate relation: {source} {relation} {target}")
        seen.add(identity)

    return errors


def main() -> None:
    errors = validate()
    if errors:
        print("FAILED: relations")
        for error in errors:
            print("-", error)
        raise SystemExit(1)

    relations = load_json(RELATIONS_PATH)
    print(f"OK: relations ({len(relations)} edges)")


if __name__ == "__main__":
    main()
