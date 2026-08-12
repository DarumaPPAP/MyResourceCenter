from __future__ import annotations

import re
import sys
from pathlib import Path

from knowledge_index import ROOT
from knowledge_processing_state import EVIDENCE_ROOT, read_evidence, read_json

REPRESENTATIONS = {"prose", "table", "code", "original-figure", "reconstructed-diagram", "chart", "mixed"}
VISUAL_REPRESENTATIONS = {"original-figure", "reconstructed-diagram", "chart"}
IMPORTANCE = {"critical", "important", "supporting", "reference"}
EVIDENCE_ID_RE = re.compile(r"^E\d{6}$")
SVG_MARKER = "knowledge-figure-design generation: full-redesign-v2"


def validate_workspace(workspace: Path) -> list[str]:
    errors: list[str] = []
    state_path = workspace / "state.json"
    rep_path = workspace / "representation.json"
    evidence_path = workspace / "evidence.jsonl"
    if not state_path.exists(): return errors
    state = read_json(state_path)
    if state.get("schemaVersion") != "1.1.0": return errors
    if not rep_path.exists(): return [f"{workspace.name}: missing representation.json"]
    representation = read_json(rep_path)
    evidence = read_evidence(evidence_path)
    evidence_ids = {item.get("id") for item in evidence}
    if representation.get("schemaVersion") != "1.0.0": errors.append(f"{workspace.name}: representation schemaVersion must be 1.0.0")
    if representation.get("documentId") != workspace.name: errors.append(f"{workspace.name}: representation documentId mismatch")
    if representation.get("status") not in {"pending", "complete", "blocked"}: errors.append(f"{workspace.name}: invalid representation status")
    seen: set[str] = set(); covered: set[str] = set()
    for decision in representation.get("decisions", []):
        decision_id = decision.get("id")
        if not isinstance(decision_id, str) or not decision_id:
            errors.append(f"{workspace.name}: representation decision missing id"); continue
        if decision_id in seen: errors.append(f"{workspace.name}: duplicate representation decision: {decision_id}")
        seen.add(decision_id)
        if decision.get("importance") not in IMPORTANCE: errors.append(f"{decision_id}: invalid importance")
        if not str(decision.get("topic", "")).strip(): errors.append(f"{decision_id}: topic is required")
        if not str(decision.get("informationShape", "")).strip(): errors.append(f"{decision_id}: informationShape is required")
        if not str(decision.get("reason", "")).strip(): errors.append(f"{decision_id}: reason is required")
        evidence_refs = decision.get("evidenceIds", [])
        if not isinstance(evidence_refs, list) or not evidence_refs: errors.append(f"{decision_id}: evidenceIds must be non-empty")
        for evidence_id in evidence_refs:
            if not isinstance(evidence_id, str) or not EVIDENCE_ID_RE.fullmatch(evidence_id): errors.append(f"{decision_id}: invalid evidence id: {evidence_id!r}")
            elif evidence_id not in evidence_ids: errors.append(f"{decision_id}: unknown evidence id: {evidence_id}")
            else: covered.add(evidence_id)
        best = decision.get("bestRepresentation")
        if best not in REPRESENTATIONS: errors.append(f"{decision_id}: invalid bestRepresentation: {best!r}")
        scores = decision.get("candidateScores")
        if not isinstance(scores, dict) or len(scores) < 2: errors.append(f"{decision_id}: candidateScores must compare at least two representations")
        else:
            for key, value in scores.items():
                if key not in REPRESENTATIONS: errors.append(f"{decision_id}: unknown candidate representation: {key}")
                if not isinstance(value, int) or not 1 <= value <= 5: errors.append(f"{decision_id}: candidate score must be 1..5: {key}={value!r}")
        visual_required = decision.get("visualRequired")
        if not isinstance(visual_required, bool): errors.append(f"{decision_id}: visualRequired must be boolean"); continue
        artifact = decision.get("artifact")
        if visual_required:
            if best not in VISUAL_REPRESENTATIONS and best != "mixed": errors.append(f"{decision_id}: visualRequired conflicts with {best}")
            if not isinstance(artifact, str) or not artifact: errors.append(f"{decision_id}: visualRequired decision has no artifact")
            else:
                artifact_path = ROOT / artifact
                if not artifact_path.exists(): errors.append(f"{decision_id}: missing artifact: {artifact}")
                elif artifact_path.suffix.lower() == ".svg" and SVG_MARKER not in artifact_path.read_text(encoding="utf-8"): errors.append(f"{decision_id}: SVG missing generation marker: {artifact}")
        elif artifact: errors.append(f"{decision_id}: non-visual decision should not declare artifact")
    critical = {item["id"] for item in evidence if item.get("importance") == "critical"}
    missing_critical = sorted(critical - covered)
    if representation.get("status") == "complete" and missing_critical: errors.append(f"{workspace.name}: critical evidence without representation decision: " + ", ".join(missing_critical))
    if state.get("finalizationStatus") == "complete" and representation.get("status") != "complete": errors.append(f"{workspace.name}: finalized workspace requires complete representation")
    markdown_path = state.get("markdownPath")
    if representation.get("status") == "complete" and isinstance(markdown_path, str):
        md_path = ROOT / markdown_path
        if md_path.exists():
            md = md_path.read_text(encoding="utf-8")
            for decision in representation.get("decisions", []):
                if not decision.get("visualRequired"): continue
                artifact = decision.get("artifact")
                if not artifact: continue
                rel = Path(artifact)
                try: rel_to_md = rel.relative_to(Path(markdown_path).parent).as_posix()
                except ValueError: rel_to_md = rel.as_posix()
                if rel_to_md not in md and rel.as_posix() not in md: errors.append(f"{decision.get('id')}: visual artifact not embedded in Markdown: {artifact}")
    return errors


def validate_all(root: Path = EVIDENCE_ROOT) -> list[str]:
    if not root.exists(): return []
    errors: list[str] = []
    for workspace in sorted(path for path in root.iterdir() if path.is_dir()): errors.extend(validate_workspace(workspace))
    return errors


def main() -> None:
    errors = validate_all()
    if errors:
        print("FAILED: representation decisions")
        for error in errors: print("-", error)
        sys.exit(1)
    print(f"OK: representation decisions workspaces={len(list(EVIDENCE_ROOT.glob('*/representation.json')))}")


if __name__ == "__main__": main()
