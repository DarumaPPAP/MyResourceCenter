from __future__ import annotations

import argparse
import json
from pathlib import Path

from knowledge_index import CATALOG, ROOT, load_json, write_json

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


def _drive_inventory() -> dict[str, dict]:
    path = CATALOG / "originals.json"
    if not path.exists():
        return {}
    rows = load_json(path)
    return {
        str(item.get("driveId")): item
        for item in rows
        if isinstance(item, dict) and item.get("driveId")
    }


def _source_from_state(state: dict, inventory: dict[str, dict]) -> dict:
    source = state.get("source") if isinstance(state.get("source"), dict) else {}
    drive_id = source.get("driveFileId")
    file_name = source.get("fileName")
    source_type = source.get("type")

    legacy_path = state.get("sourcePath")
    if not drive_id and isinstance(legacy_path, str) and legacy_path.startswith("gdrive://"):
        drive_id = legacy_path.removeprefix("gdrive://")
    record = inventory.get(str(drive_id)) if drive_id else None
    if record:
        file_name = file_name or record.get("file")
        source_type = source_type or str(record.get("format") or "").upper() or None
    return {
        "type": source_type,
        "fileName": file_name,
        "driveFileId": drive_id,
    }


def _normalize_evidence(item: dict) -> dict | None:
    evidence_id = item.get("id")
    if not isinstance(evidence_id, str) or not evidence_id:
        return None

    if isinstance(item.get("sourceUnits"), list) and item.get("fact") is not None:
        source_units = [unit for unit in item.get("sourceUnits", []) if isinstance(unit, int) and unit > 0]
        return {
            "id": evidence_id,
            "sourceUnits": source_units,
            "kind": str(item.get("kind") or "evidence"),
            "fact": str(item.get("fact") or "").strip(),
            "importance": item.get("importance"),
            "targetSections": list(item.get("targetSections") or []),
            "integrated": item.get("integrated"),
        }

    location = item.get("sourceLocation") if isinstance(item.get("sourceLocation"), dict) else {}
    start = location.get("start")
    end = location.get("end")
    source_units: list[int] = []
    if isinstance(start, int) and isinstance(end, int) and start > 0 and end >= start:
        source_units = list(range(start, end + 1))
    return {
        "id": evidence_id,
        "sourceUnits": source_units,
        "kind": str(item.get("type") or "evidence"),
        "fact": str(item.get("claim") or "").strip(),
        "importance": item.get("importance"),
        "targetSections": list(item.get("targetSections") or []),
        "integrated": item.get("integrated"),
    }


def build_evidence_index() -> dict:
    documents: list[dict] = []
    evidence_count = 0
    inventory = _drive_inventory()

    if EVIDENCE_ROOT.exists():
        for workspace in sorted(path for path in EVIDENCE_ROOT.iterdir() if path.is_dir()):
            state_path = workspace / "state.json"
            evidence_path = workspace / "evidence.jsonl"
            if not state_path.exists() or not evidence_path.exists():
                continue

            state = json.loads(state_path.read_text(encoding="utf-8"))
            raw_evidence = _read_jsonl(evidence_path)
            evidence = [normalized for item in raw_evidence if (normalized := _normalize_evidence(item)) is not None]
            document_id = state.get("documentId")
            if not isinstance(document_id, str) or not document_id:
                continue

            source = _source_from_state(state, inventory)
            evidence_count += len(evidence)
            documents.append(
                {
                    "documentId": document_id,
                    "workspacePath": workspace.relative_to(ROOT).as_posix(),
                    "title": state.get("title"),
                    "source": source,
                    "evidence": evidence,
                }
            )

    documents.sort(key=lambda item: item["documentId"])
    return {
        "schemaVersion": "2.1.0",
        "kind": "rebuildable-evidence-index",
        "generatedFrom": [
            "sources/evidence/*/state.json",
            "sources/evidence/*/evidence.jsonl",
            "catalog/originals.json:Drive identity resolution",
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
