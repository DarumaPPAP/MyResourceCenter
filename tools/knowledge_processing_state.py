from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from knowledge_index import ROOT, stable_document_id, write_json

EVIDENCE_ROOT = ROOT / "sources" / "evidence"
UNIT_KINDS = {"page", "slide", "section"}
UNIT_STATUSES = {"pending", "complete", "failed", "skipped"}
IMPORTANCE = {"critical", "important", "supporting", "reference"}
EVIDENCE_TYPES = {
    "concept", "requirement", "constraint", "architecture", "pipeline", "data", "resource",
    "algorithm", "equation", "code", "decision", "alternative", "rejected-alternative",
    "performance", "quality", "failure", "artifact", "edge-case", "production-rule",
    "workflow", "validation", "example", "definition", "reference",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def document_id_for_markdown(markdown_path: str) -> str:
    return stable_document_id({"path": markdown_path})


def workspace_path(document_id: str, evidence_root: Path = EVIDENCE_ROOT) -> Path:
    return evidence_root / document_id


def unit_id(kind: str, index: int) -> str:
    return f"{kind}-{index:04d}"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_evidence(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def write_evidence(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8")


def initialize_workspace(markdown_path: str, source_path: str, source_hash: str, unit_kind: str, unit_count: int, evidence_root: Path = EVIDENCE_ROOT) -> str:
    if unit_kind not in UNIT_KINDS:
        raise ValueError(f"unsupported unit kind: {unit_kind}")
    if unit_count <= 0:
        raise ValueError("unit_count must be > 0")
    if not source_hash:
        raise ValueError("source_hash is required")

    document_id = document_id_for_markdown(markdown_path)
    workspace = workspace_path(document_id, evidence_root)
    workspace.mkdir(parents=True, exist_ok=True)
    if (workspace / "state.json").exists():
        raise FileExistsError(f"workspace already exists: {workspace}")

    timestamp = now_iso()
    state = {
        "schemaVersion": "1.1.0",
        "documentId": document_id,
        "markdownPath": markdown_path,
        "sourcePath": source_path,
        "sourceHash": source_hash,
        "unitKind": unit_kind,
        "totalUnits": unit_count,
        "coverageStatus": "partial",
        "finalizationStatus": "provisional",
        "representationStatus": "pending",
        "outlineRevision": 0,
        "completedUnits": [],
        "failedUnits": [],
        "createdAt": timestamp,
        "updatedAt": timestamp,
    }
    units = [{"unitId": unit_id(unit_kind, index), "index": index, "status": "pending", "contentHash": None, "evidenceIds": []} for index in range(1, unit_count + 1)]
    synthesis = {"schemaVersion": "1.0.0", "documentId": document_id, "documentThesis": None, "majorTopics": [], "relationships": [], "openQuestions": [], "contradictions": [], "outlineRevision": 0}
    representation = {"schemaVersion": "1.0.0", "documentId": document_id, "status": "pending", "decisions": []}
    write_json(workspace / "state.json", state)
    write_json(workspace / "units.json", units)
    write_evidence(workspace / "evidence.jsonl", [])
    write_json(workspace / "synthesis.json", synthesis)
    write_json(workspace / "representation.json", representation)
    return document_id


def _load_workspace(document_id: str, evidence_root: Path = EVIDENCE_ROOT):
    workspace = workspace_path(document_id, evidence_root)
    state = read_json(workspace / "state.json")
    units = read_json(workspace / "units.json")
    evidence = read_evidence(workspace / "evidence.jsonl")
    return workspace, state, units, evidence


def read_representation(workspace: Path) -> dict | None:
    path = workspace / "representation.json"
    return read_json(path) if path.exists() else None


def verify_source_hash(document_id: str, current_hash: str, evidence_root: Path = EVIDENCE_ROOT) -> bool:
    _, state, _, _ = _load_workspace(document_id, evidence_root)
    return state.get("sourceHash") == current_hash


def mark_unit(document_id: str, index: int, status: str, content_hash: str | None = None, evidence_root: Path = EVIDENCE_ROOT) -> None:
    if status not in UNIT_STATUSES:
        raise ValueError(f"unsupported status: {status}")
    workspace, state, units, _ = _load_workspace(document_id, evidence_root)
    target = next((item for item in units if item["index"] == index), None)
    if target is None:
        raise ValueError(f"unit index out of range: {index}")
    target["status"] = status
    if content_hash is not None:
        target["contentHash"] = content_hash
    state["completedUnits"] = sorted(item["index"] for item in units if item["status"] in {"complete", "skipped"})
    state["failedUnits"] = sorted(item["index"] for item in units if item["status"] == "failed")
    state["updatedAt"] = now_iso()
    write_json(workspace / "units.json", units)
    write_json(workspace / "state.json", state)


def add_evidence(document_id: str, index: int, evidence_type: str, importance: str, topic: str, claim: str, source_start: int, source_end: int, section: str | None = None, evidence_root: Path = EVIDENCE_ROOT) -> str:
    if evidence_type not in EVIDENCE_TYPES:
        raise ValueError(f"unsupported evidence type: {evidence_type}")
    if importance not in IMPORTANCE:
        raise ValueError(f"unsupported importance: {importance}")
    if source_start <= 0 or source_end < source_start:
        raise ValueError("invalid source range")
    workspace, state, units, evidence = _load_workspace(document_id, evidence_root)
    target = next((item for item in units if item["index"] == index), None)
    if target is None:
        raise ValueError(f"unit index out of range: {index}")
    evidence_id = f"E{len(evidence) + 1:06d}"
    row = {"id": evidence_id, "unitId": target["unitId"], "type": evidence_type, "importance": importance, "topic": topic, "claim": claim, "sourceLocation": {"type": state["unitKind"], "start": source_start, "end": source_end}, "targetSections": [section] if section else [], "integrated": bool(section)}
    evidence.append(row)
    target["evidenceIds"].append(evidence_id)
    state["updatedAt"] = now_iso()
    write_evidence(workspace / "evidence.jsonl", evidence)
    write_json(workspace / "units.json", units)
    write_json(workspace / "state.json", state)
    return evidence_id


def integrate_evidence(document_id: str, evidence_id: str, section: str, evidence_root: Path = EVIDENCE_ROOT) -> None:
    workspace, state, _, evidence = _load_workspace(document_id, evidence_root)
    row = next((item for item in evidence if item["id"] == evidence_id), None)
    if row is None:
        raise ValueError(f"unknown evidence: {evidence_id}")
    if section not in row["targetSections"]:
        row["targetSections"].append(section)
    row["integrated"] = True
    state["updatedAt"] = now_iso()
    write_evidence(workspace / "evidence.jsonl", evidence)
    write_json(workspace / "state.json", state)


def representation_blockers(state: dict, evidence: list[dict], representation: dict | None) -> list[str]:
    if state.get("schemaVersion") != "1.1.0":
        return []
    if not representation:
        return ["representation decision missing"]
    blockers: list[str] = []
    if representation.get("status") != "complete":
        blockers.append("representation decision not complete")
    covered = {evidence_id for decision in representation.get("decisions", []) for evidence_id in decision.get("evidenceIds", [])}
    critical = {item["id"] for item in evidence if item.get("importance") == "critical"}
    missing = sorted(critical - covered)
    if missing:
        blockers.append("critical evidence has no representation decision: " + ", ".join(missing))
    unresolved_visuals = [decision.get("id", "?") for decision in representation.get("decisions", []) if decision.get("visualRequired") is True and not decision.get("artifact")]
    if unresolved_visuals:
        blockers.append("visual-required decision has no artifact: " + ", ".join(unresolved_visuals))
    return blockers


def finalization_blockers(state: dict, units: list[dict], evidence: list[dict], representation: dict | None = None) -> list[str]:
    blockers: list[str] = []
    incomplete = [item["unitId"] for item in units if item["status"] not in {"complete", "skipped"}]
    if incomplete:
        blockers.append(f"incomplete units: {len(incomplete)}")
    if state.get("failedUnits"):
        blockers.append(f"failed units: {state['failedUnits']}")
    missing_critical = [item["id"] for item in evidence if item.get("importance") == "critical" and not item.get("integrated")]
    if missing_critical:
        blockers.append("critical evidence not integrated: " + ", ".join(missing_critical))
    blockers.extend(representation_blockers(state, evidence, representation))
    return blockers


def finalize(document_id: str, evidence_root: Path = EVIDENCE_ROOT) -> None:
    workspace, state, units, evidence = _load_workspace(document_id, evidence_root)
    representation = read_representation(workspace)
    blockers = finalization_blockers(state, units, evidence, representation)
    if blockers:
        raise RuntimeError("cannot finalize: " + "; ".join(blockers))
    state["coverageStatus"] = "complete"
    state["finalizationStatus"] = "complete"
    state["representationStatus"] = representation.get("status") if representation else "missing"
    state["updatedAt"] = now_iso()
    write_json(workspace / "state.json", state)


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage progressive knowledge processing checkpoints")
    sub = parser.add_subparsers(dest="command", required=True)
    init_p = sub.add_parser("init")
    init_p.add_argument("--markdown-path", required=True); init_p.add_argument("--source-path", required=True); init_p.add_argument("--source-hash", required=True); init_p.add_argument("--unit-kind", choices=sorted(UNIT_KINDS), required=True); init_p.add_argument("--unit-count", type=int, required=True)
    verify_p = sub.add_parser("verify-source"); verify_p.add_argument("--document-id", required=True); verify_p.add_argument("--source-hash", required=True)
    mark_p = sub.add_parser("mark-unit"); mark_p.add_argument("--document-id", required=True); mark_p.add_argument("--index", type=int, required=True); mark_p.add_argument("--status", choices=sorted(UNIT_STATUSES), required=True); mark_p.add_argument("--content-hash")
    ev_p = sub.add_parser("add-evidence"); ev_p.add_argument("--document-id", required=True); ev_p.add_argument("--index", type=int, required=True); ev_p.add_argument("--type", choices=sorted(EVIDENCE_TYPES), required=True); ev_p.add_argument("--importance", choices=sorted(IMPORTANCE), required=True); ev_p.add_argument("--topic", required=True); ev_p.add_argument("--claim", required=True); ev_p.add_argument("--source-start", type=int, required=True); ev_p.add_argument("--source-end", type=int, required=True); ev_p.add_argument("--section")
    int_p = sub.add_parser("integrate"); int_p.add_argument("--document-id", required=True); int_p.add_argument("--evidence-id", required=True); int_p.add_argument("--section", required=True)
    fin_p = sub.add_parser("finalize"); fin_p.add_argument("--document-id", required=True)
    status_p = sub.add_parser("status"); status_p.add_argument("--document-id", required=True)
    args = parser.parse_args()
    if args.command == "init": print(initialize_workspace(args.markdown_path, args.source_path, args.source_hash, args.unit_kind, args.unit_count))
    elif args.command == "verify-source":
        if not verify_source_hash(args.document_id, args.source_hash): raise SystemExit("SOURCE_CHANGED: stored source hash differs from current source")
        print("source hash matches")
    elif args.command == "mark-unit": mark_unit(args.document_id, args.index, args.status, args.content_hash)
    elif args.command == "add-evidence": print(add_evidence(args.document_id, args.index, args.type, args.importance, args.topic, args.claim, args.source_start, args.source_end, args.section))
    elif args.command == "integrate": integrate_evidence(args.document_id, args.evidence_id, args.section)
    elif args.command == "finalize": finalize(args.document_id); print("finalized")
    elif args.command == "status":
        workspace, state, units, evidence = _load_workspace(args.document_id)
        representation = read_representation(workspace)
        print(json.dumps({**state, "evidenceCount": len(evidence), "representationDecisionCount": len((representation or {}).get("decisions", [])), "blockers": finalization_blockers(state, units, evidence, representation)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
