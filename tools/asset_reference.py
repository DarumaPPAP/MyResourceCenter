from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "Asset"
CATALOG_PATH = ROOT / "catalog" / "assets.json"

UNITY_PIPELINES = ("Common", "Builtin", "URP", "HDRP")
TOP_LEVEL_CATEGORIES = ("Unity", "Unreal", "GPU")
AI_ACCESS_STATES = ("allowed", "metadata_only", "blocked", "unknown")
GIT_STORAGE_STATES = ("full", "metadata_only", "manual")

IGNORED_DIR_NAMES = {
    ".git",
    ".mrc",
    ".vs",
    "__pycache__",
    "Library",
    "Temp",
    "Obj",
    "Logs",
    "UserSettings",
    "Binaries",
    "Intermediate",
    "Saved",
    "node_modules",
}

SOURCE_EXTENSIONS = {
    ".cs",
    ".uxml",
    ".uss",
    ".shader",
    ".compute",
    ".hlsl",
    ".hlsli",
    ".glsl",
    ".vert",
    ".frag",
    ".comp",
    ".cpp",
    ".cc",
    ".c",
    ".h",
    ".hpp",
    ".cu",
    ".cuh",
    ".usf",
    ".ush",
    ".uplugin",
    ".uproject",
    ".build.cs",
    ".target.cs",
    ".json",
    ".md",
    ".txt",
}

ARCHIVE_EXTENSIONS = {".zip", ".7z", ".rar", ".unitypackage", ".tar", ".gz"}

EDITOR_WINDOW_RE = re.compile(
    r"\bclass\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?:UnityEditor\.)?EditorWindow\b"
)

MAX_TEXT_SCAN_BYTES = 2 * 1024 * 1024
MAX_SOURCE_HASH_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True)
class AssetIdentity:
    category: str
    name: str
    relative_path: str
    pipeline: str | None = None


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _relative_parts(asset_path: Path, root: Path) -> tuple[str, ...]:
    resolved_root = root.resolve()
    resolved_asset = asset_path.resolve()
    try:
        relative = resolved_asset.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"asset path must be inside repository root: {asset_path}") from exc
    return relative.parts


def parse_asset_identity(asset_path: Path, root: Path = ROOT) -> AssetIdentity:
    parts = _relative_parts(asset_path, root)
    if not parts or parts[0] != "Asset":
        raise ValueError("asset path must start with Asset/")

    if len(parts) >= 2 and parts[1] == "Unity":
        if len(parts) != 4:
            raise ValueError(
                "Unity asset must be registered as Asset/Unity/<Common|Builtin|URP|HDRP>/<AssetName>"
            )
        pipeline = parts[2]
        if pipeline not in UNITY_PIPELINES:
            raise ValueError(f"unsupported Unity pipeline directory: {pipeline}")
        name = parts[3]
        if not name or name.startswith("."):
            raise ValueError("asset name must be a visible directory name")
        return AssetIdentity(
            category="Unity",
            pipeline=pipeline,
            name=name,
            relative_path="/".join(parts),
        )

    if len(parts) == 3 and parts[1] in {"Unreal", "GPU"}:
        name = parts[2]
        if not name or name.startswith("."):
            raise ValueError("asset name must be a visible directory name")
        return AssetIdentity(
            category=parts[1],
            name=name,
            relative_path="/".join(parts),
        )

    raise ValueError(
        "asset must be registered as Asset/Unity/<Pipeline>/<AssetName>, "
        "Asset/Unreal/<AssetName>, or Asset/GPU/<AssetName>"
    )


def iter_asset_roots(root: Path = ROOT) -> list[Path]:
    asset_root = root / "Asset"
    candidates: list[Path] = []

    for pipeline in UNITY_PIPELINES:
        parent = asset_root / "Unity" / pipeline
        if parent.is_dir():
            candidates.extend(
                path for path in parent.iterdir()
                if path.is_dir() and not path.name.startswith(".")
            )

    for category in ("Unreal", "GPU"):
        parent = asset_root / category
        if parent.is_dir():
            candidates.extend(
                path for path in parent.iterdir()
                if path.is_dir() and not path.name.startswith(".")
            )

    return sorted(candidates, key=lambda path: path.as_posix().casefold())


def _is_ignored(relative_path: Path) -> bool:
    return any(part in IGNORED_DIR_NAMES for part in relative_path.parts)


def _compound_suffix(path: Path) -> str:
    lower = path.name.casefold()
    for suffix in (".build.cs", ".target.cs"):
        if lower.endswith(suffix):
            return suffix
    return path.suffix.casefold()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_text_candidate(path: Path, size: int) -> str:
    if size > MAX_TEXT_SCAN_BYTES:
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def scan_asset(asset_path: Path, root: Path = ROOT) -> tuple[dict, dict]:
    identity = parse_asset_identity(asset_path, root)
    if not asset_path.is_dir():
        raise ValueError(f"asset root must be a directory: {asset_path}")

    extension_counts: dict[str, int] = {}
    editor_windows: set[str] = set()
    archives: list[str] = []
    source_hashes: dict[str, str] = {}
    fingerprint_records: list[str] = []
    total_files = 0
    total_bytes = 0

    detected = {
        "editorExtension": False,
        "uiToolkit": False,
        "imgui": False,
        "shaderCode": False,
        "computeShader": False,
        "unrealPlugin": False,
        "unrealProject": False,
        "cuda": False,
        "vulkan": False,
        "directX": False,
    }

    for path in sorted(asset_path.rglob("*"), key=lambda item: item.as_posix().casefold()):
        if not path.is_file():
            continue
        relative = path.relative_to(asset_path)
        if _is_ignored(relative):
            continue

        try:
            size = path.stat().st_size
        except OSError:
            continue

        total_files += 1
        total_bytes += size
        suffix = _compound_suffix(path)
        extension_counts[suffix or "<no_ext>"] = extension_counts.get(suffix or "<no_ext>", 0) + 1

        relative_text = relative.as_posix()
        lower_name = path.name.casefold()

        if suffix in ARCHIVE_EXTENSIONS or lower_name.endswith(".tar.gz"):
            archives.append(relative_text)

        if suffix == ".cs":
            text = _read_text_candidate(path, size)
            for match in EDITOR_WINDOW_RE.finditer(text):
                editor_windows.add(match.group("name"))
            if "UnityEditor" in text or "[MenuItem(" in text:
                detected["editorExtension"] = True
            if "VisualElement" in text or "CreateGUI(" in text:
                detected["uiToolkit"] = True
            if "OnGUI(" in text or "EditorGUILayout." in text or "GUILayout." in text:
                detected["imgui"] = True

        if suffix in {".uxml", ".uss"}:
            detected["uiToolkit"] = True
        if suffix in {".shader", ".hlsl", ".hlsli", ".glsl", ".vert", ".frag", ".usf", ".ush"}:
            detected["shaderCode"] = True
        if suffix in {".compute", ".comp"}:
            detected["shaderCode"] = True
            detected["computeShader"] = True
        if suffix == ".uplugin":
            detected["unrealPlugin"] = True
        if suffix == ".uproject":
            detected["unrealProject"] = True
        if suffix in {".cu", ".cuh"}:
            detected["cuda"] = True

        casefold_path = relative_text.casefold()
        if "vulkan" in casefold_path or suffix in {".vert", ".frag", ".comp"}:
            detected["vulkan"] = True
        if "directx" in casefold_path or "dx12" in casefold_path or "d3d12" in casefold_path:
            detected["directX"] = True

        if suffix in SOURCE_EXTENSIONS and size <= MAX_SOURCE_HASH_BYTES:
            try:
                source_hash = _sha256_file(path)
                source_hashes[relative_text] = source_hash
                fingerprint_records.append(f"{relative_text}\0{size}\0sha256:{source_hash}")
            except OSError:
                fingerprint_records.append(f"{relative_text}\0{size}\0unreadable")
        else:
            fingerprint_records.append(f"{relative_text}\0{size}")

    root_digest = hashlib.sha256()
    for record in fingerprint_records:
        root_digest.update(record.encode("utf-8", errors="replace"))
        root_digest.update(b"\n")

    inventory = {
        "schemaVersion": "1.0.0",
        "assetPath": identity.relative_path,
        "category": identity.category,
        "pipeline": identity.pipeline,
        "totalFiles": total_files,
        "totalBytes": total_bytes,
        "filesByExtension": dict(sorted(extension_counts.items())),
        "archives": sorted(archives),
        "detected": detected,
        "editorWindows": sorted(editor_windows),
    }
    fingerprint = {
        "schemaVersion": "1.0.0",
        "algorithm": "sha256",
        "assetPath": identity.relative_path,
        "assetFingerprint": root_digest.hexdigest(),
        "sourceFiles": dict(sorted(source_hashes.items())),
    }
    return inventory, fingerprint


def load_catalog(catalog_path: Path = CATALOG_PATH) -> dict:
    if not catalog_path.exists():
        return {"schemaVersion": "1.0.0", "assets": []}
    data = load_json(catalog_path)
    if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
        raise ValueError(f"invalid asset catalog: {catalog_path}")
    return data


def _new_asset_id(category: str) -> str:
    return f"AST-{category.upper()}-{uuid.uuid4().hex[:12].upper()}"


def register_asset(
    asset_path: Path,
    *,
    root: Path = ROOT,
    catalog_path: Path | None = None,
    ai_access: str = "unknown",
    git_storage: str = "manual",
) -> dict:
    if ai_access not in AI_ACCESS_STATES:
        raise ValueError(f"unsupported ai access state: {ai_access}")
    if git_storage not in GIT_STORAGE_STATES:
        raise ValueError(f"unsupported git storage state: {git_storage}")

    identity = parse_asset_identity(asset_path, root)
    inventory, fingerprint = scan_asset(asset_path, root)

    mrc_dir = asset_path / ".mrc"
    existing_metadata_path = mrc_dir / "asset.json"
    existing = load_json(existing_metadata_path) if existing_metadata_path.exists() else {}
    asset_id = existing.get("id") if isinstance(existing.get("id"), str) else _new_asset_id(identity.category)

    metadata = {
        "schemaVersion": "1.0.0",
        "id": asset_id,
        "name": identity.name,
        "category": identity.category,
        "path": identity.relative_path,
        "reviewState": existing.get("reviewState", "Triaged"),
        "useState": existing.get("useState", "Reference"),
        "confidence": existing.get("confidence", "Unverified"),
        "freshness": existing.get("freshness", "Current"),
        "analysisPolicy": {
            "aiAccess": ai_access if ai_access != "unknown" else existing.get("analysisPolicy", {}).get("aiAccess", "unknown")
        },
        "storagePolicy": {
            "git": git_storage if git_storage != "manual" else existing.get("storagePolicy", {}).get("git", "manual")
        },
        "fingerprint": fingerprint["assetFingerprint"],
        "inventorySummary": {
            "totalFiles": inventory["totalFiles"],
            "totalBytes": inventory["totalBytes"],
            "detected": inventory["detected"],
            "editorWindows": inventory["editorWindows"],
        },
    }
    if identity.category == "Unity":
        metadata["unity"] = {"pipeline": identity.pipeline}

    write_json(mrc_dir / "asset.json", metadata)
    write_json(mrc_dir / "inventory.json", inventory)
    write_json(mrc_dir / "fingerprint.json", fingerprint)

    effective_catalog_path = catalog_path or (root / "catalog" / "assets.json")
    catalog = load_catalog(effective_catalog_path)

    duplicate = next(
        (
            item
            for item in catalog["assets"]
            if item.get("id") == asset_id or item.get("path") == identity.relative_path
        ),
        None,
    )
    if duplicate is None:
        catalog["assets"].append(metadata)
    else:
        duplicate.clear()
        duplicate.update(metadata)

    catalog["assets"] = sorted(
        catalog["assets"],
        key=lambda item: (str(item.get("category", "")), str(item.get("path", "")).casefold()),
    )
    write_json(effective_catalog_path, catalog)
    return metadata


def validate_catalog(data: dict, root: Path = ROOT, check_paths: bool = True) -> list[str]:
    errors: list[str] = []
    if data.get("schemaVersion") != "1.0.0":
        errors.append("catalog schemaVersion must be 1.0.0")
    assets = data.get("assets")
    if not isinstance(assets, list):
        return errors + ["catalog assets must be an array"]

    seen_ids: set[str] = set()
    seen_paths: set[str] = set()

    for index, asset in enumerate(assets):
        label = f"assets[{index}]"
        if not isinstance(asset, dict):
            errors.append(f"{label} must be an object")
            continue

        asset_id = asset.get("id")
        path_text = asset.get("path")
        category = asset.get("category")
        name = asset.get("name")

        if not isinstance(asset_id, str) or not asset_id.startswith("AST-"):
            errors.append(f"{label}.id must start with AST-")
        elif asset_id in seen_ids:
            errors.append(f"duplicate asset id: {asset_id}")
        else:
            seen_ids.add(asset_id)

        if not isinstance(path_text, str):
            errors.append(f"{label}.path must be a string")
            continue
        if path_text in seen_paths:
            errors.append(f"duplicate asset path: {path_text}")
        seen_paths.add(path_text)

        try:
            identity = parse_asset_identity(root / Path(path_text), root)
        except ValueError as exc:
            errors.append(f"{label}.path invalid: {exc}")
            continue

        if category != identity.category:
            errors.append(f"{label}.category does not match path")
        if name != identity.name:
            errors.append(f"{label}.name does not match path")

        if identity.category == "Unity":
            unity = asset.get("unity")
            pipeline = unity.get("pipeline") if isinstance(unity, dict) else None
            if pipeline != identity.pipeline:
                errors.append(f"{label}.unity.pipeline does not match path")
        elif "unity" in asset:
            errors.append(f"{label}.unity is only valid for Unity assets")

        analysis_policy = asset.get("analysisPolicy", {})
        ai_access = analysis_policy.get("aiAccess") if isinstance(analysis_policy, dict) else None
        if ai_access not in AI_ACCESS_STATES:
            errors.append(f"{label}.analysisPolicy.aiAccess is invalid")

        storage_policy = asset.get("storagePolicy", {})
        git_state = storage_policy.get("git") if isinstance(storage_policy, dict) else None
        if git_state not in GIT_STORAGE_STATES:
            errors.append(f"{label}.storagePolicy.git is invalid")

        if check_paths and not (root / path_text).is_dir():
            git_state = storage_policy.get("git") if isinstance(storage_policy, dict) else None
            if git_state == "full":
                errors.append(f"{label}.path is missing but storagePolicy.git=full: {path_text}")

    return errors
