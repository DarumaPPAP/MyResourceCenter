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
    read_representation,
)

PRESERVATION_STATES = {
    "normalized",
    "merged-with-adjacent",
    "visual-preserved",
    "omitted-with-reason",
    "unreadable",
}


def _validate_progressive_schema(workspace: Path, state: dict, units: list[dict], evidence: list[dict], synthesis: dict, representation: dict | None) -> list[str]:
    errors: list[str] = []
    if state.get("schemaVersion") == "1.1.0" and representation is None:
        errors.append(f"{workspace.name}: schema 1.1 requires representation.json")
    if state.get("unitKind") not in UNIT_KINDS:
        errors.append(f"{workspace.name}: invalid unitKind")
    if state.get("totalUnits") != len(units):
        errors.append(f"{workspace.name}: totalUnits mismatch")

    indexes = [item.get("index") for item in units]
    if any(not isinstance(index, int) or index <= 0 for index in indexes):
        errors.append(f"{workspace.name}: invalid unit index")
    if len(indexes) != len(set(indexes)):
        errors.append(f"{workspace.name}: duplicate unit index")

    unit_ids: set[str] = set()
    for item in units:
        unit_id = item.get("unitId")
        if not isinstance(unit_id, str) or not unit_id:
            errors.append(f"{workspace.name}: invalid unitId")
            continue
        unit_ids.add(unit_id)
        if item.get("status") not in UNIT_STATUSES:
            errors.append(f"{workspace.name}: invalid unit status: {unit_id}")

    evidence_ids: set[str] = set()
    for item in evidence:
        evidence_id = item.get("id")
        if not isinstance(evidence_id, str) or not evidence_id:
            errors.append(f"{workspace.name}: evidence id required")
            continue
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
        blockers = finalization_blockers(state, units, evidence, representation)
        if blockers:
            errors.extend(f"{workspace.name}: {blocker}" for blocker in blockers)
        if state.get("coverageStatus") != "complete" or state.get("finalizationStatus") != "complete":
            errors.append(f"{workspace.name}: complete coverage/finalization state must agree")
    return errors


def _validate_source_faithful_schema(workspace: Path, state: dict, units_payload: dict, evidence: list[dict], synthesis: dict) -> list[str]:
    errors: list[str] = []
    units = units_payload.get("units")
    if not isinstance(units, list):
        return [f"{workspace.name}: units.json.units must be an array"]

    source = state.get("source") if isinstance(state.get("source"), dict) else {}
    if not str(source.get("fileName") or "").strip():
        errors.append(f"{workspace.name}: source.fileName required")
    if not str(source.get("driveFileId") or "").strip():
        errors.append(f"{workspace.name}: source.driveFileId required")

    if units_payload.get("documentId") not in (None, workspace.name):
        errors.append(f"{workspace.name}: units documentId mismatch")

    indexes: list[int] = []
    for item in units:
        if not isinstance(item, dict):
            errors.append(f"{workspace.name}: unit entry must be object")
            continue
        index = item.get("unit", item.get("index"))
        if not isinstance(index, int) or index <= 0:
            errors.append(f"{workspace.name}: invalid source unit index: {index!r}")
            continue
        indexes.append(index)
        preservation = item.get("state", item.get("preservationState"))
        if preservation not in PRESERVATION_STATES:
            errors.append(f"{workspace.name}: invalid preservation state at unit {index}: {preservation!r}")
    if len(indexes) != len(set(indexes)):
        errors.append(f"{workspace.name}: duplicate source unit index")

    coverage = state.get("coverage") if isinstance(state.get("coverage"), dict) else {}
    declared_units = coverage.get("sourceUnits")
    accounted_units = coverage.get("accountedUnits")
    if isinstance(declared_units, int) and declared_units != len(units):
        errors.append(f"{workspace.name}: coverage.sourceUnits mismatch")
    if coverage.get("coverageStatus") == "complete" and isinstance(accounted_units, int) and accounted_units != len(units):
        errors.append(f"{workspace.name}: complete coverage accountedUnits mismatch")

    valid_indexes = set(indexes)
    evidence_ids: set[str] = set()
    for item in evidence:
        evidence_id = item.get("id")
        if not isinstance(evidence_id, str) or not evidence_id:
            errors.append(f"{workspace.name}: evidence id required")
            continue
        if evidence_id in evidence_ids:
            errors.append(f"{workspace.name}: duplicate evidence id: {evidence_id}")
        evidence_ids.add(evidence_id)
        if not str(item.get("kind") or "").strip():
            errors.append(f"{workspace.name}: {evidence_id} kind required")
        if not str(item.get("fact") or "").strip():
            errors.append(f"{workspace.name}: {evidence_id} fact required")
        source_units = item.get("sourceUnits")
        if not isinstance(source_units, list) or not source_units:
            errors.append(f"{workspace.name}: {evidence_id} sourceUnits required")
        elif any(not isinstance(unit, int) or unit not in valid_indexes for unit in source_units):
            errors.append(f"{workspace.name}: {evidence_id} references unknown source unit")

    return errors


def validate_workspace(workspace: Path) -> list[str]:
    errors: list[str] = []
    for name in ["state.json", "units.json", "evidence.jsonl", "synthesis.json"]:
        if not (workspace / name).exists():
            errors.append(f"{workspace.name}: missing {name}")
    if errors:
        return errors

    try:
        state = read_json(workspace / "state.json")
        units_payload = read_json(workspace / "units.json")
        evidence = read_evidence(workspace / "evidence.jsonl")
        synthesis = read_json(workspace / "synthesis.json")
        representation = read_representation(workspace)
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        return [f"{workspace.name}: invalid JSON: {exc}"]

    if state.get("documentId") != workspace.name:
        errors.append(f"{workspace.name}: state documentId mismatch")
    if synthesis.get("documentId") != workspace.name:
        errors.append(f"{workspace.name}: synthesis documentId mismatch")

    if isinstance(units_payload, list):
        errors.extend(_validate_progressive_schema(workspace, state, units_payload, evidence, synthesis, representation))
    elif isinstance(units_payload, dict):
        errors.extend(_validate_source_faithful_schema(workspace, state, units_payload, evidence, synthesis))
    else:
        errors.append(f"{workspace.name}: unsupported units.json shape")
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
    print(f"OK: evidence workspaces={count} (progressive + source-faithful schemas)")


if __name__ == "__main__":
    main()
