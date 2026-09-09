from __future__ import annotations

"""Validate the retrieval gold set before it can gate a revision."""

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_KINDS = {
    "exact_term",
    "semantic",
    "cross_document",
    "negative",
    "ambiguous",
    "permission",
    "freshness",
}
EXPECTED_STATUSES = {"success", "empty", "partial", "stale", "blocked", "unavailable"}
EXPECTED_DOCUMENT_MODES = {"any", "all"}


def _string_list(value: Any, field: str, case_id: str, errors: list[str]) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        errors.append(f"{case_id}: {field} must be a non-empty-string array")
        return []
    if len(set(value)) != len(value):
        errors.append(f"{case_id}: {field} must not contain duplicates")
    return [item.strip() for item in value]


def validate(path: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"unable to read evaluation file: {error}"], {}

    if not isinstance(payload, dict) or payload.get("schemaVersion") != "1.0.0":
        errors.append("schemaVersion must be 1.0.0")
    cases = payload.get("cases") if isinstance(payload, dict) else None
    if not isinstance(cases, list) or not cases:
        errors.append("cases must be a non-empty array")
        return errors, {"cases": 0, "kinds": []}

    ids: set[str] = set()
    kinds: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            errors.append(f"case[{index}] must be an object")
            continue
        case_id = str(case.get("id") or "").strip()
        kind = str(case.get("kind") or "").strip()
        if not case_id:
            errors.append(f"case[{index}] id is required")
            case_id = f"case[{index}]"
        elif case_id in ids:
            errors.append(f"duplicate case id: {case_id}")
        ids.add(case_id)
        if not kind:
            errors.append(f"{case_id}: kind is required")
        kinds.add(kind)
        if not str(case.get("query") or "").strip():
            errors.append(f"{case_id}: query is required")

        top_k = case.get("topK", 5)
        if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
            errors.append(f"{case_id}: topK must be an integer between 1 and 20")

        expected_documents = _string_list(case.get("expectedDocuments", []), "expectedDocuments", case_id, errors)
        forbidden_documents = _string_list(case.get("forbiddenDocuments", []), "forbiddenDocuments", case_id, errors)
        _string_list(case.get("expectedSourceUnits", []), "expectedSourceUnits", case_id, errors)
        expected_revisions = _string_list(case.get("expectedSourceRevisions", []), "expectedSourceRevisions", case_id, errors)

        mode = str(case.get("expectedDocumentsMode") or "any")
        if mode not in EXPECTED_DOCUMENT_MODES:
            errors.append(f"{case_id}: expectedDocumentsMode must be any or all")
        if kind in {"cross_document", "ambiguous"}:
            if len(expected_documents) < 2:
                errors.append(f"{case_id}: {kind} requires at least two expectedDocuments")
            if mode != "all":
                errors.append(f"{case_id}: {kind} must use expectedDocumentsMode=all")
        if kind in {"exact_term", "semantic", "cross_document", "ambiguous", "freshness"} and not expected_documents:
            errors.append(f"{case_id}: {kind} requires expectedDocuments")
        if kind in {"negative", "permission"} and expected_documents:
            errors.append(f"{case_id}: {kind} must not declare expectedDocuments")
        if kind == "freshness" and not expected_revisions:
            errors.append(f"{case_id}: freshness requires expectedSourceRevisions")
        if kind == "permission":
            if str(case.get("expectedStatus") or "") != "blocked":
                errors.append(f"{case_id}: permission requires expectedStatus=blocked")
            scopes = _string_list(case.get("allowedScopes", []), "allowedScopes", case_id, errors)
            if "knowledge:read" in scopes:
                errors.append(f"{case_id}: permission case must use a scope without knowledge:read")
            if not forbidden_documents:
                errors.append(f"{case_id}: permission requires forbiddenDocuments")

        expected_status = case.get("expectedStatus")
        if expected_status is not None and str(expected_status) not in EXPECTED_STATUSES:
            errors.append(f"{case_id}: expectedStatus is not supported")
        answerable = case.get("answerable")
        if answerable is not None and not isinstance(answerable, bool):
            errors.append(f"{case_id}: answerable must be boolean")

    missing = sorted(REQUIRED_KINDS - kinds)
    if missing:
        errors.append("missing required evaluation kinds: " + ", ".join(missing))
    return errors, {"cases": len(cases), "kinds": sorted(kinds), "required_kinds": sorted(REQUIRED_KINDS)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the Knowledge retrieval gold set")
    parser.add_argument("--cases", type=Path, default=ROOT / "catalog/knowledge-evaluation.json")
    args = parser.parse_args()
    errors, summary = validate(args.cases)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(json.dumps({"status": "passed", **summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
