from __future__ import annotations

from check_source_integrity import compare_state
from migrate_catalog_v1_to_v1_1 import STATUS_MAP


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


def main() -> None:
    test_status_migration()
    test_source_change_states()
    print("OK: Knowledge Foundation behavior tests")


if __name__ == "__main__":
    main()
