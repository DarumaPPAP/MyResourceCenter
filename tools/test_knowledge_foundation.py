from __future__ import annotations

import json
from pathlib import Path

from check_source_integrity import compare_state
from validate_taxonomy import (
    build_alias_map,
    is_legacy_unknown_tag_source,
    validate_catalog_value,
)

ROOT = Path(__file__).resolve().parents[1]


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_storage_contract() -> None:
    storage = json.loads((ROOT / "catalog" / "original-storage.json").read_text(encoding="utf-8"))
    expect(storage["canonicalStorage"], "google-drive", "canonical storage")
    expect(storage["grounding"]["sourceOfTruth"], "google-drive-original", "grounding source")
    expect(storage["github"]["storesOriginalBinaries"], False, "GitHub Original binaries")
    expect(storage["github"]["storesPersistedMarkdownCopies"], False, "GitHub persisted Markdown")
    expect((ROOT / "sources" / "Original").exists(), False, "legacy Original mirror removed")
    expect((ROOT / "sources" / "markdown").exists(), False, "legacy Markdown removed")
    expect((ROOT / "generated" / "figures" / "legacy").exists(), True, "legacy figures preserved")


def test_source_change_states() -> None:
    previous = {
        "etag": "A",
        "lastModified": "Mon",
        "finalUrl": "https://example.com/a",
        "titleFingerprint": "title-a",
        "contentFingerprint": "content-a",
    }

    state, changed = compare_state(previous, dict(previous), "ok")
    expect((state, changed), ("Unchanged", []), "unchanged")

    current = dict(previous)
    current["etag"] = "B"
    state, changed = compare_state(previous, current, "ok")
    expect(state, "PossibleChange", "header-only change")
    expect(changed, ["etag"], "header-only changed keys")

    current = dict(previous)
    current["contentFingerprint"] = "content-b"
    state, changed = compare_state(previous, current, "ok")
    expect(state, "Changed", "content change")
    expect(changed, ["contentFingerprint"], "content changed keys")

    state, _ = compare_state(previous, {}, "broken")
    expect(state, "Unavailable", "broken source")

    state, _ = compare_state(None, {}, "ok")
    expect(state, "Unknown", "unbaselined source")


def test_taxonomy_case_enforcement() -> None:
    registry = {
        "tags": {
            "RenderGraph": {
                "displayName": "RenderGraph",
                "domain": "Graphics",
                "aliases": ["Render Graph"],
            }
        }
    }
    errors: list[str] = []
    canonical, aliases, folded = build_alias_map(registry, "tags", errors)
    expect(errors, [], "taxonomy registry setup")

    value_errors: list[str] = []
    valid = validate_catalog_value(
        "RES-NEW",
        "tags",
        "rendergraph",
        canonical,
        aliases,
        folded,
        value_errors,
    )
    expect(valid, False, "case variant rejected")
    if not any("case/alias variant" in item for item in value_errors):
        raise AssertionError("case variant must produce a normalization error")


def test_legacy_taxonomy_boundary() -> None:
    taxonomy = {
        "policies": {
            "legacyUnknownTagMaxWebsiteId": "RES-20260730-014",
        }
    }
    expect(
        is_legacy_unknown_tag_source(
            "RES-20260730-014",
            {"registeredAt": None},
            taxonomy,
        ),
        True,
        "legacy cutoff source",
    )
    expect(
        is_legacy_unknown_tag_source(
            "RES-20260810-001",
            {"registeredAt": None},
            taxonomy,
        ),
        False,
        "new source cannot bypass with null registeredAt",
    )
    expect(
        is_legacy_unknown_tag_source(
            "RES-20260730-014",
            {"registeredAt": "2026-07-30"},
            taxonomy,
        ),
        False,
        "reviewed legacy source leaves migration exception",
    )


def main() -> None:
    test_storage_contract()
    test_source_change_states()
    test_taxonomy_case_enforcement()
    test_legacy_taxonomy_boundary()
    print("OK: Knowledge Foundation behavior tests")


if __name__ == "__main__":
    main()
