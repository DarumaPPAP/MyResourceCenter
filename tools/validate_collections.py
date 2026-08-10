from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
COLLECTIONS_PATH = CATALOG / "collections.json"

COLLECTION_ROLES = {
    "foundation",
    "overview",
    "implementation",
    "production-case",
    "optimization",
    "failure-case",
    "research",
    "advanced",
}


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


def validate() -> tuple[list[str], list[str]]:
    data = load_json(COLLECTIONS_PATH)
    resource_ids = load_resource_ids()
    meta = load_json(CATALOG / "meta.json")
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(data, list):
        return ["collections.json must be an array"], warnings

    if meta.get("collectionCount") != len(data):
        errors.append(
            f"meta collectionCount mismatch: {meta.get('collectionCount')} != {len(data)}"
        )

    collection_ids: set[str] = set()
    for index, collection in enumerate(data):
        label = f"collections[{index}]"
        if not isinstance(collection, dict):
            errors.append(f"{label}: collection must be an object")
            continue

        unknown_fields = set(collection) - {
            "id",
            "title",
            "description",
            "topics",
            "resources",
        }
        if unknown_fields:
            errors.append(f"{label}: unknown fields: {sorted(unknown_fields)}")

        collection_id = collection.get("id")
        title = collection.get("title")
        description = collection.get("description")
        topics = collection.get("topics")
        resources = collection.get("resources")

        if not isinstance(collection_id, str) or not collection_id.startswith("COL-"):
            errors.append(f"{label}: id must start with COL-")
        elif collection_id in collection_ids:
            errors.append(f"{label}: duplicate collection id: {collection_id}")
        else:
            collection_ids.add(collection_id)

        if not isinstance(title, str) or not title.strip():
            errors.append(f"{label}: title is required")
        if not isinstance(description, str) or not description.strip():
            errors.append(f"{label}: description is required")

        if not isinstance(topics, list):
            errors.append(f"{label}: topics must be an array")
        else:
            seen_topics: set[str] = set()
            for topic in topics:
                if not isinstance(topic, str) or not topic.strip():
                    errors.append(f"{label}: invalid topic: {topic!r}")
                    continue
                if topic in seen_topics:
                    errors.append(f"{label}: duplicate topic: {topic}")
                seen_topics.add(topic)

        if not isinstance(resources, list):
            errors.append(f"{label}: resources must be an array")
            continue
        if not resources:
            warnings.append(f"{collection_id}: collection has no linked resources")

        seen_resources: set[str] = set()
        for resource_index, item in enumerate(resources):
            item_label = f"{label}.resources[{resource_index}]"
            if not isinstance(item, dict):
                errors.append(f"{item_label}: resource entry must be an object")
                continue

            unknown_item_fields = set(item) - {"id", "role"}
            if unknown_item_fields:
                errors.append(f"{item_label}: unknown fields: {sorted(unknown_item_fields)}")

            source_id = item.get("id")
            role = item.get("role")
            if not isinstance(source_id, str) or not source_id:
                errors.append(f"{item_label}: id is required")
                continue
            if source_id not in resource_ids:
                errors.append(f"{item_label}: unknown Resource ID: {source_id}")
            if source_id in seen_resources:
                errors.append(f"{item_label}: duplicate resource in collection: {source_id}")
            seen_resources.add(source_id)

            if role not in COLLECTION_ROLES:
                errors.append(f"{item_label}: unknown collection role: {role!r}")

    return errors, warnings


def main() -> None:
    errors, warnings = validate()
    for warning in warnings:
        print("WARNING:", warning)

    if errors:
        print("FAILED: collections")
        for error in errors:
            print("-", error)
        raise SystemExit(1)

    collections = load_json(COLLECTIONS_PATH)
    print(f"OK: collections ({len(collections)} collections, {len(warnings)} warnings)")


if __name__ == "__main__":
    main()
