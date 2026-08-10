from __future__ import annotations

import argparse
from pathlib import Path

from generate_evidence_index import build_evidence_index
from knowledge_index import CATALOG, load_json


def validate(index: dict, check_rebuild: bool = True) -> list[str]:
    errors: list[str] = []
    if index.get("schemaVersion") != "1.0.0":
        errors.append("evidence schemaVersion must be 1.0.0")
    if index.get("kind") != "rebuildable-evidence-index":
        errors.append("evidence kind must be rebuildable-evidence-index")

    seen_ids: set[str] = set()
    evidence_count = 0
    for document in index.get("documents", []):
        document_id = document.get("documentId")
        path = document.get("path")
        if not isinstance(document_id, str) or not document_id.startswith("DOC-"):
            errors.append(f"invalid documentId: {document_id!r}")
        if not isinstance(path, str) or not path:
            errors.append(f"{document_id}: path is required")

        for item in document.get("evidence", []):
            evidence_count += 1
            evidence_id = item.get("id")
            if not isinstance(evidence_id, str) or not evidence_id.startswith("EVD-"):
                errors.append(f"{document_id}: invalid evidence id: {evidence_id!r}")
                continue
            if evidence_id in seen_ids:
                errors.append(f"duplicate evidence id: {evidence_id}")
            seen_ids.add(evidence_id)

            if not str(item.get("topic", "")).strip():
                errors.append(f"{evidence_id}: topic is required")
            if not str(item.get("section", "")).strip():
                errors.append(f"{evidence_id}: section is required")

            location = item.get("sourceLocation")
            if not isinstance(location, dict):
                errors.append(f"{evidence_id}: sourceLocation must be an object")
                continue
            if location.get("type") not in {"page", "slide"}:
                errors.append(f"{evidence_id}: invalid sourceLocation type: {location.get('type')!r}")
            start = location.get("start")
            end = location.get("end")
            if not isinstance(start, int) or not isinstance(end, int) or start <= 0 or end < start:
                errors.append(f"{evidence_id}: invalid source range: {start!r}-{end!r}")
            if not str(location.get("sourceText", "")).strip():
                errors.append(f"{evidence_id}: sourceText is required for auditability")

    if index.get("evidenceCount") != evidence_count:
        errors.append(
            f"evidenceCount mismatch: {index.get('evidenceCount')} != {evidence_count}"
        )
    if index.get("documentCount") != len(index.get("documents", [])):
        errors.append("documentCount mismatch")

    if check_rebuild:
        expected = build_evidence_index()
        if index != expected:
            errors.append("Evidence Index differs from deterministic rebuild")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=CATALOG / "evidence.json")
    parser.add_argument("--no-rebuild-check", action="store_true")
    args = parser.parse_args()

    if not args.path.exists():
        raise SystemExit(f"FAILED: Evidence Index missing: {args.path}")
    index = load_json(args.path)
    errors = validate(index, check_rebuild=not args.no_rebuild_check)
    if errors:
        print("FAILED: Evidence Index")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print(f"OK: Evidence Index ({index['evidenceCount']} entries)")


if __name__ == "__main__":
    main()
