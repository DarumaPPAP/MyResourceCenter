from __future__ import annotations

import argparse
from pathlib import Path

from generate_search_index import build_search_index
from knowledge_index import CATALOG, ROOT, load_json


def validate(index: dict, check_rebuild: bool = True) -> list[str]:
    errors: list[str] = []
    if index.get("schemaVersion") != "2.0.0":
        errors.append("search index schemaVersion must be 2.0.0")
    if index.get("kind") != "rebuildable-evidence-search-index":
        errors.append("search index kind must be rebuildable-evidence-search-index")

    seen_ids: set[str] = set()
    chunks = index.get("chunks", [])
    if not isinstance(chunks, list):
        return errors + ["chunks must be an array"]

    for chunk in chunks:
        chunk_id = chunk.get("chunkId")
        document_id = chunk.get("documentId")
        workspace = chunk.get("workspacePath")
        if not isinstance(chunk_id, str) or not chunk_id.startswith("CHK-"):
            errors.append(f"invalid chunkId: {chunk_id!r}")
            continue
        if chunk_id in seen_ids:
            errors.append(f"duplicate chunkId: {chunk_id}")
        seen_ids.add(chunk_id)
        if not isinstance(document_id, str) or not document_id.startswith("DOC-"):
            errors.append(f"{chunk_id}: invalid documentId: {document_id!r}")
        if not isinstance(workspace, str) or not workspace.startswith("sources/evidence/"):
            errors.append(f"{chunk_id}: invalid workspacePath")
        elif not (ROOT / workspace).exists():
            errors.append(f"{chunk_id}: evidence workspace missing: {workspace}")
        if not str(chunk.get("summary") or "").strip():
            errors.append(f"{chunk_id}: summary is required")
        units = chunk.get("sourceUnits")
        if not isinstance(units, list) or any(not isinstance(unit, int) or unit <= 0 for unit in units):
            errors.append(f"{chunk_id}: sourceUnits must be a positive integer array")
        for field in ("domains", "topics", "tags", "evidence"):
            if not isinstance(chunk.get(field), list):
                errors.append(f"{chunk_id}: {field} must be an array")
        if "markdownPath" in chunk or "markdownAnchor" in chunk or "lineStart" in chunk or "lineEnd" in chunk:
            errors.append(f"{chunk_id}: Markdown locator fields are forbidden in v2")

    if index.get("chunkCount") != len(chunks):
        errors.append(f"chunkCount mismatch: {index.get('chunkCount')} != {len(chunks)}")
    document_count = len({chunk.get("documentId") for chunk in chunks})
    if index.get("documentCount") != document_count:
        errors.append(f"documentCount mismatch: {index.get('documentCount')} != {document_count}")

    if check_rebuild and index != build_search_index():
        errors.append("Search Index differs from deterministic rebuild")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=CATALOG / "search-index.json")
    parser.add_argument("--no-rebuild-check", action="store_true")
    args = parser.parse_args()

    if not args.path.exists():
        raise SystemExit(f"FAILED: Search Index missing: {args.path}")
    index = load_json(args.path)
    errors = validate(index, check_rebuild=not args.no_rebuild_check)
    if errors:
        print("FAILED: Search Index")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print(f"OK: Search Index ({index['chunkCount']} chunks)")


if __name__ == "__main__":
    main()
