from __future__ import annotations

import json
import re
from pathlib import Path

from asset_reference import ROOT

ANALYSIS_ROOT = ROOT / "sources" / "asset-analysis"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def validate(root: Path = ANALYSIS_ROOT) -> list[str]:
    errors: list[str] = []
    if not root.exists():
        return errors

    for path in sorted(root.rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: unreadable JSON: {exc}")
            continue

        label = path.as_posix()
        if not isinstance(data, dict):
            errors.append(f"{label}: analysis must be an object")
            continue
        if data.get("schemaVersion") != "1.0.0":
            errors.append(f"{label}: schemaVersion must be 1.0.0")
        if not str(data.get("analysisId", "")).startswith("ANA-"):
            errors.append(f"{label}: analysisId must start with ANA-")
        if not str(data.get("assetId", "")).startswith("AST-"):
            errors.append(f"{label}: assetId must start with AST-")
        if data.get("profile") != "ui-layout":
            errors.append(f"{label}: unsupported profile")
        target = data.get("target")
        if not isinstance(target, dict) or not target.get("name") or not target.get("source"):
            errors.append(f"{label}: target name/source required")
        evidence = data.get("evidenceFiles")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{label}: evidenceFiles must be a non-empty array")
        else:
            for index, item in enumerate(evidence):
                if not isinstance(item, dict) or not item.get("path"):
                    errors.append(f"{label}: evidenceFiles[{index}].path required")
                    continue
                digest = item.get("sha256")
                if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                    errors.append(f"{label}: evidenceFiles[{index}].sha256 invalid")

        forbidden = {"rawSource", "sourceText", "rawContent", "fileContent"}
        leaked = sorted(forbidden.intersection(data))
        if leaked:
            errors.append(f"{label}: raw source fields are forbidden: {', '.join(leaked)}")

    return errors


def main() -> None:
    errors = validate()
    if errors:
        print("FAILED")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print("OK: Asset analysis cache validation")


if __name__ == "__main__":
    main()
