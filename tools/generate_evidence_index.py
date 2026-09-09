from __future__ import annotations

import argparse
import json
from pathlib import Path

from knowledge_index import CATALOG, ROOT, write_json

EVIDENCE_ROOT = ROOT / "sources" / "evidence"


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def build_evidence_index() -> dict:
    documents: list[dict] = []
    evidence_count = 0

    if EVIDENCE_ROOT.exists():
        for workspace in sorted(path for path in EVIDENCE_ROOT.iterdir() if path.is_dir()):
            state_path = workspace / "state.json"
            evidence_path = workspace / "evidence.jsonl"
            if not state_path.exists() or not evidence_path.exists():
                continue

            state = json.loads(state_path.read_text(encoding="utf-8"))
            evidence = _read_jsonl(evidence_path)
            document_id = state.get("documentId")
            if not isinstance(document_id, str) or not document_id:
                continue

            source = state.get("source") if isinstance(state.get("source"), dict) else {}
            evidence_count += len(evidence)
            documents.append(
                {
                    "documentId": document_id,
                    "workspacePath": workspace.relative_to(ROOT).as_posix(),
                    "title": state.get("title"),
                    "source": {
                        "type": source.get("type"),
                        "fileName": source.get("fileName"),
                        "driveFileId": source.get("driveFileId"),
                    },
                    "evidence": evidence,
                }
            )

    documents.sort(key=lambda item: item["documentId"])
    return {
        "schemaVersion": "2.0.0",
        "kind": "rebuildable-evidence-index",
        "generatedFrom": [
            "sources/evidence/*/state.json",
            "sources/evidence/*/evidence.jsonl",
        ],
        "documentCount": len(documents),
        "evidenceCount": evidence_count,
        "documents": documents,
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
