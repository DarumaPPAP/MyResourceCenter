from __future__ import annotations

import argparse
from pathlib import Path

from knowledge_index import CATALOG, ROOT, load_json, parse_coverage_evidence, stable_document_id, write_json


def build_evidence_index() -> dict:
    documents = load_json(CATALOG / "documents.json")
    output_documents: list[dict] = []
    evidence_count = 0

    for document in documents:
        path = ROOT / document.get("path", "")
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        evidence = parse_coverage_evidence(text, document)
        if not evidence:
            continue
        evidence_count += len(evidence)
        output_documents.append(
            {
                "documentId": stable_document_id(document),
                "path": document["path"],
                "title": document.get("title"),
                "evidence": evidence,
            }
        )

    output_documents.sort(key=lambda item: item["path"])
    return {
        "schemaVersion": "1.0.0",
        "kind": "rebuildable-evidence-index",
        "generatedFrom": ["catalog/documents.json", "sources/markdown/*:原資料カバレッジ"],
        "documentCount": len(output_documents),
        "evidenceCount": evidence_count,
        "documents": output_documents,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=CATALOG / "evidence.json")
    args = parser.parse_args()

    index = build_evidence_index()
    write_json(args.output, index)
    print(
        f"Evidence Index: {index['evidenceCount']} evidence entries / "
        f"{index['documentCount']} documents -> {args.output}"
    )


if __name__ == "__main__":
    main()
