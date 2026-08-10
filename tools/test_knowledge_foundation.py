from __future__ import annotations

from check_source_integrity import compare_state
from migrate_catalog_v1_to_v1_1 import STATUS_MAP
from validate_taxonomy import (
    build_alias_map,
    is_legacy_unknown_tag_source,
    validate_catalog_value,
)


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_status_migration() -> None:
    expect(STATUS_MAP["Reviewed"], ("Reviewed", "Reference"), "Reviewed migration")
    expect(STATUS_MAP["ToTry"], ("Triaged", "ToTry"), "ToTry migration")
    expect(STATUS_MAP["Inbox"], ("Inbox", "Reference"), "Inbox migration")
    expect(STATUS_MAP["Adopted"], ("Reviewed", "Adopted"), "Adopted migration")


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
    test_status_migration()
    test_source_change_states()
    test_taxonomy_case_enforcement()
    test_legacy_taxonomy_boundary()
    print("OK: Knowledge Foundation behavior tests")


if __name__ == "__main__":
    main()
