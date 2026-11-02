from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from build_public_projection import ROOT, SCHEMA_PATH, build, validate_png_asset
from resource_identity import unsafe_url_values
from repository_resource import validate_repository
from thumbnail_artifact import validate_thumbnail_asset,no_symlink_path,stable_thumbnail_path
from website_facets import normalize_author, normalize_site_key, website_host
from site_icon import site_icon_path, validate_site_icon
from link_preview import link_preview_path, validate_link_preview
from taxonomy_contract import CANONICAL_TAGS, CATEGORIES
from document_domains import validate_document_domains


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def walk_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_keys(child)


def validate_nested_allowlists(name: str, index: int, row: dict, config: dict) -> list[str]:
    errors: list[str] = []
    for field, fields in config.get("nestedPublicFields", {}).items():
        value = row.get(field)
        if value is None:
            continue
        if not isinstance(value, list):
            errors.append(f"{name}[{index}].{field} must be an array")
            continue
        allowed = set(fields)
        for child_index, child in enumerate(value):
            if not isinstance(child, dict):
                errors.append(f"{name}[{index}].{field}[{child_index}] must be an object")
                continue
            unknown = set(child) - allowed
            if unknown:
                errors.append(
                    f"{name}[{index}].{field}[{child_index}] unknown public fields: {sorted(unknown)}"
                )
    return errors


def validate_website_facets(data: dict, websites: list[dict]) -> list[str]:
    errors: list[str] = []
    if not isinstance(websites, list):
        return ["websites public projection must be an array"]
    if data.get("schemaVersion") != "1.0.0":
        errors.append("website-facets schemaVersion must be 1.0.0")
    site_ids: dict[str, set[str]] = {}
    author_ids: dict[str, set[str]] = {}
    for index, row in enumerate(websites):
        if not isinstance(row, dict):
            errors.append(f"websites[{index}] must be an object")
            continue
        try:
            host = website_host(row.get("canonicalUrl") or row.get("url") or "")
        except ValueError:
            continue
        identity = str(row.get("id") or f"website-{index}")
        site_ids.setdefault(host, set()).add(identity)
        authors = row.get("authors")
        if authors is None:
            authors = []
        seen_authors = set()
        if not isinstance(authors, list):
            errors.append(f"websites[{index}].authors must be an array")
            continue
        for author in authors:
            if not isinstance(author, str) or not author.strip():
                errors.append(f"websites[{index}].authors entries must be non-empty text")
                continue
            try:
                key = normalize_author(author)
            except ValueError:
                continue
            if key not in seen_authors:
                author_ids.setdefault(key, set()).add(identity)
                seen_authors.add(key)
    active = {
        "sites": {key: identities for key, identities in site_ids.items()},
        "authors": {key: identities for key, identities in author_ids.items()},
    }
    for kind, counts in active.items():
        values = data.get(kind)
        if not isinstance(values, list):
            errors.append(f"website-facets {kind} must be an array")
            continue
        seen = set()
        for index, facet in enumerate(values):
            if not isinstance(facet, dict):
                errors.append(f"website-facets {kind}[{index}] must be an object")
                continue
            key = facet.get("key")
            display_name = facet.get("displayName")
            if not isinstance(key, str) or not key or not isinstance(display_name, str) or not display_name.strip():
                errors.append(f"website-facets {kind}[{index}] requires key and displayName")
                continue
            if key in seen:
                errors.append(f"website-facets {kind} contains duplicate key: {key}")
            seen.add(key)
            if key not in counts:
                errors.append(f"website-facets {kind} key is not used by a public Website")
            elif len(counts[key]) <= 3:
                errors.append(f"website-facets {kind} key requires more than three Websites")
            try:
                normalized = normalize_site_key(key) if kind == "sites" else normalize_author(display_name)
            except ValueError:
                normalized = None
            if normalized != key:
                errors.append(f"website-facets {kind}[{index}] key is not normalized")
    return errors


def validate_site_icons(path: Path, websites: list[dict]) -> list[str]:
    errors: list[str] = []
    if not isinstance(websites, list):
        return ["websites public projection must be an array for Site Icons"]
    expected = set()
    for index, row in enumerate(websites):
        if not isinstance(row, dict):
            errors.append(f"websites[{index}] must be an object for Site Icons")
            continue
        try:
            expected.add(site_icon_path(website_host(row.get("canonicalUrl") or row.get("url") or "")))
        except ValueError:
            continue
    icon_root = path / "assets/generated/site-icons"
    if icon_root.is_symlink():
        return ["Site Icon directory cannot be a symlink"]
    if not icon_root.exists():
        return errors + [f"missing public Site Icon: {name}" for name in sorted(expected)]
    present = {asset.relative_to(path).as_posix() for asset in icon_root.rglob("*") if asset.is_file()}
    errors.extend(f"missing public Site Icon: {name}" for name in sorted(expected - present))
    for asset in icon_root.rglob("*"):
        if asset.is_dir() and not asset.is_symlink():
            continue
        try:
            relative = asset.relative_to(path).as_posix()
        except ValueError:
            errors.append("Site Icon path escapes the public output")
            continue
        if relative not in expected:
            errors.append(f"unreferenced public Site Icon asset: {relative}")
        if not no_symlink_path(asset, path) or not validate_site_icon(asset):
            errors.append(f"invalid bounded public Site Icon: {relative}")
    return errors


def validate_link_previews(path: Path, websites: list[dict]) -> list[str]:
    errors: list[str] = []
    if not isinstance(websites, list):
        return ["websites public projection must be an array for Link Previews"]
    expected = set()
    for index, row in enumerate(websites):
        if not isinstance(row, dict):
            errors.append(f"websites[{index}] must be an object for Link Previews")
            continue
        preview = row.get("previewImage")
        if preview is None:
            continue
        try:
            stable = link_preview_path(row.get("id"))
        except ValueError:
            errors.append(f"websites[{index}].previewImage requires a stable Website resource ID")
            continue
        if preview != stable:
            errors.append(f"websites[{index}].previewImage must use the stable Link Preview path")
            continue
        asset = path / preview
        if not no_symlink_path(asset, path) or not validate_link_preview(asset):
            errors.append(f"websites[{index}].previewImage is not a valid bounded local WebP")
            continue
        expected.add(preview)

    preview_root = path / "assets/generated/link-previews"
    if preview_root.is_symlink():
        return errors + ["Link Preview directory cannot be a symlink"]
    if not preview_root.exists():
        return errors
    for asset in preview_root.rglob("*"):
        if asset.is_dir() and not asset.is_symlink():
            continue
        try:
            relative = asset.relative_to(path).as_posix()
        except ValueError:
            errors.append("Link Preview path escapes the public output")
            continue
        if relative not in expected:
            errors.append(f"unreferenced public Link Preview asset: {relative}")
        if not no_symlink_path(asset, path) or not validate_link_preview(asset):
            errors.append(f"invalid bounded public Link Preview: {relative}")
    return errors


def validate(path: Path) -> list[str]:
    schema = load_json(SCHEMA_PATH)
    forbidden = {x.lower() for x in schema.get("forbiddenPrivateFields", [])}
    errors = []
    taxonomy_path = path / "taxonomy.json"
    if taxonomy_path.is_file():
        public_taxonomy = load_json(taxonomy_path)
        public_domains = public_taxonomy.get("domains", {}) if isinstance(public_taxonomy, dict) else {}
        domain_registry = set(public_domains) if isinstance(public_domains, dict) else set()
    else:
        domain_registry = set()

    for name, config in schema["collections"].items():
        target = path / f"{name}.json"
        if not target.exists():
            errors.append(f"missing public collection: {target}")
            continue

        data = load_json(target)
        if unsafe_url_values(data): errors.append(f'{name}: unsafe or credential-bearing public URL')
        allowed = set(config["publicFields"])

        if "objectSource" in config:
            if not isinstance(data, dict):
                errors.append(f"{name} public projection must be an object")
                continue
            unknown = set(data) - allowed
            if unknown:
                errors.append(f"{name} unknown public fields: {sorted(unknown)}")
            for key in walk_keys(data):
                if key.lower() in forbidden:
                    errors.append(f"{name} forbidden private field: {key}")
            errors.extend(validate_nested_allowlists(name, 0, data, config))
            if name == "website-facets":
                websites_path = path / "websites.json"
                websites = load_json(websites_path) if websites_path.is_file() else []
                errors.extend(validate_website_facets(data, websites))
            continue

        if not isinstance(data, list):
            errors.append(f"{name} public projection must be an array")
            continue

        if name == "document-presentation":
            errors.extend(validate_document_domains(data, domain_registry, all_approved=True))

        if name == "documents":
            allowed.add("id")

        for index, row in enumerate(data):
            if not isinstance(row, dict):
                errors.append(f"{name}[{index}] must be an object")
                continue
            unknown = set(row) - allowed
            if unknown:
                errors.append(f"{name}[{index}] unknown public fields: {sorted(unknown)}")
            errors.extend(validate_nested_allowlists(name, index, row, config))
            if name == 'document-presentation' and row.get('thumbnail'):
                asset=path/row['thumbnail']
                if not stable_thumbnail_path(row['thumbnail'],row.get('documentId')) or not no_symlink_path(asset,path) or not validate_thumbnail_asset(asset):
                    errors.append(f'{name}[{index}]: invalid PNG/WebP artifact')
            for key in walk_keys(row):
                if key.lower() in forbidden:
                    errors.append(f"{name}[{index}] forbidden private field: {key}")

    repositories_path=path/'repositories.json'
    if repositories_path.is_file():
        repositories=load_json(repositories_path)
        resources={row.get('id'):row for row in load_json(path/'resources.json') if isinstance(row,dict)}
        seen=set()
        for row in repositories:
            if not isinstance(row,dict): continue
            errors.extend(validate_repository(row,load_json(ROOT/'catalog/schema-v1.2.json'),load_json(path/'taxonomy.json')))
            if row.get('id') in seen: errors.append('duplicate public repository ID')
            seen.add(row.get('id'))
            resource=resources.get(row.get('id'))
            if not resource or resource.get('kind')!='repository': errors.append('public repository Resource mismatch')
            elif any(row.get(key)!=resource.get(key) for key in ('title','url','canonicalUrl','tags','topics','reviewState','useState')):
                errors.append('public Repository/Resource field mismatch')
        if seen!={rid for rid,row in resources.items() if row.get('kind')=='repository'}:
            errors.append('public Repository coverage mismatch')

    websites_path = path / "websites.json"
    if websites_path.is_file():
        websites = load_json(websites_path)
        errors.extend(validate_site_icons(path, websites))
        errors.extend(validate_link_previews(path, websites))
        taxonomy_path = path / "taxonomy.json"
        if taxonomy_path.is_file() and isinstance(websites, list):
            taxonomy = load_json(taxonomy_path)
            categories = taxonomy.get("categories", {})
            tags = taxonomy.get("tags", {})
            if not isinstance(categories, dict): categories = {}
            if not isinstance(tags, dict): tags = {}
            if set(categories) != CATEGORIES:
                errors.append("public taxonomy categories must be exactly Tech and Idea")
            if set(tags) != set(CANONICAL_TAGS):
                errors.append("public taxonomy must contain the exact 50 flat canonical tags")
            for key, entry in tags.items():
                if not isinstance(entry, dict) or set(entry) != {"displayName", "aliases"} or entry.get("displayName") != key or entry.get("aliases") != []:
                    errors.append(f"public taxonomy tag {key} is not a flat v2 entry")
            for index, row in enumerate(websites):
                if not isinstance(row, dict):
                    continue
                if not isinstance(row.get("category"), str) or row.get("category") not in CATEGORIES:
                    errors.append(f"websites[{index}] has invalid Category")
                if not isinstance(row.get("tags"), list) or any(not isinstance(tag,str) or tag not in tags for tag in row.get("tags", [])):
                    errors.append(f"websites[{index}] has a non-canonical Tag")
            resources_path = path / "resources.json"
            if resources_path.is_file():
                resources = {row.get("id"): row for row in load_json(resources_path) if isinstance(row, dict)}
                for row in websites:
                    if not isinstance(row, dict):
                        continue
                    resource = resources.get(row.get("id"))
                    if not resource or resource.get("category") != row.get("category") or resource.get("tags") != row.get("tags"):
                        errors.append(f"{row.get('id')}: public Website/Resource Category or Tag mismatch")

    manifest = path / "manifest.json"
    if not manifest.exists():
        errors.append("missing public build manifest")
    else:
        data = load_json(manifest)
        required = {"schemaVersion", "sourceCommit", "generatedAt", "counts"}
        missing = required - set(data)
        if missing:
            errors.append(f"manifest missing fields: {sorted(missing)}")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path)
    args = parser.parse_args()

    if args.path:
        target = args.path
        errors = validate(target)
    else:
        with tempfile.TemporaryDirectory(prefix="mrc-public-") as temp:
            target = Path(temp)
            build(target)
            errors = validate(target)

    if errors:
        print("FAILED: public boundary")
        for error in errors:
            print("-", error)
        raise SystemExit(1)

    print("OK: public boundary is allowlist-only and private fields are excluded")


if __name__ == "__main__":
    main()
