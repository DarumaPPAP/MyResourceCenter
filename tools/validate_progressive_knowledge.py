from __future__ import annotations

import json
import re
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


def _validate_progressive_units(workspace: Path, units: list[dict], evidence: list[dict]) -> list[str]:
    errors: list[str] = []
    indexes = [item.get("index") for item in units if isinstance(item, dict)]
    if len(indexes) != len(units) or any(not isinstance(index, int) or index <= 0 for index in indexes):
        errors.append(f"{workspace.name}: invalid unit index")
    if len(indexes) != len(set(indexes)):
        errors.append(f"{workspace.name}: duplicate unit index")

    unit_ids: set[str] = set()
    for item in units:
        if not isinstance(item, dict):
            errors.append(f"{workspace.name}: unit entry must be object")
            continue
        unit_id = item.get("unitId")
        if not isinstance(unit_id, str) or not unit_id:
            errors.append(f"{workspace.name}: invalid unitId")
            continue
        unit_ids.add(unit_id)
        if item.get("status") not in UNIT_STATUSES:
            errors.append(f"{workspace.name}: invalid unit status: {unit_id}")

    seen: set[str] = set()
    for item in evidence:
        evidence_id = item.get("id")
        if not isinstance(evidence_id, str) or not evidence_id:
            errors.append(f"{workspace.name}: progressive evidence id required")
            continue
        if evidence_id in seen:
            errors.append(f"{workspace.name}: duplicate evidence id: {evidence_id}")
        seen.add(evidence_id)
        if item.get("unitId") not in unit_ids:
            errors.append(f"{workspace.name}: evidence references unknown unit: {evidence_id}")
        if item.get("type") not in EVIDENCE_TYPES:
            errors.append(f"{workspace.name}: invalid evidence type: {evidence_id}")
        if item.get("importance") not in IMPORTANCE:
            errors.append(f"{workspace.name}: invalid evidence importance: {evidence_id}")
        if item.get("integrated") and not item.get("targetSections"):
            errors.append(f"{workspace.name}: integrated evidence has no target section: {evidence_id}")
    return errors


def _validate_list_schema(workspace: Path, state: dict, units: list[dict], evidence: list[dict], representation: dict | None) -> list[str]:
    errors = _validate_progressive_units(workspace, units, evidence)
    source_faithful = bool(state.get("sourceFaithfulStatus")) or str(state.get("coverageStatus", "")).startswith("source-faithful")

    if source_faithful:
        total_units = state.get("totalUnits")
        counts = [
            state.get("normalized", 0),
            state.get("mergedWithAdjacent", 0),
            state.get("visualPreserved", 0),
            state.get("omittedWithReason", 0),
            state.get("unreadable", 0),
        ]
        if isinstance(total_units, int) and all(isinstance(value, int) for value in counts) and sum(counts) != total_units:
            errors.append(f"{workspace.name}: preservation counts do not cover totalUnits")
        if state.get("finalizationStatus") == "complete" and not all(item.get("status") in {"complete", "skipped"} for item in units):
            errors.append(f"{workspace.name}: finalized source-faithful workspace has incomplete section units")
        return errors

    if state.get("schemaVersion") == "1.1.0" and representation is None:
        errors.append(f"{workspace.name}: schema 1.1 requires representation.json")
    if state.get("unitKind") not in UNIT_KINDS:
        errors.append(f"{workspace.name}: invalid unitKind")
    if state.get("totalUnits") != len(units):
        errors.append(f"{workspace.name}: totalUnits mismatch")
    if state.get("coverageStatus") == "complete" or state.get("finalizationStatus") == "complete":
        blockers = finalization_blockers(state, units, evidence, representation)
        if blockers:
            errors.extend(f"{workspace.name}: {blocker}" for blocker in blockers)
        if state.get("coverageStatus") != "complete" or state.get("finalizationStatus") != "complete":
            errors.append(f"{workspace.name}: complete coverage/finalization state must agree")
    return errors


def _parse_source_locator(value: object) -> list[int]:
    if not isinstance(value, str):
        return []
    numbers: set[int] = set()
    for start_s, end_s in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", value):
        start = int(start_s)
        end = int(end_s) if end_s else start
        if start > 0 and end >= start and end - start <= 10000:
            numbers.update(range(start, end + 1))
    return sorted(numbers)


def _source_units_from_legacy_fields(item: dict) -> list[int]:
    """Read source locators emitted by the pre-1.1 evidence workspaces.

    The canonical progressive schema uses ``sourceUnits``.  Older workspaces
    use page/slide arrays or a human-readable ``sourceLocation`` string, so
    validation must understand those representations while they remain in the
    repository and the canonical index is rebuilt from them.
    """
    for key in ("sourcePages", "pages"):
        value = item.get(key)
        if isinstance(value, list):
            units = [unit for unit in value if isinstance(unit, int) and unit > 0]
            if units:
                return sorted(set(units))
        elif isinstance(value, int) and value > 0:
            return [value]
        elif isinstance(value, str):
            units = _parse_source_locator(value)
            if units:
                return units

    location = item.get("sourceLocation")
    if isinstance(location, dict):
        start = location.get("start")
        end = location.get("end")
        if isinstance(start, int) and isinstance(end, int) and start > 0 and end >= start:
            return list(range(start, end + 1))
    elif isinstance(location, str):
        units = _parse_source_locator(location)
        if units:
            return units

    return _parse_source_locator(item.get("source"))


def _validate_fact_evidence(workspace: Path, evidence: list[dict], max_unit: int | None) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(evidence, 1):
        if not isinstance(item, dict):
            errors.append(f"{workspace.name}: evidence row {index} must be object")
            continue
        evidence_id = item.get("id")
        if evidence_id is not None:
            if not isinstance(evidence_id, str) or not evidence_id:
                errors.append(f"{workspace.name}: evidence row {index} has invalid id")
            elif evidence_id in seen_ids:
                errors.append(f"{workspace.name}: duplicate evidence id: {evidence_id}")
            else:
                seen_ids.add(evidence_id)

        kind = item.get("kind", item.get("type"))
        if not str(kind or "").strip() and ("fact" in item or "claim" in item):
            kind = "fact"
        fact = item.get("fact", item.get("claim"))
        if not str(kind or "").strip():
            errors.append(f"{workspace.name}: evidence row {index} kind/type required")
        if not str(fact or "").strip():
            errors.append(f"{workspace.name}: evidence row {index} fact/claim required")

        source_units = item.get("sourceUnits")
        if not isinstance(source_units, list):
            source_units = _source_units_from_legacy_fields(item)
        if not source_units:
            errors.append(f"{workspace.name}: evidence row {index} source locator required")
        elif any(not isinstance(unit, int) or unit <= 0 or (max_unit is not None and unit > max_unit) for unit in source_units):
            errors.append(f"{workspace.name}: evidence row {index} references invalid source unit")
    return errors


def _expand_page_spec(value: object) -> set[int]:
    if isinstance(value, int):
        return {value} if value > 0 else set()
    if not isinstance(value, str):
        return set()
    pages: set[int] = set()
    for token in value.split(","):
        token = token.strip()
        if not token:
            continue
        match = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", token)
        if not match:
            continue
        start = int(match.group(1)); end = int(match.group(2) or start)
        if start > 0 and end >= start:
            pages.update(range(start, end + 1))
    return pages


def _validate_ranges(workspace: Path, units_payload: dict) -> tuple[list[str], int | None]:
    errors: list[str] = []
    ranges = units_payload.get("ranges")
    if not isinstance(ranges, list) or not ranges:
        return [f"{workspace.name}: ranges must be a non-empty array"], None

    covered: set[int] = set()
    for index, item in enumerate(ranges, 1):
        if isinstance(item, list) and len(item) >= 3:
            start, end, state = item[0], item[1], item[2]
            if not isinstance(start, int) or not isinstance(end, int) or start <= 0 or end < start:
                errors.append(f"{workspace.name}: invalid range row {index}")
                continue
            pages = set(range(start, end + 1))
        elif isinstance(item, dict):
            state = item.get("state")
            pages = _expand_page_spec(item.get("pages"))
            if not pages:
                errors.append(f"{workspace.name}: invalid page spec at range row {index}")
                continue
        else:
            errors.append(f"{workspace.name}: unsupported range row {index}")
            continue
        if state not in PRESERVATION_STATES:
            errors.append(f"{workspace.name}: invalid preservation state at range row {index}: {state!r}")
        overlap = covered & pages
        if overlap:
            errors.append(f"{workspace.name}: overlapping source ranges: {sorted(overlap)[:5]}")
        covered.update(pages)

    declared = units_payload.get("sourceUnits")
    max_unit = declared if isinstance(declared, int) and declared > 0 else (max(covered) if covered else None)
    if max_unit is not None and covered != set(range(1, max_unit + 1)):
        missing = sorted(set(range(1, max_unit + 1)) - covered)
        extra = sorted(covered - set(range(1, max_unit + 1)))
        if missing:
            errors.append(f"{workspace.name}: source ranges have gaps: {missing[:10]}")
        if extra:
            errors.append(f"{workspace.name}: source ranges exceed sourceUnits: {extra[:10]}")
    return errors, max_unit


def _validate_dict_schema(workspace: Path, state: dict, units_payload: dict, evidence: list[dict]) -> list[str]:
    errors: list[str] = []
    source = state.get("source") if isinstance(state.get("source"), dict) else {}
    if source:
        if not str(source.get("fileName") or "").strip():
            errors.append(f"{workspace.name}: source.fileName required")
        if not str(source.get("driveFileId") or "").strip():
            errors.append(f"{workspace.name}: source.driveFileId required")
    if units_payload.get("documentId") not in (None, workspace.name):
        errors.append(f"{workspace.name}: units documentId mismatch")

    units = units_payload.get("units")
    if isinstance(units, list):
        indexes: list[int] = []
        for item in units:
            if not isinstance(item, dict):
                errors.append(f"{workspace.name}: unit entry must be object"); continue
            index = item.get("unit", item.get("index"))
            if not isinstance(index, int) or index <= 0:
                errors.append(f"{workspace.name}: invalid source unit index: {index!r}"); continue
            indexes.append(index)
            preservation = item.get("state", item.get("preservationState"))
            if preservation not in PRESERVATION_STATES:
                errors.append(f"{workspace.name}: invalid preservation state at unit {index}: {preservation!r}")
        if len(indexes) != len(set(indexes)):
            errors.append(f"{workspace.name}: duplicate source unit index")
        max_unit = max(indexes) if indexes else None
        coverage = state.get("coverage") if isinstance(state.get("coverage"), dict) else {}
        declared_units = coverage.get("sourceUnits")
        accounted_units = coverage.get("accountedUnits")
        if isinstance(declared_units, int) and declared_units != len(units):
            errors.append(f"{workspace.name}: coverage.sourceUnits mismatch")
        if coverage.get("coverageStatus") == "complete" and isinstance(accounted_units, int) and accounted_units != len(units):
            errors.append(f"{workspace.name}: complete coverage accountedUnits mismatch")
        errors.extend(_validate_fact_evidence(workspace, evidence, max_unit))
        return errors

    if isinstance(units_payload.get("ranges"), list):
        range_errors, max_unit = _validate_ranges(workspace, units_payload)
        errors.extend(range_errors)
        errors.extend(_validate_fact_evidence(workspace, evidence, max_unit))
        return errors

    source_units = units_payload.get("sourceUnits")
    accounted_units = units_payload.get("accountedUnits")
    states = units_payload.get("states")
    if not isinstance(source_units, int) or source_units <= 0:
        errors.append(f"{workspace.name}: summarized units sourceUnits must be positive integer")
        return errors
    if not isinstance(accounted_units, int) or accounted_units < 0 or accounted_units > source_units:
        errors.append(f"{workspace.name}: invalid summarized accountedUnits")
    if isinstance(states, dict):
        unknown = set(states) - PRESERVATION_STATES
        if unknown:
            errors.append(f"{workspace.name}: unknown preservation states: {sorted(unknown)}")
        if all(isinstance(value, int) for value in states.values()) and isinstance(accounted_units, int) and sum(states.values()) != accounted_units:
            errors.append(f"{workspace.name}: summarized preservation counts mismatch accountedUnits")
    errors.extend(_validate_fact_evidence(workspace, evidence, source_units))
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
        errors.extend(_validate_list_schema(workspace, state, units_payload, evidence, representation))
    elif isinstance(units_payload, dict):
        errors.extend(_validate_dict_schema(workspace, state, units_payload, evidence))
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
    print(f"OK: evidence workspaces={count} (progressive + source-faithful + summarized/range schemas)")


if __name__ == "__main__":
    main()
