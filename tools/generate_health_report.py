from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
REPORTS = ROOT / "reports"


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=REPORTS / "knowledge-health.md")
    args = parser.parse_args()

    meta = load_json(CATALOG / "meta.json", {})
    docs = load_json(CATALOG / "documents.json", [])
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

    lines = [
        "# MyResourceCenter Health",
        "",
        "| Metric | Count |",
        "|---|---:|",
        f"| Resources | {meta.get('resourceCount', 0)} |",
        f"| Websites | {meta.get('websiteCount', 0)} |",
        f"| Documents | {meta.get('documentCount', len(docs))} |",
        f"| Knowledge Note V2 | {v2} |",
        f"| Knowledge Note V1 | {v1} |",
        f"| Source OK | {source_health.get('ok', 0)} |",
        f"| Source Warning | {source_health.get('warning', 0)} |",
        f"| Broken Source | {source_health.get('broken', 0)} |",
        f"| Changed Source Candidates | {source_integrity.get('changedCount', 0)} |",
        f"| Integrity Baseline Pending | {source_integrity.get('unbaselinedCount', 0)} |",
        "",
        "## Policy",
        "",
        "- Health reportはKnowledge本文を変更しない。",
        "- Source変更はCandidateとして報告し、自動上書きしない。",
        "- Warningはアクセス制限・一時障害を含むため、Brokenと同一視しない。",
        "",
    ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
