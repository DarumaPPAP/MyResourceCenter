from __future__ import annotations

import argparse
import json
from pathlib import Path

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
            if field == "topics" and value is None and row.get("topic"):
                value = [row["topic"]]
            if field == "canonicalUrl" and value is None and row.get("url"):
                value = row["url"]
            if has_value(value):
                present += 1
            else:
                missing.append(field)
        if missing:
            incomplete.append({"id": row.get("id"), "missing": missing})

    return round((present / possible) * 100.0, 1), incomplete


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=REPORTS / "knowledge-health.md")
    args = parser.parse_args()

    meta = load_json(CATALOG / "meta.json", {})
    docs = load_json(CATALOG / "documents.json", [])
    websites = load_manifest_rows("websites.json")
    source_health = load_json(REPORTS / "source-health.json", {})
    source_integrity = load_json(REPORTS / "source-integrity.json", {})

    v1 = 0
    v2 = 0
    for document in docs:
        path = ROOT / document.get("path", "")
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if "<!-- KNOWLEDGE_ENHANCED_V2 -->" in text:
            v2 += 1
        elif "<!-- KNOWLEDGE_ENHANCED_V1 -->" in text:
            v1 += 1

    completeness, incomplete = metadata_completeness(websites)
    integrity_counts = source_integrity.get("counts", {})

    lines = [
        "# MyResourceCenter Health",
        "",
        "Healthは改善余地の可視化であり、Validationとは分離する。",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Resources | {meta.get('resourceCount', 0)} |",
        f"| Websites | {meta.get('websiteCount', len(websites))} |",
        f"| Documents | {meta.get('documentCount', len(docs))} |",
        f"| Website Metadata Completeness | {completeness}% |",
        f"| Knowledge Note V2 | {v2} |",
        f"| Knowledge Note V1 | {v1} |",
        f"| Source OK | {source_health.get('ok', 0)} |",
        f"| Source Warning | {source_health.get('warning', 0)} |",
        f"| Broken Source | {source_health.get('broken', 0)} |",
        f"| Source PossibleChange | {integrity_counts.get('PossibleChange', 0)} |",
        f"| Source Changed | {integrity_counts.get('Changed', 0)} |",
        f"| Source Unavailable | {integrity_counts.get('Unavailable', 0)} |",
        f"| Source Integrity Unknown | {integrity_counts.get('Unknown', 0)} |",
        "",
        "## Metadata completeness",
        "",
        f"- Required health fields: {', '.join(WEBSITE_METADATA_FIELDS)}",
        f"- Incomplete websites: {len(incomplete)} / {len(websites)}",
        "- 欠落Metadataは推測で自動補完せず、再確認時に段階的に埋める。",
        "",
    ]

    if incomplete:
        lines.extend(["### Needs Attention", ""])
        for item in incomplete[:30]:
            lines.append(f"- `{item['id']}`: {', '.join(item['missing'])}")
        if len(incomplete) > 30:
            lines.append(f"- ... and {len(incomplete) - 30} more")
        lines.append("")

    lines.extend(
        [
            "## Policy",
            "",
            "- Validationは壊れているかを扱い、Healthは改善余地を扱う。",
            "- Metadata completenessはMerge判定に使用しない。",
            "- Source変更はCandidateとして報告し、Knowledge本文を自動変更しない。",
            "- Headerだけの変更はPossibleChangeとして扱う。",
            "",
        ]
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
