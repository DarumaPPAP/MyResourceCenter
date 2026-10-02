from __future__ import annotations

import argparse
from pathlib import Path

from generate_evidence_index import build_evidence_index
from knowledge_index import CATALOG, canonical_domains, load_json, stable_id, write_json


def _document_metadata() -> dict[str, dict]:
    path = CATALOG / "legacy-document-metadata.json"
    if not path.exists():
        return {}
    return {
        str(item.get("original", "")): item
        for item in load_json(path)
        if isinstance(item, dict) and item.get("original")
    }


def build_search_index(evidence_index: dict | None = None) -> dict:
    taxonomy = load_json(CATALOG / "taxonomy.json")
    evidence_index = evidence_index or build_evidence_index()
    metadata = _document_metadata()
    chunks: list[dict] = []

    for document in evidence_index.get("documents", []):
        document_id = document["documentId"]
        source = document.get("source") if isinstance(document.get("source"), dict) else {}
        source_file = str(source.get("fileName") or "")
        doc_meta = metadata.get(source_file, {})
        tags = list(doc_meta.get("tags") or [])
        domains = list(doc_meta.get("domains") or canonical_domains(tags, taxonomy))

        for item in document.get("evidence", []):
            evidence_id = str(item.get("id") or "")
            fact = str(item.get("fact") or "").strip()
            kind = str(item.get("kind") or "evidence")
            source_units = [unit for unit in item.get("sourceUnits", []) if isinstance(unit, int)]
            chunk_id = stable_id("CHK", document_id, evidence_id or fact)
            chunks.append(
                {
                    "chunkId": chunk_id,
                    "documentId": document_id,
                    "workspacePath": document.get("workspacePath"),
                    "sourceFile": source_file or None,
                    "driveFileId": source.get("driveFileId"),
                    "heading": kind,
                    "summary": fact,
                    "sourceUnits": source_units,
                    "domains": domains,
                    "topics": [kind] if kind else [],
                    "tags": tags,
                    "evidence": [evidence_id] if evidence_id else [],
                }
            )

    chunks.sort(key=lambda item: (item["documentId"], item["sourceUnits"], item["chunkId"]))
    return {
        "schemaVersion": "2.0.0",
        "kind": "rebuildable-evidence-search-index",
        "generatedFrom": [
            "sources/evidence/*/state.json",
            "sources/evidence/*/evidence.jsonl",
            "catalog/taxonomy.json",
            "catalog/legacy-document-metadata.json:metadata-only",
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
