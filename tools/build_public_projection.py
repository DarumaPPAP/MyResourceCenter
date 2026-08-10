from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
SCHEMA_PATH = ROOT / "security" / "public-schema.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest_rows(manifest_path: Path):
    manifest = load_json(manifest_path)
    rows = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(manifest_path.parent / shard))
    return rows


def source_commit() -> str:
    if os.getenv("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def project_row(row: dict, allowed: list[str]) -> dict:
    return {key: row[key] for key in allowed if key in row and row[key] is not None}


def document_public_id(row: dict) -> str:
    seed = f"{row.get('title', '')}|{row.get('sourceFormat', '')}|{row.get('engine', '')}"
    return "DOC-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


def build(output: Path) -> dict:
    schema = load_json(SCHEMA_PATH)
    if schema.get("policy") != "allowlist-only":
        raise RuntimeError("public schema must use allowlist-only policy")

    output.mkdir(parents=True, exist_ok=True)
    counts = {}

    for name, config in schema["collections"].items():
        if "objectSource" in config:
            source = load_json(ROOT / config["objectSource"])
            projected = project_row(source, config["publicFields"])
            (output / f"{name}.json").write_text(
                json.dumps(projected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            counts[name] = sum(
                len(projected.get(section, {}))
                for section in ("domains", "tags", "engines")
            )
            continue

        if "manifest" in config:
            rows = load_manifest_rows(ROOT / config["manifest"])
        else:
            rows = load_json(ROOT / config["source"])

        public_rows = []
        for row in rows:
            item = project_row(row, config["publicFields"])
            if name == "documents":
                item = {"id": document_public_id(row), **item}
            public_rows.append(item)

        (output / f"{name}.json").write_text(
            json.dumps(public_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        counts[name] = len(public_rows)

    manifest = {
        "schemaVersion": schema["schemaVersion"],
        "sourceCommit": source_commit(),
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "counts": counts,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "public-catalog")
    args = parser.parse_args()
    manifest = build(args.output)
    print(f"OK: public projection built: {manifest['counts']}")


if __name__ == "__main__":
    main()
