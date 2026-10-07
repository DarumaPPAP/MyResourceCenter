from __future__ import annotations

from collections import Counter

from catalog_loader import ROOT, CATALOG, load_json
from knowledge_index import write_json
from build_knowledge_brain import build as build_knowledge_brain
from build_reference_snapshot import build_snapshot, render_brief

DEAD_RESOURCES = {
    "RES-20260724-003",
    "RES-20260724-004",
    "RES-20260724-005",
    "RES-20260724-006",
    "RES-20260724-007",
    "RES-20260724-008",
    "RES-20260724-009",
    "RES-20260724-010",
    "RES-20260724-011",
    "RES-20260724-012",
    "RES-20260724-013",
    "RES-20260724-014",
    "RES-20260724-015",
    "RES-20260724-016",
    "RES-20260729-001",
}

DEAD_DOCUMENTS = {
    "DOC-2D9D63E2D3B3",
    "DOC-69E349CD6012",
    "DOC-CC8BEEEB0CF4",
    "DOC-C33889A9793E",
    "DOC-B3DAD52B1A88",
    "DOC-8B90A3BDD17D",
    "DOC-5D22B2F7933A",
    "DOC-BBED475AFAE2",
    "DOC-DF596829D485",
    "DOC-69C0C10F5565",
    "DOC-4AB9F2DB5265",
    "DOC-42BBDCFDF6B5",
    "DOC-C34DCF2D6BA7",
    "DOC-E271E7E24CD8",
    "DOC-D0D33C4C4D6D",
}


def _status_counts(rows, field):
    return dict(Counter(row[field] for row in rows))


def main():
    manifest = load_json(CATALOG / "resources.json")
    removed_resources = []
    total_resources = 0

    for shard_name in manifest["shards"]:
        path = CATALOG / shard_name
        rows = load_json(path)
        removed_resources.extend(row for row in rows if row.get("id") in DEAD_RESOURCES)
        rows = [row for row in rows if row.get("id") not in DEAD_RESOURCES]
        total_resources += len(rows)
        write_json(path, rows)

    removed_ids = {row["id"] for row in removed_resources}
    if removed_ids != DEAD_RESOURCES:
        missing = sorted(DEAD_RESOURCES - removed_ids)
        extra = sorted(removed_ids - DEAD_RESOURCES)
        raise ValueError(f"resource removal mismatch: missing={missing}, extra={extra}")

    manifest["count"] = total_resources
    write_json(CATALOG / "resources.json", manifest)

    meta = load_json(CATALOG / "meta.json")
    meta["resourceCount"] = total_resources
    write_json(CATALOG / "meta.json", meta)

    identities = load_json(CATALOG / "document-identities.json")
    removed_identities = [row for row in identities if row.get("resourceId") in DEAD_RESOURCES]
    identities = [row for row in identities if row.get("resourceId") not in DEAD_RESOURCES]
    if {row["documentId"] for row in removed_identities} != DEAD_DOCUMENTS:
        raise ValueError("DOC removal set does not match the unreachable Resource set")
    write_json(CATALOG / "document-identities.json", identities)

    assignment_decisions = load_json(CATALOG / "collection-assignment-candidates.json", [])
    assignment_decisions = [
        row for row in assignment_decisions if row.get("resourceId") not in DEAD_RESOURCES
    ]
    write_json(CATALOG / "collection-assignment-candidates.json", assignment_decisions)

    backfill = load_json(ROOT / "reports" / "document-presentation-backfill.json")
    backfill["documentMappings"] = len(identities)
    backfill["sourceStatus"] = _status_counts(identities, "sourceStatus")
    backfill["titleStatus"] = _status_counts(identities, "titleStatus")
    backfill["thumbnailStatus"] = _status_counts(identities, "thumbnailStatus")
    backfill["pending"] = [
        {
            "resourceId": row["resourceId"],
            "documentId": row["documentId"],
            "sourceStatus": row["sourceStatus"],
            "titleStatus": row["titleStatus"],
            "thumbnailStatus": row["thumbnailStatus"],
            "reason": row.get("reason"),
        }
        for row in identities
        if row["thumbnailStatus"] != "RENDERED"
        or row["titleStatus"] not in {"EXTRACTED", "OVERRIDE"}
    ]
    write_json(ROOT / "reports" / "document-presentation-backfill.json", backfill)

    domain_review = load_json(ROOT / "reports" / "document-domain-backfill-review.json")
    records = [
        row for row in domain_review.get("records", [])
        if row.get("documentId") not in DEAD_DOCUMENTS
    ]
    domain_review["records"] = records
    domain_review["candidateCount"] = len(records)
    domain_review["classifiedCount"] = sum(bool(row.get("reviewedDomains")) for row in records)
    unclassified = [
        row["documentId"] for row in records
        if not row.get("reviewedDomains")
    ]
    domain_review["unclassifiedCount"] = len(unclassified)
    domain_review["unclassifiedDocumentIds"] = unclassified
    write_json(ROOT / "reports" / "document-domain-backfill-review.json", domain_review)

    knowledge_brain_doc = ROOT / "docs" / "knowledge-brain.md"
    text = knowledge_brain_doc.read_text(encoding="utf-8")
    old = (
        "The 16 inherited resources not in the registered Original inventory stay "
        "`PENDING_SOURCE_VERIFICATION`."
    )
    new = (
        "The one inherited resource that is still reachable but not in the registered "
        "Original inventory stays `PENDING_SOURCE_VERIFICATION`."
    )
    if old not in text:
        raise ValueError("knowledge-brain pending-source sentence changed unexpectedly")
    knowledge_brain_doc.write_text(text.replace(old, new), encoding="utf-8")

    build_report = build_knowledge_brain()

    snapshot = build_snapshot()
    write_json(CATALOG / "reference-snapshot.json", snapshot)
    brief_path = ROOT / "generated" / "reference" / "reference-brief.md"
    brief_path.write_text(render_brief(snapshot), encoding="utf-8")

    print({
        "removedResources": len(removed_resources),
        "remainingResources": total_resources,
        "remainingDocumentMappings": len(identities),
        "knowledgeBrain": build_report,
        "referenceResources": snapshot["counts"]["resources"],
    })


if __name__ == "__main__":
    main()
