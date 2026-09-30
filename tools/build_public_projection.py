from __future__ import annotations

import argparse
import json
import os
import subprocess
import shutil
import re
import struct
import zlib
from datetime import datetime, timezone
from pathlib import Path

from knowledge_index import stable_document_id
from resource_identity import unsafe_url_values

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


def validate_png_asset(path: Path) -> bool:
    data=path.read_bytes()
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):return False
    offset=8;first=True;image_data=False
    while offset+12<=len(data):
        length=struct.unpack('>I',data[offset:offset+4])[0]
        kind=data[offset+4:offset+8];end=offset+12+length
        if end>len(data):return False
        payload=data[offset+8:end-4]
        if zlib.crc32(kind+payload)&0xffffffff!=struct.unpack('>I',data[end-4:end])[0]:return False
        if first:
            if kind!=b'IHDR' or length!=13 or not all(struct.unpack('>II',payload[:8])):return False
            first=False
        if kind==b'IDAT':image_data=True
        if kind==b'IEND':return length==0 and end==len(data) and image_data
        offset=end
    return False


def build(output: Path, *, root=None) -> dict:
    source_root = Path(root) if root is not None else ROOT
    schema = load_json(source_root / "security/public-schema.json" if root is not None else SCHEMA_PATH)
    if schema.get("policy") != "allowlist-only":
        raise RuntimeError("public schema must use allowlist-only policy")

    output.mkdir(parents=True, exist_ok=True)
    counts = {}
    visible_ids = {row['id'] for row in load_manifest_rows(source_root / 'catalog/resources.json')
                   if row.get('visibility', 'public-metadata') == 'public-metadata'}
    collection_rules = load_json(source_root / 'catalog/collection-rules.json')


    for name, config in schema["collections"].items():
        if "objectSource" in config:
            source = load_json(source_root / config["objectSource"])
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
            rows = load_manifest_rows(source_root / config["manifest"])
        else:
            rows = load_json(source_root / config["source"])

        public_rows = []
        for row in rows:
            if name in {'resources', 'websites'} and row.get('id') not in visible_ids:
                continue
            if name == 'document-presentation' and (
                row.get('publicationState') != 'public-metadata-approved' or row.get('resourceId') not in visible_ids
            ):
                continue
            if name == 'relations' and not {row.get('from'), row.get('to')} <= visible_ids:
                continue
            item = apply_nested_allowlists(
                project_row(row, config["publicFields"]),
                config,
            )
            if name == "documents":
                # Use the same deterministic DOC-* identity as PR3 Section/Chunk Index.
                # The private path participates only in ID generation and is never projected.
                item = {"id": stable_document_id(row), **item}
            if name == 'collections':
                item['resources'] = [member for member in item.get('resources', []) if member.get('id') in visible_ids]
                item['category'] = collection_rules.get(row['id'], {}).get('category', 'Tools')
            if name == 'document-presentation':
                thumbnail = item.get('thumbnail')
                if thumbnail:
                    expected = f"assets/generated/documents/{row['documentId']}.png"
                    if thumbnail != expected or not re.fullmatch(r'assets/generated/documents/DOC-[A-Za-z0-9_-]+\.png', thumbnail):
                        raise ValueError('thumbnail must use the stable document asset path')
                    source = source_root / thumbnail
                    if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to((source_root / 'assets/generated/documents').resolve()):
                        raise ValueError('thumbnail artifact missing or outside generated document assets')
                    if not validate_png_asset(source):
                        raise ValueError('thumbnail must contain a complete valid PNG')
                    destination = output / thumbnail
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, destination)
                # Missing images remain an explicit, normal presentation fallback.
                item['thumbnail'] = thumbnail or None
            if unsafe_url_values(item):
                raise ValueError('unsafe or credential-bearing public URL')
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
