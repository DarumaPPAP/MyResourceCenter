#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
from knowledge_index import stable_document_id  # noqa: E402

BACKLOGS = (
    ROOT / "catalog" / "rebuild-backlog-legacy.json",
    ROOT / "catalog" / "rebuild-backlog-cedec2026.json",
)
EVIDENCE_ROOT = ROOT / "sources" / "evidence"
V2_MARKER = "<!-- KNOWLEDGE_ENHANCED_V2 -->"
FIGURE_MARKER = "knowledge-figure-design generation: full-redesign-v2"
SOURCE_SCOPE_RE = re.compile(r"source_scope:\s*\S+", re.IGNORECASE)
COVERAGE_RE = re.compile(r"coverage_status:\s*\S+", re.IGNORECASE)
OVERVIEW_RE = re.compile(r"^##\s+この資料で分かること\s*$", re.MULTILINE)
BOUNDARY_RE = re.compile(r"^##\s+情報境界\s*$", re.MULTILINE)


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_evidence(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_backlog() -> list[dict]:
    rows: list[dict] = []
    for path in BACKLOGS:
        rows.extend(load_json(path))
    return rows


def workspace_for(markdown_path: str) -> Path:
    return EVIDENCE_ROOT / stable_document_id({"path": markdown_path})


def validate_document(row: dict) -> list[str]:
    errors: list[str] = []
    markdown_path = ROOT / row["path"]
    if not markdown_path.exists():
        return [f'{row["path"]}: missing Markdown']

    text = markdown_path.read_text(encoding="utf-8")
    if V2_MARKER not in text:
        errors.append(f'{row["path"]}: missing KNOWLEDGE_ENHANCED_V2 marker')
    if not SOURCE_SCOPE_RE.search(text):
        errors.append(f'{row["path"]}: missing source_scope metadata')
    if not COVERAGE_RE.search(text):
        errors.append(f'{row["path"]}: missing coverage_status metadata')
    if not OVERVIEW_RE.search(text):
        errors.append(f'{row["path"]}: missing overview section')
    if not BOUNDARY_RE.search(text):
        errors.append(f'{row["path"]}: missing information boundary section')

    workspace = workspace_for(row["path"])
    state_path = workspace / "state.json"
    rep_path = workspace / "representation.json"
    evidence_path = workspace / "evidence.jsonl"
    if not state_path.exists():
        return errors + [f'{row["path"]}: missing evidence workspace state.json']
    if not rep_path.exists():
        return errors + [f'{row["path"]}: missing representation.json']

    state = load_json(state_path)
    representation = load_json(rep_path)
    evidence = read_evidence(evidence_path)

    if state.get("schemaVersion") != "1.1.0":
        errors.append(f'{row["path"]}: state schemaVersion must be 1.1.0')
    if state.get("markdownPath") != row["path"]:
        errors.append(f'{row["path"]}: workspace markdownPath mismatch')
    if state.get("failedUnits"):
        errors.append(f'{row["path"]}: failedUnits is not empty')
    if state.get("coverageStatus") != "complete":
        errors.append(f'{row["path"]}: coverageStatus != complete')
    if state.get("finalizationStatus") != "complete":
        errors.append(f'{row["path"]}: finalizationStatus != complete')
    if state.get("representationStatus") != "complete":
        errors.append(f'{row["path"]}: representationStatus != complete')
    if representation.get("status") != "complete":
        errors.append(f'{row["path"]}: representation status != complete')

    critical = {e.get("id") for e in evidence if e.get("importance") == "critical"}
    integrated = {e.get("id") for e in evidence if e.get("integrated") is True}
    represented = {evidence_id for decision in representation.get("decisions", []) for evidence_id in decision.get("evidenceIds", [])}
    missing_integrated = sorted(x for x in critical if x not in integrated)
    missing_represented = sorted(x for x in critical if x not in represented)
    if missing_integrated:
        errors.append(f'{row["path"]}: critical evidence not integrated: {", ".join(missing_integrated)}')
    if missing_represented:
        errors.append(f'{row["path"]}: critical evidence has no representation: {", ".join(missing_represented)}')

    for decision in representation.get("decisions", []):
        if decision.get("visualRequired") is not True:
            continue
        artifact = decision.get("artifact")
        if not artifact:
            errors.append(f'{row["path"]}: {decision.get("id", "?")} visualRequired without artifact')
            continue
        artifact_path = ROOT / artifact
        if not artifact_path.exists():
            errors.append(f'{row["path"]}: missing visual artifact: {artifact}')
        elif artifact_path.suffix.lower() == ".svg" and FIGURE_MARKER not in artifact_path.read_text(encoding="utf-8"):
            errors.append(f'{row["path"]}: SVG missing full-redesign-v2 marker: {artifact}')
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Check Knowledge Rebuild V2 completion contract.")
    parser.add_argument("--mode", choices=("current", "final"), default="final")
    args = parser.parse_args()

    backlog = load_backlog()
    paths = [row["path"] for row in backlog]
    errors: list[str] = []
    if len(backlog) != 82:
        errors.append(f"backlog count must be 82, got {len(backlog)}")
    if len(set(paths)) != len(paths):
        errors.append("backlog contains duplicate Markdown paths")

    catalog = load_json(ROOT / "catalog" / "documents.json")
    catalog_by_path = {row["path"]: row for row in catalog}
    if args.mode == "current":
        targets = [row for row in backlog if row["path"] in catalog_by_path]
    else:
        targets = backlog
        missing_catalog = sorted(set(paths) - set(catalog_by_path))
        extra_catalog = sorted(set(catalog_by_path) - set(paths))
        if missing_catalog:
            errors.append(f"catalog missing {len(missing_catalog)} backlog documents")
        if extra_catalog:
            errors.append(f"catalog contains {len(extra_catalog)} non-backlog documents")

    for row in targets:
        errors.extend(validate_document(row))

    if errors:
        print("FAILED: Knowledge Rebuild V2 contract")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print(f"OK: mode={args.mode}, validated={len(targets)}, backlog={len(backlog)}, catalog={len(catalog)}")


if __name__ == "__main__":
    main()
