from __future__ import annotations

import json
from pathlib import Path

from check_source_integrity import compare_state
from taxonomy_contract import CANONICAL_TAGS, CATEGORIES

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


def test_taxonomy_v2_contract() -> None:
    taxonomy = json.loads((ROOT / "catalog" / "taxonomy.json").read_text(encoding="utf-8"))
    expect(taxonomy["schemaVersion"], "2.0.0", "taxonomy version")
    expect(set(taxonomy["categories"]), CATEGORIES, "canonical categories")
    expect(tuple(taxonomy["tags"]), CANONICAL_TAGS, "canonical flat tag order")
    if any("domain" in entry for entry in taxonomy["tags"].values()):
        raise AssertionError("flat tags must not retain domain parent links")
    schema = json.loads((ROOT / "catalog" / "schema-v1.2.json").read_text(encoding="utf-8"))
    expect(schema["migrationPolicy"]["legacyWebsiteMetadataMaxId"], "RES-20260730-014", "metadata migration boundary")


def main() -> None:
    test_storage_contract()
    test_source_change_states()
    test_taxonomy_v2_contract()
    print("OK: Knowledge Foundation behavior tests")


if __name__ == "__main__":
    main()
