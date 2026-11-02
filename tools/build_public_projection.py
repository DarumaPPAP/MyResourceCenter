from __future__ import annotations

import argparse
import json
import os
import subprocess
import shutil
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from knowledge_index import stable_document_id
from resource_identity import unsafe_url_values
from thumbnail_artifact import validate_thumbnail_asset,stable_thumbnail_path,no_symlink_path
from website_facets import project_approved_facets, website_host
from site_icon import site_icon_path, validate_site_icon
from link_preview import link_preview_path, validate_link_preview
from document_domains import validate_document_domains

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
    return path.suffix == '.png' and validate_thumbnail_asset(path)


def safe_output_destination(path: Path, root: Path) -> bool:
    root_path = Path(os.path.abspath(root))
    target = Path(os.path.abspath(path))
    try:
        relative = target.relative_to(root_path)
    except ValueError:
        return False
    current = root_path
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return False
        try:
            current.resolve().relative_to(root_path.resolve())
        except ValueError:
            return False
    return True


def build(output: Path, *, root=None) -> dict:
    source_root = Path(root) if root is not None else ROOT
    schema = load_json(source_root / "security/public-schema.json" if root is not None else SCHEMA_PATH)
    if schema.get("policy") != "allowlist-only":
        raise RuntimeError("public schema must use allowlist-only policy")

    presentation = load_json(source_root / 'catalog/document-presentation.json')
    taxonomy = load_json(source_root / 'catalog/taxonomy.json')
    domain_registry = taxonomy.get('domains', {})
    domain_registry = set(domain_registry) if isinstance(domain_registry, dict) else set()
    domain_errors = validate_document_domains(presentation, domain_registry)
    if domain_errors:
        raise ValueError('; '.join(domain_errors))

    output.mkdir(parents=True, exist_ok=True)
    counts = {}
    visible_ids = {row['id'] for row in load_manifest_rows(source_root / 'catalog/resources.json')
                   if row.get('visibility', 'public-metadata') == 'public-metadata'}
    for row in load_manifest_rows(source_root / "catalog/websites.json"):
        authors = row.get("authors")
        if authors is not None and not isinstance(authors, list):
            raise ValueError("Website authors must be an array before public projection")
        if isinstance(authors, list) and any(not isinstance(author, str) or not author.strip() for author in authors):
            raise ValueError("Website authors must contain only non-empty text before public projection")
    collection_rules = load_json(source_root / 'catalog/collection-rules.json')


    for name, config in schema["collections"].items():
        if "objectSource" in config:
            source = load_json(source_root / config["objectSource"])
            if name == "website-facets":
                websites = load_manifest_rows(source_root / "catalog/websites.json")
                websites = [row for row in websites if row.get("id") in visible_ids]
                projected = project_approved_facets(websites, source)
            else:
                projected = apply_nested_allowlists(project_row(source, config["publicFields"]), config)
            (output / f"{name}.json").write_text(
                json.dumps(projected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            if name == "website-facets":
                counts[name] = len(projected["sites"]) + len(projected["authors"])
            else:
                counts[name] = sum(
                    len(projected.get(section, {}))
                    for section in ("categories", "domains", "tags", "engines")
                )
            continue

        if "manifest" in config:
            rows = load_manifest_rows(source_root / config["manifest"])
        else:
            rows = load_json(source_root / config["source"])

        public_rows = []
        for row in rows:
            if config.get('kind') and row.get('kind') != config['kind']:
                continue
            if name in {'resources', 'websites', 'repositories'} and row.get('id') not in visible_ids:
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
            if name == "websites":
                host = website_host(row.get("canonicalUrl") or row.get("url") or "")
                icon_relative = site_icon_path(host)
                icon_source = source_root / icon_relative
                if not icon_source.exists() and not icon_source.is_symlink():
                    raise ValueError(f"Missing required Site Icon for public Website host: {host}")
                if icon_source.exists() or icon_source.is_symlink():
                    if not no_symlink_path(icon_source, source_root) or not validate_site_icon(icon_source):
                        raise ValueError("Website Site Icon must be a valid bounded local PNG")
                    icon_destination = output / icon_relative
                    if not safe_output_destination(icon_destination, output):
                        raise ValueError("public Site Icon destination cannot use a symlink or escape output")
                    icon_destination.parent.mkdir(parents=True, exist_ok=True)
                    if not safe_output_destination(icon_destination, output):
                        raise ValueError("public Site Icon destination cannot use a symlink or escape output")
                    temporary = None
                    try:
                        with icon_source.open("rb") as source_file, tempfile.NamedTemporaryFile(dir=icon_destination.parent, delete=False) as handle:
                            temporary = Path(handle.name)
                            shutil.copyfileobj(source_file, handle)
                        os.replace(temporary, icon_destination)
                    finally:
                        if temporary is not None:
                            temporary.unlink(missing_ok=True)
                preview_relative = link_preview_path(row["id"])
                preview_source = source_root / preview_relative
                if preview_source.exists() or preview_source.is_symlink():
                    if not no_symlink_path(preview_source, source_root) or not validate_link_preview(preview_source):
                        raise ValueError("Website Link Preview must be a valid bounded local WebP")
                    preview_destination = output / preview_relative
                    if not safe_output_destination(preview_destination, output):
                        raise ValueError("public Link Preview destination cannot use a symlink or escape output")
                    preview_destination.parent.mkdir(parents=True, exist_ok=True)
                    if not safe_output_destination(preview_destination, output):
                        raise ValueError("public Link Preview destination cannot use a symlink or escape output")
                    temporary = None
                    try:
                        with preview_source.open("rb") as source_file, tempfile.NamedTemporaryFile(dir=preview_destination.parent, delete=False) as handle:
                            temporary = Path(handle.name)
                            shutil.copyfileobj(source_file, handle)
                        os.replace(temporary, preview_destination)
                        item["previewImage"] = preview_relative
                    finally:
                        if temporary is not None:
                            temporary.unlink(missing_ok=True)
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
                    if not stable_thumbnail_path(thumbnail,row['documentId']) or not re.fullmatch(r'assets/generated/documents/DOC-[A-Za-z0-9_-]+\.(?:png|webp)', thumbnail):
                        raise ValueError('thumbnail must use the stable document asset path')
                    source = source_root / thumbnail
                    if not no_symlink_path(source,source_root):
                        raise ValueError('thumbnail artifact missing or outside generated document assets')
                    if not validate_thumbnail_asset(source):
                        raise ValueError('thumbnail must contain a bounded valid PNG/WebP')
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
