from __future__ import annotations

import argparse
from pathlib import Path

from generate_evidence_index import build_evidence_index
from knowledge_index import CATALOG, load_json


def validate(index: dict, check_rebuild: bool = True) -> list[str]:
    errors: list[str] = []
    # The generator emits 2.1.0 after adding source identity resolution. Keep
    # 2.0.0 readable so older checked-in snapshots remain reviewable, while
    # rejecting unrelated schema versions.
    if index.get("schemaVersion") not in {"2.0.0", "2.1.0"}:
        errors.append("evidence schemaVersion must be 2.0.0 or 2.1.0")
    if index.get("kind") != "rebuildable-evidence-index":
        errors.append("evidence kind must be rebuildable-evidence-index")

    seen_ids: set[str] = set()
    evidence_count = 0
    documents = index.get("documents", [])
    if not isinstance(documents, list):
        return errors + ["documents must be an array"]

    for document in documents:
        document_id = document.get("documentId")
        workspace = document.get("workspacePath")
        source = document.get("source")
        if not isinstance(document_id, str) or not document_id.startswith("DOC-"):
            errors.append(f"invalid documentId: {document_id!r}")
        if not isinstance(workspace, str) or not workspace.startswith("sources/evidence/"):
            errors.append(f"{document_id}: workspacePath must point to sources/evidence/")
        if not isinstance(source, dict):
            errors.append(f"{document_id}: source must be an object")
        elif not str(source.get("fileName") or "").strip():
            errors.append(f"{document_id}: source.fileName is required")

        for item in document.get("evidence", []):
            evidence_count += 1
            evidence_id = item.get("id")
            if not isinstance(evidence_id, str) or not evidence_id.strip():
                errors.append(f"{document_id}: evidence id is required")
                continue
            scoped_id = f"{document_id}:{evidence_id}"
            if scoped_id in seen_ids:
                errors.append(f"duplicate evidence id in document: {scoped_id}")
            seen_ids.add(scoped_id)
            if not str(item.get("kind") or "").strip():
                errors.append(f"{scoped_id}: kind is required")
            if not str(item.get("fact") or "").strip():
                errors.append(f"{scoped_id}: fact is required")
            units = item.get("sourceUnits")
            if not isinstance(units, list) or not units or any(not isinstance(unit, int) or unit <= 0 for unit in units):
                errors.append(f"{scoped_id}: sourceUnits must be positive integer array")

    if index.get("evidenceCount") != evidence_count:
        errors.append(f"evidenceCount mismatch: {index.get('evidenceCount')} != {evidence_count}")
    if index.get("documentCount") != len(documents):
        errors.append("documentCount mismatch")

    if check_rebuild and index != build_evidence_index():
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
