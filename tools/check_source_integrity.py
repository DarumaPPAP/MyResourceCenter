from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from check_source_health import ROOT, load_manifest_rows, probe

REGISTRY = ROOT / "catalog" / "source-integrity.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_probe(result: dict) -> dict:
    return {
        "etag": result.get("etag"),
        "lastModified": result.get("lastModified"),
        "finalUrl": result.get("finalUrl"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--write-baseline", action="store_true", help="explicit local maintenance action; CI does not use this")
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "source-integrity.json")
    args = parser.parse_args()

    registry = load_json(REGISTRY)
    entries = registry.setdefault("entries", {})
    resources = [x for x in load_manifest_rows("resources.json") if x.get("url", "").startswith(("http://", "https://"))]
    if args.limit > 0:
        resources = resources[: args.limit]

    changes = []
    unknown = []
    checked = 0

    for row in resources:
        source_id = row.get("id")
        result = probe(row["url"], args.timeout)
        if result.get("status") != "ok":
            continue
        checked += 1
        current = normalize_probe(result)
        previous = entries.get(source_id)

        if previous is None:
            unknown.append(source_id)
            if args.write_baseline:
                entries[source_id] = {
                    "url": row["url"],
                    **current,
                    "checkedAt": datetime.now(timezone.utc).isoformat(),
                }
            continue

        comparable = [key for key in ("etag", "lastModified", "finalUrl") if previous.get(key) and current.get(key)]
        changed_keys = [key for key in comparable if previous.get(key) != current.get(key)]
        if changed_keys:
            changes.append({
                "id": source_id,
                "url": row["url"],
                "changed": changed_keys,
                "previous": {key: previous.get(key) for key in changed_keys},
                "current": {key: current.get(key) for key in changed_keys},
            })

    if args.write_baseline:
        REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "checked": checked,
        "changedCount": len(changes),
        "unbaselinedCount": len(unknown),
        "changes": changes,
        "unbaselined": unknown,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Source integrity: {len(changes)} changed / {len(unknown)} without baseline")
    for change in changes:
        print("CHANGED", change["id"], ",".join(change["changed"]))


if __name__ == "__main__":
    main()
