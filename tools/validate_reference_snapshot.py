#!/usr/bin/env python3
"""Validate a local reference snapshot and its deterministic rebuild."""

from __future__ import annotations

import argparse
from pathlib import Path

try:
    from build_reference_snapshot import build_snapshot
    from knowledge_index import CATALOG, load_json
except ModuleNotFoundError:  # Allow direct module discovery from repo root.
    from tools.build_reference_snapshot import build_snapshot
    from tools.knowledge_index import CATALOG, load_json


def validate(snapshot: dict, *, check_rebuild: bool = True) -> list[str]:
    errors: list[str] = []
    if snapshot.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if snapshot.get("kind") != "myresourcecenter-reference-snapshot":
        errors.append("kind must be myresourcecenter-reference-snapshot")
    if snapshot.get("source_policy", {}).get("raw_document_body_included") is not False:
        errors.append("raw_document_body_included must be false")
    resources = snapshot.get("resources")
    collections = snapshot.get("collections")
    relations = snapshot.get("relations")
    documents = snapshot.get("evidence_documents")
    for name, value in (("resources", resources), ("collections", collections), ("relations", relations), ("evidence_documents", documents)):
        if not isinstance(value, list):
            errors.append(f"{name} must be an array")
    if not all(isinstance(value, list) for value in (resources, collections, relations, documents)):
        return errors

    resource_ids: set[str] = set()
    for resource in resources:
        resource_id = resource.get("resource_id") if isinstance(resource, dict) else None
        if not isinstance(resource_id, str) or not resource_id:
            errors.append("resource_id is required")
            continue
        if resource_id in resource_ids:
            errors.append(f"duplicate resource_id: {resource_id}")
        resource_ids.add(resource_id)
        if not isinstance(resource.get("title"), str) or not resource["title"].strip():
            errors.append(f"{resource_id}: title is required")
        if not isinstance(resource.get("eligibility"), dict):
            errors.append(f"{resource_id}: eligibility is required")
        for field in ("topics", "tags", "key_facts", "collection_ids", "relation_refs"):
            if not isinstance(resource.get(field), list):
                errors.append(f"{resource_id}: {field} must be an array")

    collection_ids = set()
    for collection in collections:
        collection_id = collection.get("collection_id") if isinstance(collection, dict) else None
        if not isinstance(collection_id, str) or not collection_id:
            errors.append("collection_id is required")
            continue
        if collection_id in collection_ids:
            errors.append(f"duplicate collection_id: {collection_id}")
        collection_ids.add(collection_id)
        if not isinstance(collection.get("resources"), list):
            errors.append(f"{collection_id}: resources must be an array")

    for relation in relations:
        if not isinstance(relation, dict) or not all(isinstance(relation.get(key), str) and relation[key] for key in ("from", "to", "relation")):
            errors.append("relations require from, to, and relation strings")

    seen_documents: set[str] = set()
    for document in documents:
        document_id = document.get("document_id") if isinstance(document, dict) else None
        if not isinstance(document_id, str) or not document_id:
            errors.append("document_id is required")
            continue
        if document_id in seen_documents:
            errors.append(f"duplicate document_id: {document_id}")
        seen_documents.add(document_id)
        if not isinstance(document.get("facts"), list) or not document["facts"]:
            errors.append(f"{document_id}: facts are required")
        source = document.get("source")
        if not isinstance(source, dict):
            errors.append(f"{document_id}: source is required")
        elif not source.get("source_uri") and not source.get("file_name"):
            errors.append(f"{document_id}: source locator is required")
        if document.get("untrusted_reference") is not True:
            errors.append(f"{document_id}: untrusted_reference must be true")

    counts = snapshot.get("counts") if isinstance(snapshot.get("counts"), dict) else {}
    expected_counts = {
        "resources": len(resources),
        "collections": len(collections),
        "relations": len(relations),
        "evidence_documents": len(documents),
        "evidence_facts": sum(len(item.get("facts", [])) for item in documents),
    }
    for key, expected in expected_counts.items():
        if counts.get(key) != expected:
            errors.append(f"counts.{key} mismatch: {counts.get(key)!r} != {expected}")

    if check_rebuild:
        rebuilt = build_snapshot()
        if snapshot != rebuilt:
            errors.append("reference snapshot differs from deterministic rebuild")
            errors.append(f"current source_revision: {snapshot.get('source_revision')}")
            errors.append(f"expected source_revision: {rebuilt.get('source_revision')}")
            errors.append(f"current snapshot_revision: {snapshot.get('snapshot_revision')}")
            errors.append(f"expected snapshot_revision: {rebuilt.get('snapshot_revision')}")
            current_rows = {row.get('resource_id'): row for row in snapshot.get('resources', []) if isinstance(row, dict)}
            rebuilt_rows = {row.get('resource_id'): row for row in rebuilt.get('resources', []) if isinstance(row, dict)}
            for resource_id in sorted(set(current_rows) | set(rebuilt_rows)):
                if current_rows.get(resource_id) != rebuilt_rows.get(resource_id):
                    errors.append(f"resource mismatch {resource_id}: current={current_rows.get(resource_id)!r} expected={rebuilt_rows.get(resource_id)!r}")
                    break
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=CATALOG / "reference-snapshot.json")
    parser.add_argument("--no-rebuild-check", action="store_true")
    args = parser.parse_args()
    if not args.path.is_file():
        raise SystemExit(f"FAILED: reference snapshot missing: {args.path}")
    errors = validate(load_json(args.path), check_rebuild=not args.no_rebuild_check)
    if errors:
        print("FAILED: Reference Snapshot")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"OK: Reference Snapshot ({len(load_json(args.path).get('resources', []))} resources)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
