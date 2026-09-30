from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path

from build_public_projection import ROOT, build
from resource_identity import unsafe_url_values

PATTERN_PATH = ROOT / "security" / "private-field-patterns.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def scan_value(value, path: str, key_patterns, value_patterns, errors):
    if isinstance(value, dict):
        for key, child in value.items():
            for pattern in key_patterns:
                if pattern.search(key):
                    errors.append(f"sensitive key at {path}.{key}")
            scan_value(child, f"{path}.{key}", key_patterns, value_patterns, errors)
        return

    if isinstance(value, list):
        for index, child in enumerate(value):
            scan_value(child, f"{path}[{index}]", key_patterns, value_patterns, errors)
        return

    if isinstance(value, str):
        for name, pattern in value_patterns:
            if pattern.search(value):
                errors.append(f"sensitive value ({name}) at {path}")


def validate(target: Path) -> list[str]:
    config = load_json(PATTERN_PATH)
    key_patterns = [re.compile(pattern) for pattern in config["keyPatterns"]]
    value_patterns = [(item["name"], re.compile(item["pattern"])) for item in config["valuePatterns"]]
    errors = []

    for file in sorted(target.glob("*.json")):
        data = load_json(file)
        if unsafe_url_values(data): errors.append(f'unsafe or credential-bearing URL in {file.name}')
        scan_value(data, file.name, key_patterns, value_patterns, errors)

    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path)
    args = parser.parse_args()

    if args.path:
        errors = validate(args.path)
    else:
        with tempfile.TemporaryDirectory(prefix="mrc-sensitive-") as temp:
            target = Path(temp)
            build(target)
            errors = validate(target)

    if errors:
        print("FAILED: sensitive public data")
        for error in errors:
            print("-", error)
        raise SystemExit(1)

    print("OK: no configured sensitive-data signatures found in public projection")


if __name__ == "__main__":
    main()
