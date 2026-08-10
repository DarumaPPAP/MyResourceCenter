from __future__ import annotations

import argparse
import json
from pathlib import Path

from generate_evidence_index import build_evidence_index

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
REPORTS = ROOT / "reports"

WEBSITE_METADATA_FIELDS = (
    "title",
    "url",
    "canonicalUrl",
    "publisher",
    "publishedAt",
    "summary",
    "topics",
    "confidence",
    "freshness",
)
ORIGINAL_METADATA_FIELDS = (
    "kind",
    "file",
    "driveId",
    "sizeBytes",
)


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest_rows(name: str) -> list[dict]:
    manifest = load_json(CATALOG / name, {})
    rows: list[dict] = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(CATALOG / shard, []))
    return rows


def has_value(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def percent(numerator: int | float, denominator: int | float) -> float:
    if denominator <= 0:
        return 100.0
    return round((numerator / denominator) * 100.0, 1)


def display_percent(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.1f}%"


def metadata_completeness(websites: list[dict]) -> tuple[float, list[dict]]:
    if not websites:
        return 100.0, []

    incomplete: list[dict] = []
    present = 0
    possible = len(websites) * len(WEBSITE_METADATA_FIELDS)

    for row in websites:
        missing = []
        for field in WEBSITE_METADATA_FIELDS:
            value = row.get(field)
            if has_value(value):
                present += 1
            else:
                missing.append(field)
        if missing:
            incomplete.append({"id": row.get("id"), "missing": missing})

    return percent(present, possible), incomplete


def taxonomy_compliance(websites: list[dict], taxonomy: dict) -> tuple[float, int, int]:
    canonical = {
        "domains": set(taxonomy.get("domains", {})),
        "tags": set(taxonomy.get("tags", {})),
        "engines": set(taxonomy.get("engines", {})),
    }
    total = 0
    compliant = 0
    for row in websites:
        for field in ("domains", "tags", "engines"):
            for value in row.get(field) or []:
                total += 1
                if value in canonical[field]:
                    compliant += 1
    return percent(compliant, total), compliant, total


def knowledge_depth(docs: list[dict]) -> tuple[float, int, int, int]:
    v1 = 0
    v2 = 0
    unmarked = 0
    for document in docs:
        path = ROOT / document.get("path", "")
        if not path.exists():
            unmarked += 1
            continue
        text = path.read_text(encoding="utf-8")
        if "<!-- KNOWLEDGE_ENHANCED_V2 -->" in text:
            v2 += 1
        elif "<!-- KNOWLEDGE_ENHANCED_V1 -->" in text:
            v1 += 1
        else:
            unmarked += 1

    # Transparent proxy only: V2=1.0, V1=0.5, unmarked=0.0.
    score = percent(v2 + (v1 * 0.5), len(docs)) if docs else 100.0
    return score, v1, v2, unmarked


def freshness_metrics(websites: list[dict]) -> tuple[float, int, int, int]:
    known = [row for row in websites if row.get("freshness") not in (None, "Unknown")]
    current = [row for row in known if row.get("freshness") == "Current"]
    known_coverage = percent(len(known), len(websites))
    return known_coverage, len(known), len(current), len(websites) - len(known)


def relation_metrics(resources: list[dict], relations: list[dict]) -> tuple[float, int, list[str], float]:
    resource_ids = {row.get("id") for row in resources if isinstance(row.get("id"), str)}
    linked: set[str] = set()
    incident_count = 0
    for relation in relations:
        source = relation.get("from")
        target = relation.get("to")
        if source in resource_ids:
            linked.add(source)
            incident_count += 1
        if target in resource_ids:
            linked.add(target)
            incident_count += 1

    orphan = sorted(resource_ids - linked)
    coverage = percent(len(linked), len(resource_ids))
    average = round(incident_count / len(resource_ids), 2) if resource_ids else 0.0
    return coverage, len(linked), orphan, average


def collection_metrics(resources: list[dict], collections: list[dict]) -> tuple[float, int, list[str], list[str]]:
    resource_ids = {row.get("id") for row in resources if isinstance(row.get("id"), str)}
    linked: set[str] = set()
    empty: list[str] = []
    for collection in collections:
        entries = collection.get("resources") or []
        if not entries:
            empty.append(collection.get("id", "<unknown>"))
        for item in entries:
            source_id = item.get("id")
            if source_id in resource_ids:
                linked.add(source_id)

    uncovered = sorted(resource_ids - linked)
    return percent(len(linked), len(resource_ids)), len(linked), uncovered, empty


def original_integrity_metrics(originals: list[dict]) -> tuple[float, float, list[str]]:
    if not originals:
        return 100.0, 100.0, []

    present = 0
    possible = len(originals) * len(ORIGINAL_METADATA_FIELDS)
    checksum_count = 0
    missing_metadata: list[str] = []

    for item in originals:
        missing = []
        for field in ORIGINAL_METADATA_FIELDS:
            if has_value(item.get(field)):
                present += 1
            else:
                missing.append(field)
        if has_value(item.get("sha256")):
            checksum_count += 1
        if missing:
            missing_metadata.append(f"{item.get('file', '<unknown>')}: {', '.join(missing)}")

    return percent(present, possible), percent(checksum_count, len(originals)), missing_metadata


def source_reachability(source_health: dict) -> float | None:
    checked = source_health.get("checked", 0)
    if not checked:
        return None
    return percent(source_health.get("ok", 0), checked)


def source_integrity_coverage(resources: list[dict], registry: dict) -> tuple[float, int, int]:
    web_ids = {
        row.get("id")
        for row in resources
        if row.get("kind") == "website" and isinstance(row.get("id"), str)
    }
    entries = registry.get("entries", {}) if isinstance(registry, dict) else {}
    covered = len(web_ids & set(entries))
    return percent(covered, len(web_ids)), covered, len(web_ids)


def evidence_coverage(docs: list[dict]) -> tuple[float, int, int]:
    index = build_evidence_index()
    covered = index.get("documentCount", 0)
    entries = index.get("evidenceCount", 0)
    return percent(covered, len(docs)), covered, entries


def overall_score(values: list[float | None]) -> float:
    available = [value for value in values if value is not None]
    if not available:
        return 0.0
    return round(sum(available) / len(available), 1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=REPORTS / "knowledge-health.md")
    args = parser.parse_args()

    meta = load_json(CATALOG / "meta.json", {})
    docs = load_json(CATALOG / "documents.json", [])
    originals = load_json(CATALOG / "originals.json", [])
    taxonomy = load_json(CATALOG / "taxonomy.json", {})
    relations = load_json(CATALOG / "relations.json", [])
    collections = load_json(CATALOG / "collections.json", [])
    resources = load_manifest_rows("resources.json")
    websites = load_manifest_rows("websites.json")
    source_health = load_json(REPORTS / "source-health.json", {})
    source_integrity_report = load_json(REPORTS / "source-integrity.json", {})
    source_integrity_registry = load_json(CATALOG / "source-integrity.json", {})

    completeness, incomplete = metadata_completeness(websites)
    taxonomy_score, taxonomy_known, taxonomy_total = taxonomy_compliance(websites, taxonomy)
    depth_score, v1, v2, unmarked = knowledge_depth(docs)
    freshness_coverage, freshness_known, freshness_current, freshness_unknown = freshness_metrics(websites)
    relation_coverage, related_count, orphan_resources, avg_relations = relation_metrics(resources, relations)
    collection_coverage, collected_count, collection_uncovered, empty_collections = collection_metrics(
        resources, collections
    )
    original_metadata, checksum_coverage, original_missing = original_integrity_metrics(originals)
    reachability = source_reachability(source_health)
    integrity_coverage, integrity_baselined, integrity_total = source_integrity_coverage(
        resources, source_integrity_registry
    )
    evidence_score, evidence_documents, evidence_entries = evidence_coverage(docs)
    integrity_counts = source_integrity_report.get("counts", {})
    v2_migration = percent(v2, v1 + v2) if (v1 + v2) else 100.0

    overall = overall_score(
        [
            reachability,
            integrity_coverage,
            completeness,
            taxonomy_score,
            depth_score,
            freshness_coverage,
            relation_coverage,
            collection_coverage,
            evidence_score,
            original_metadata,
            v2_migration,
        ]
    )

    lines = [
        "# MyResourceCenter Health 2.0",
        "",
        "Healthは改善余地の可視化であり、Validationとは分離する。Overallは情報用途のみでMerge Gateに使用しない。",
        "",
        f"**Overall (informational): {overall:.1f} / 100**",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Source Reachability | {display_percent(reachability)} |",
        f"| Source Integrity Baseline Coverage | {integrity_coverage:.1f}% |",
        f"| Metadata Completeness | {completeness:.1f}% |",
        f"| Taxonomy Compliance | {taxonomy_score:.1f}% |",
        f"| Knowledge Depth (V2=1.0 / V1=0.5 proxy) | {depth_score:.1f}% |",
        f"| Knowledge Freshness Known Coverage | {freshness_coverage:.1f}% |",
        f"| Relation Coverage | {relation_coverage:.1f}% |",
        f"| Collection Coverage | {collection_coverage:.1f}% |",
        f"| Evidence Coverage | {evidence_score:.1f}% |",
        f"| Original Metadata Integrity | {original_metadata:.1f}% |",
        f"| Original SHA-256 Coverage | {checksum_coverage:.1f}% |",
        f"| Knowledge Note V2 Migration | {v2_migration:.1f}% |",
        "",
        "## Library Counts",
        "",
        f"- Resources: {meta.get('resourceCount', len(resources))}",
        f"- Websites: {meta.get('websiteCount', len(websites))}",
        f"- Documents: {meta.get('documentCount', len(docs))}",
        f"- Originals: {meta.get('originalCount', len(originals))}",
        f"- Relations: {len(relations)}",
        f"- Collections: {len(collections)}",
        f"- Evidence entries: {evidence_entries}",
        "",
        "## Source Reachability / Integrity",
        "",
        f"- Source OK: {source_health.get('ok', 0)}",
        f"- Source Warning: {source_health.get('warning', 0)}",
        f"- Broken Source: {source_health.get('broken', 0)}",
        f"- Integrity baselined: {integrity_baselined} / {integrity_total} Website resources",
        f"- PossibleChange: {integrity_counts.get('PossibleChange', 0)}",
        f"- Changed: {integrity_counts.get('Changed', 0)}",
        f"- Unavailable: {integrity_counts.get('Unavailable', 0)}",
        f"- Unknown: {integrity_counts.get('Unknown', 0)}",
        "",
        "## Metadata / Taxonomy",
        "",
        f"- Metadata incomplete: {len(incomplete)} / {len(websites)} Websites",
        f"- Taxonomy canonical values: {taxonomy_known} / {taxonomy_total} stored Domain/Tag/Engine values",
        f"- Freshness known: {freshness_known} / {len(websites)} Websites",
        f"- Freshness Current: {freshness_current} / {freshness_known} known",
        f"- Freshness Unknown: {freshness_unknown}",
        "",
        "## Knowledge Depth / Evidence / Migration",
        "",
        f"- Knowledge Note V2: {v2}",
        f"- Knowledge Note V1: {v1}",
        f"- Unmarked / unavailable: {unmarked}",
        f"- Documents with explicit Evidence Location: {evidence_documents} / {len(docs)}",
        f"- Evidence entries: {evidence_entries}",
        "",
        "## Relations",
        "",
        f"- Resources with Relation: {related_count}",
        f"- Orphan Resources: {len(orphan_resources)}",
        f"- Average incident Relations / Resource: {avg_relations:.2f}",
        "",
        "## Collections",
        "",
        f"- Resources in Collection: {collected_count}",
        f"- Resources outside Collections: {len(collection_uncovered)}",
        f"- Empty Collections: {len(empty_collections)}",
        "",
        "## Original Integrity",
        "",
        f"- Metadata complete fields: {original_metadata:.1f}%",
        f"- SHA-256 coverage: {checksum_coverage:.1f}%",
        "",
        "## Needs Attention",
        "",
    ]

    if incomplete:
        lines.append(f"- {len(incomplete)} Websites: metadata incomplete")
    if freshness_unknown:
        lines.append(f"- {freshness_unknown} Websites: freshness Unknown")
    taxonomy_unknown = max(0, taxonomy_total - taxonomy_known)
    if taxonomy_unknown:
        lines.append(f"- {taxonomy_unknown} stored taxonomy values: legacy/unregistered")
    if orphan_resources:
        lines.append(f"- {len(orphan_resources)} Resources: no Relations")
    if collection_uncovered:
        lines.append(f"- {len(collection_uncovered)} Resources: no Collection")
    if empty_collections:
        lines.append(f"- Empty Collections: {', '.join(empty_collections)}")
    evidence_missing = max(0, len(docs) - evidence_documents)
    if evidence_missing:
        lines.append(f"- {evidence_missing} Documents: no explicit Evidence Location index")
    if v1:
        lines.append(f"- {v1} Documents: Knowledge Note V1")
    missing_checksums = len(originals) - sum(1 for item in originals if has_value(item.get("sha256")))
    if missing_checksums:
        lines.append(f"- {missing_checksums} Originals: SHA-256 not recorded")
    if original_missing:
        lines.append(f"- {len(original_missing)} Originals: base metadata incomplete")
    if not any(
        [
            incomplete,
            freshness_unknown,
            taxonomy_unknown,
            orphan_resources,
            collection_uncovered,
            empty_collections,
            evidence_missing,
            v1,
            missing_checksums,
            original_missing,
        ]
    ):
        lines.append("- None")

    if orphan_resources:
        lines.extend(["", "### Orphan Resource sample", ""])
        for source_id in orphan_resources[:30]:
            lines.append(f"- `{source_id}`")
        if len(orphan_resources) > 30:
            lines.append(f"- ... and {len(orphan_resources) - 30} more")

    if incomplete:
        lines.extend(["", "### Metadata incomplete sample", ""])
        for item in incomplete[:30]:
            lines.append(f"- `{item['id']}`: {', '.join(item['missing'])}")
        if len(incomplete) > 30:
            lines.append(f"- ... and {len(incomplete) - 30} more")

    lines.extend(
        [
            "",
            "## Metric Semantics",
            "",
            "- Source Reachability: 最新Source Health reportでHTTP到達できた割合。report未生成時はN/A。",
            "- Source Integrity Baseline Coverage: Website ResourceのうちIntegrity baselineを持つ割合。",
            "- Metadata Completeness: Website Health fieldの値が存在する割合。正しさを推測評価しない。",
            "- Taxonomy Compliance: 保存済みDomain/Tag/Engine値のうちCanonical Registryに存在する割合。",
            "- Knowledge Depth: V2=1.0 / V1=0.5 / unmarked=0.0の透明な移行Proxy。内容品質の絶対評価ではない。",
            "- Knowledge Freshness: Current率ではなく、まずUnknownから脱したCoverageを表示する。",
            "- Relation Coverage: 1本以上のRelation edgeに接続されたResourceの割合。Relation無しを低品質扱いしない。",
            "- Collection Coverage: 1つ以上のReading Guideに含まれるResourceの割合。",
            "- Evidence Coverage: 明示的なSource LocationをEvidence Indexへ再生成できるDocumentの割合。推測Evidenceは数えない。",
            "- Original Metadata Integrity: kind/file/driveId/sizeBytesの充足率。SHA-256は別指標。",
            "- Overall: 上記利用可能な%指標の単純平均。利便性指標のみでMerge Gate禁止。",
            "",
            "## Policy",
            "",
            "- Validationは壊れているかを扱い、Healthは改善余地を扱う。",
            "- Health scoreを理由にSourceを自動削除しない。",
            "- Orphan Resourceを低品質扱いしない。",
            "- Source変更はCandidateとして報告し、Knowledge本文を自動変更しない。",
            "- Metadata/Freshness/Relation/Collection/Evidenceを推測で自動補完しない。",
            "",
        ]
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
