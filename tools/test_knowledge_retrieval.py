from __future__ import annotations

import tempfile
from copy import deepcopy
from pathlib import Path

from generate_evidence_index import build_evidence_index
from generate_search_index import build_search_index
from knowledge_index import CATALOG, load_json, write_json
from validate_evidence_index import validate as validate_evidence
from validate_lineage import impact_candidates, validate as validate_lineage
from validate_search_index import validate as validate_search


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_real_indexes_and_rebuild() -> None:
    evidence = build_evidence_index()
    if evidence["evidenceCount"] <= 0:
        raise AssertionError("real Evidence Index must contain structured evidence")
    if evidence["documentCount"] <= 0:
        raise AssertionError("real Evidence Index must cover at least one document")
    expect(validate_evidence(evidence, check_rebuild=True), [], "real Evidence Index validation")

    search = build_search_index(evidence)
    if search["chunkCount"] < search["documentCount"]:
        raise AssertionError("Evidence Search Index must have at least one chunk per indexed document")
    if any("markdownPath" in chunk for chunk in search["chunks"]):
        raise AssertionError("Search Index v2 must not contain Markdown locators")
    if any(not chunk.get("workspacePath", "").startswith("sources/evidence/") for chunk in search["chunks"]):
        raise AssertionError("Search chunks must resolve to evidence workspaces")
    expect(validate_search(search, check_rebuild=True), [], "real Search Index validation")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "search-index.json"
        write_json(output, search)
        first_bytes = output.read_bytes()
        output.unlink()
        rebuilt = build_search_index(build_evidence_index())
        write_json(output, rebuilt)
        expect(output.read_bytes(), first_bytes, "Search Index delete/rebuild is byte-stable")


def test_lineage_impact_candidates() -> None:
    lineage = load_json(CATALOG / "lineage.json")
    errors, warnings = validate_lineage(lineage)
    expect(errors, [], "lineage validation errors")
    expect(warnings, [], "checked-in explicit lineage references currently resolve")

    candidates = impact_candidates("RES-20260716-001", lineage)
    downstream_ids = {candidate["id"] for candidate in candidates}
    if "rendering.motion_vectors" not in downstream_ids:
        raise AssertionError("MotionVectors lineage missing")
    if "rendering.specular_stability" not in downstream_ids:
        raise AssertionError("SpecularStability lineage missing")
    expect(lineage.get("autoUpdateDownstream"), False, "downstream auto update remains disabled")

    unresolved = deepcopy(lineage)
    unresolved["artifacts"].append(
        {
            "repository": "Synthetic-Downstream",
            "path": "Rendering/Unresolved.md",
            "id": "test.unresolved",
            "relation": "contextualizedAs",
            "sourceRefs": [{"id": "RES-NOT-IN-CATALOG", "type": "resource"}],
        }
    )
    unresolved_errors, unresolved_warnings = validate_lineage(unresolved)
    expect(unresolved_errors, [], "unresolved lineage remains reviewable, not invalid")
    if not any("RES-NOT-IN-CATALOG" in warning for warning in unresolved_warnings):
        raise AssertionError("unresolved downstream RES-* must become a review candidate")


def main() -> None:
    test_real_indexes_and_rebuild()
    test_lineage_impact_candidates()
    print("OK: Evidence workspace / Search Index / Lineage behavior tests")


if __name__ == "__main__":
    main()
