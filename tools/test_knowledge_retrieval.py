from __future__ import annotations

import tempfile
from copy import deepcopy
from pathlib import Path

from generate_evidence_index import build_evidence_index
from generate_search_index import build_search_index
from knowledge_index import (
    CATALOG,
    load_json,
    parse_coverage_evidence,
    parse_markdown_sections,
    parse_source_location,
    stable_document_id,
    write_json,
)
from validate_evidence_index import validate as validate_evidence
from validate_lineage import impact_candidates, validate as validate_lineage
from validate_search_index import validate as validate_search


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_stable_document_id() -> None:
    document = {"path": "sources/markdown/example.md", "file": "example.md"}
    first = stable_document_id(document)
    second = stable_document_id(dict(document))
    expect(first, second, "document id is deterministic")
    if not first.startswith("DOC-"):
        raise AssertionError("document id must start with DOC-")


def test_section_parser() -> None:
    text = """# Title

## Architecture
A paragraph.

```text
## Not A Heading
```

### Pipeline
More detail.

## Failure
Broken case.
"""
    sections = parse_markdown_sections(text)
    expect([section.heading for section in sections], ["Architecture", "Pipeline", "Failure"], "headings")
    expect(sections[0].line_start, 3, "architecture line")
    expect(sections[1].line_start, 10, "pipeline line")
    expect(sections[2].line_start, 13, "failure line")


def test_evidence_location_parser() -> None:
    document = {
        "path": "sources/markdown/example.md",
        "sourceFormat": "PPTX",
    }
    text = """# Example

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| slides 17-28 + Notes | Compiler pipeline | Architecture / Compiler Pipeline |
| slides 45-50 | Production feedback | Production Result / Failure |
"""
    evidence = parse_coverage_evidence(text, document)
    expect(len(evidence), 2, "evidence row count")
    expect(evidence[0]["sourceLocation"]["type"], "slide", "slide location")
    expect(evidence[0]["sourceLocation"]["start"], 17, "slide start")
    expect(evidence[0]["sourceLocation"]["end"], 28, "slide end")
    expect(evidence[0]["sourceLocation"]["notes"], True, "speaker notes flag")

    expect(parse_source_location("CEDEC 2024 overview", "PDF"), None, "unrelated year is not Evidence")
    plain_page = parse_source_location("46", "PDF")
    if plain_page is None:
        raise AssertionError("plain Source範囲 number should remain supported")
    expect(plain_page["type"], "page", "plain PDF number location type")
    expect(plain_page["start"], 46, "plain PDF number location")


def test_real_indexes_and_rebuild() -> None:
    evidence = build_evidence_index()
    if evidence["evidenceCount"] <= 0:
        raise AssertionError("real Evidence Index must contain explicit coverage evidence")
    if evidence["documentCount"] <= 0:
        raise AssertionError("real Evidence Index must cover at least one document")
    errors = validate_evidence(evidence, check_rebuild=True)
    expect(errors, [], "real Evidence Index validation")

    search = build_search_index(evidence)
    if search["chunkCount"] <= search["documentCount"]:
        raise AssertionError("Section Index should contain multiple chunks per document overall")
    if any("resourceId" in chunk for chunk in search["chunks"]):
        raise AssertionError("Search Chunk must not alias DOC-* as resourceId")
    errors = validate_search(search, check_rebuild=True)
    expect(errors, [], "real Search Index validation")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "search-index.json"
        write_json(output, search)
        first_bytes = output.read_bytes()
        output.unlink()
        if output.exists():
            raise AssertionError("temporary Search Index deletion failed")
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
    test_stable_document_id()
    test_section_parser()
    test_evidence_location_parser()
    test_real_indexes_and_rebuild()
    test_lineage_impact_candidates()
    print("OK: Evidence / Search Index / Lineage behavior tests")


if __name__ == "__main__":
    main()
