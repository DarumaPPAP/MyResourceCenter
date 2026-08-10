from __future__ import annotations

import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from knowledge_index import stable_document_id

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
    # PR workflows set GITHUB_SHA to a synthetic merge commit. Exporters may set
    # MRC_SOURCE_COMMIT to the actual source head so Portal lineage remains exact.
    if os.getenv("MRC_SOURCE_COMMIT"):
        return os.environ["MRC_SOURCE_COMMIT"]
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


def apply_nested_allowlists(item: dict, config: dict) -> dict:
    nested = config.get("nestedPublicFields", {})
    for field, allowed in nested.items():
        value = item.get(field)
        if value is None:
            continue
        if not isinstance(value, list):
            raise RuntimeError(f"nested public field {field} must be an array")
        projected = []
        for index, child in enumerate(value):
            if not isinstance(child, dict):
                raise RuntimeError(f"nested public field {field}[{index}] must be an object")
            projected.append(project_row(child, allowed))
        item[field] = projected
    return item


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
            item = apply_nested_allowlists(
                project_row(row, config["publicFields"]),
                config,
            )
            if name == "documents":
                # Use the same deterministic DOC-* identity as PR3 Section/Chunk Index.
                # The private path participates only in ID generation and is never projected.
                item = {"id": stable_document_id(row), **item}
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
