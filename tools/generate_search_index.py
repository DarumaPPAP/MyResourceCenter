from __future__ import annotations

import argparse
from pathlib import Path

from generate_evidence_index import build_evidence_index
from knowledge_index import (
    CATALOG,
    ROOT,
    canonical_domains,
    extract_summary,
    load_json,
    match_evidence_ids,
    parse_markdown_sections,
    stable_document_id,
    stable_id,
    write_json,
)


def evidence_by_document(index: dict) -> dict[str, list[dict]]:
    return {
        document["documentId"]: document.get("evidence", [])
        for document in index.get("documents", [])
    }


def build_search_index(evidence_index: dict | None = None) -> dict:
    documents = load_json(CATALOG / "documents.json")
    taxonomy = load_json(CATALOG / "taxonomy.json")
    evidence_index = evidence_index or build_evidence_index()
    evidence_lookup = evidence_by_document(evidence_index)
    chunks: list[dict] = []

    for document in documents:
        path = ROOT / document.get("path", "")
        if not path.exists():
            continue

        document_id = stable_document_id(document)
        text = path.read_text(encoding="utf-8")
        document_evidence = evidence_lookup.get(document_id, [])
        tags = list(document.get("tags") or [])
        domains = canonical_domains(tags, taxonomy)

        for section in parse_markdown_sections(text):
            chunk_id = stable_id(
                "CHK",
                document_id,
                str(section.line_start),
                section.heading,
            )
            chunks.append(
                {
                    "chunkId": chunk_id,
                    "documentId": document_id,
                    "resourceId": document_id,
                    "markdownPath": document["path"],
                    "heading": section.heading,
                    "headingLevel": section.level,
                    "summary": extract_summary(section.body),
                    "domains": domains,
                    "topics": [],
                    "tags": tags,
                    "evidence": match_evidence_ids(section.heading, document_evidence),
                    "markdownAnchor": f"#{section.anchor}",
                    "lineStart": section.line_start,
                    "lineEnd": section.line_end,
                }
            )

    chunks.sort(key=lambda item: (item["markdownPath"], item["lineStart"], item["chunkId"]))
    return {
        "schemaVersion": "1.0.0",
        "kind": "rebuildable-section-index",
        "generatedFrom": [
            "catalog/documents.json",
            "catalog/taxonomy.json",
            "sources/markdown/*.md",
            "Evidence Index",
        ],
        "documentCount": len({chunk["documentId"] for chunk in chunks}),
        "chunkCount": len(chunks),
        "chunks": chunks,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=CATALOG / "search-index.json")
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()

    evidence_index = load_json(args.evidence) if args.evidence else None
    index = build_search_index(evidence_index)
    write_json(args.output, index)
    print(
        f"Search Index: {index['chunkCount']} chunks / "
        f"{index['documentCount']} documents -> {args.output}"
    )


if __name__ == "__main__":
    main()
