from __future__ import annotations

import json
import sys
from pathlib import Path

from knowledge_processing_state import (
    EVIDENCE_ROOT,
    EVIDENCE_TYPES,
    IMPORTANCE,
    UNIT_KINDS,
    UNIT_STATUSES,
    finalization_blockers,
    read_evidence,
    read_json,
)


def validate_workspace(workspace: Path) -> list[str]:
    errors: list[str] = []
    required = ["state.json", "units.json", "evidence.jsonl", "synthesis.json"]
    for name in required:
        if not (workspace / name).exists():
            errors.append(f"{workspace.name}: missing {name}")
    if errors:
        return errors

    try:
        state = read_json(workspace / "state.json")
        units = read_json(workspace / "units.json")
        evidence = read_evidence(workspace / "evidence.jsonl")
        synthesis = read_json(workspace / "synthesis.json")
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        return [f"{workspace.name}: invalid JSON: {exc}"]

    if state.get("documentId") != workspace.name:
        errors.append(f"{workspace.name}: documentId mismatch")
    if state.get("unitKind") not in UNIT_KINDS:
        errors.append(f"{workspace.name}: invalid unitKind")
    if state.get("totalUnits") != len(units):
        errors.append(f"{workspace.name}: totalUnits mismatch")
    if synthesis.get("documentId") != workspace.name:
        errors.append(f"{workspace.name}: synthesis documentId mismatch")

    indexes = [item.get("index") for item in units]
    if len(indexes) != len(set(indexes)):
        errors.append(f"{workspace.name}: duplicate unit index")

    unit_ids = set()
    for item in units:
        unit_id = item.get("unitId")
        if not isinstance(unit_id, str) or not unit_id:
            errors.append(f"{workspace.name}: invalid unitId")
            continue
        unit_ids.add(unit_id)
        if item.get("status") not in UNIT_STATUSES:
            errors.append(f"{workspace.name}: invalid unit status: {unit_id}")

    evidence_ids = set()
    for item in evidence:
        evidence_id = item.get("id")
        if evidence_id in evidence_ids:
            errors.append(f"{workspace.name}: duplicate evidence id: {evidence_id}")
        evidence_ids.add(evidence_id)
        if item.get("unitId") not in unit_ids:
            errors.append(f"{workspace.name}: evidence references unknown unit: {evidence_id}")
        if item.get("type") not in EVIDENCE_TYPES:
            errors.append(f"{workspace.name}: invalid evidence type: {evidence_id}")
        if item.get("importance") not in IMPORTANCE:
            errors.append(f"{workspace.name}: invalid evidence importance: {evidence_id}")
        if item.get("integrated") and not item.get("targetSections"):
            errors.append(f"{workspace.name}: integrated evidence has no target section: {evidence_id}")

    if state.get("coverageStatus") == "complete" or state.get("finalizationStatus") == "complete":
        blockers = finalization_blockers(state, units, evidence)
        if blockers:
            errors.extend(f"{workspace.name}: {blocker}" for blocker in blockers)
        if state.get("coverageStatus") != "complete" or state.get("finalizationStatus") != "complete":
            errors.append(f"{workspace.name}: complete coverage/finalization state must agree")

    return errors


def validate_all(root: Path = EVIDENCE_ROOT) -> list[str]:
    if not root.exists():
        return []
    errors: list[str] = []
    for workspace in sorted(path for path in root.iterdir() if path.is_dir()):
        errors.extend(validate_workspace(workspace))
    return errors


def main() -> None:
    errors = validate_all()
    if errors:
        print("FAILED")
        for error in errors:
            print("-", error)
        sys.exit(1)
    count = len([path for path in EVIDENCE_ROOT.iterdir() if path.is_dir()]) if EVIDENCE_ROOT.exists() else 0
    print(f"OK: progressive knowledge workspaces={count}")


if __name__ == "__main__":
    main()
