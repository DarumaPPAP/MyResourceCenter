from __future__ import annotations

import argparse
import re
from pathlib import Path

from generate_search_index import build_search_index
from knowledge_index import CATALOG, ROOT, load_json, stable_document_id

HEADING_LINE_RE = re.compile(r"^#{2,4}\s+(.+?)\s*$")


def document_lookup() -> dict[str, dict]:
    documents = load_json(CATALOG / "documents.json")
    return {stable_document_id(document): document for document in documents}


def validate(index: dict, check_rebuild: bool = True) -> list[str]:
    errors: list[str] = []
    if index.get("schemaVersion") != "1.0.0":
        errors.append("search index schemaVersion must be 1.0.0")
    if index.get("kind") != "rebuildable-section-index":
        errors.append("search index kind must be rebuildable-section-index")

    documents = document_lookup()
    seen_ids: set[str] = set()
    chunks = index.get("chunks", [])
    if not isinstance(chunks, list):
        return errors + ["chunks must be an array"]

    for chunk in chunks:
        chunk_id = chunk.get("chunkId")
        document_id = chunk.get("documentId")
        path = chunk.get("markdownPath")
        heading = chunk.get("heading")
        line_start = chunk.get("lineStart")
        line_end = chunk.get("lineEnd")

        if not isinstance(chunk_id, str) or not chunk_id.startswith("CHK-"):
            errors.append(f"invalid chunkId: {chunk_id!r}")
            continue
        if chunk_id in seen_ids:
            errors.append(f"duplicate chunkId: {chunk_id}")
        seen_ids.add(chunk_id)

        if "resourceId" in chunk:
            errors.append(
                f"{chunk_id}: resourceId is reserved for RES-* Catalog identity; use documentId for DOC-*"
            )

        document = documents.get(document_id)
        if document is None:
            errors.append(f"{chunk_id}: unknown documentId: {document_id}")
            continue
        if path != document.get("path"):
            errors.append(f"{chunk_id}: markdownPath/documentId mismatch")
            continue

        markdown_path = ROOT / path
        if not markdown_path.exists():
            errors.append(f"{chunk_id}: Markdown missing: {path}")
            continue
        lines = markdown_path.read_text(encoding="utf-8").splitlines()
        if not isinstance(line_start, int) or not isinstance(line_end, int):
            errors.append(f"{chunk_id}: lineStart/lineEnd must be integers")
            continue
        if line_start <= 0 or line_end < line_start or line_start > len(lines):
            errors.append(f"{chunk_id}: invalid line range: {line_start}-{line_end}")
            continue

        match = HEADING_LINE_RE.match(lines[line_start - 1])
        if not match or match.group(1).strip() != heading:
            errors.append(f"{chunk_id}: lineStart does not point to heading {heading!r}")
        if not str(chunk.get("markdownAnchor", "")).startswith("#"):
            errors.append(f"{chunk_id}: markdownAnchor is required")
        if not isinstance(chunk.get("summary"), str):
            errors.append(f"{chunk_id}: summary must be a string")
        for field in ("domains", "topics", "tags", "evidence"):
            if not isinstance(chunk.get(field), list):
                errors.append(f"{chunk_id}: {field} must be an array")

    if index.get("chunkCount") != len(chunks):
        errors.append(f"chunkCount mismatch: {index.get('chunkCount')} != {len(chunks)}")
    document_count = len({chunk.get("documentId") for chunk in chunks})
    if index.get("documentCount") != document_count:
        errors.append(f"documentCount mismatch: {index.get('documentCount')} != {document_count}")

    if check_rebuild:
        expected = build_search_index()
        if index != expected:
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
