from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from build_public_projection import ROOT, SCHEMA_PATH, build, validate_png_asset
from resource_identity import unsafe_url_values
from thumbnail_artifact import validate_thumbnail_asset,no_symlink_path,stable_thumbnail_path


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


def validate(path: Path) -> list[str]:
    schema = load_json(SCHEMA_PATH)
    forbidden = {x.lower() for x in schema.get("forbiddenPrivateFields", [])}
    errors = []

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
            continue

        if not isinstance(data, list):
            errors.append(f"{name} public projection must be an array")
            continue

        if name == "documents":
            allowed.add("id")

        for index, row in enumerate(data):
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
