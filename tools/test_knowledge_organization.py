from __future__ import annotations

from generate_health_report import collection_metrics, relation_metrics
from validate_relations import relation_identity


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_relation_identity() -> None:
    expect(
        relation_identity("RES-B", "RES-A", "related"),
        ("RES-A", "RES-B", "related"),
        "related is symmetric",
    )
    expect(
        relation_identity("RES-B", "RES-A", "extends"),
        ("RES-B", "RES-A", "extends"),
        "extends stays directed",
    )


def test_relation_coverage() -> None:
    resources = [{"id": "RES-A"}, {"id": "RES-B"}, {"id": "RES-C"}]
    relations = [{"from": "RES-A", "to": "RES-B", "relation": "related"}]
    coverage, related_count, orphan, average = relation_metrics(resources, relations)
    expect(coverage, 66.7, "relation coverage")
    expect(related_count, 2, "related resource count")
    expect(orphan, ["RES-C"], "orphan detection")
    expect(average, 0.67, "average incident relations")


def test_collection_coverage() -> None:
    resources = [{"id": "RES-A"}, {"id": "RES-B"}, {"id": "RES-C"}]
    collections = [
        {
            "id": "COL-A",
            "resources": [
                {"id": "RES-A", "role": "foundation"},
                {"id": "RES-B", "role": "implementation"},
            ],
        },
        {"id": "COL-EMPTY", "resources": []},
    ]
    coverage, linked_count, uncovered, empty = collection_metrics(resources, collections)
    expect(coverage, 66.7, "collection coverage")
    expect(linked_count, 2, "collection linked count")
    expect(uncovered, ["RES-C"], "collection uncovered")
    expect(empty, ["COL-EMPTY"], "empty collection detection")


def main() -> None:
    test_relation_identity()
    test_relation_coverage()
    test_collection_coverage()
    print("OK: Knowledge Organization behavior tests")


if __name__ == "__main__":
    main()
