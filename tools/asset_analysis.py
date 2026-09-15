from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from asset_reference import (
    CATALOG_PATH,
    IGNORED_DIR_NAMES,
    ROOT,
    load_catalog,
    load_json,
    write_json,
)

ANALYSIS_ROOT = ROOT / "sources" / "asset-analysis"
SUPPORTED_PROFILES = ("ui-layout",)

EDITOR_WINDOW_DECL_RE = re.compile(
    r"\bclass\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?:UnityEditor\.)?EditorWindow\b"
)
PATH_LITERAL_RE = re.compile(
    r'["\'](?P<path>[^"\']+\.(?:uxml|uss))["\']',
    re.IGNORECASE,
)

UI_SIGNALS = {
    "splitView": ("TwoPaneSplitView", "SplitView"),
    "toolbar": ("Toolbar", "EditorToolbar"),
    "search": ("ToolbarSearchField", "SearchField"),
    "tree": ("TreeView", "MultiColumnTreeView"),
    "list": ("ListView", "MultiColumnListView"),
    "scroll": ("ScrollView",),
    "foldout": ("Foldout",),
    "tabs": ("TabView", "ToolbarToggle"),
    "inspector": ("InspectorElement", "PropertyField"),
}


class AssetAnalysisError(RuntimeError):
    pass


class AssetNotFoundError(AssetAnalysisError):
    pass


class AmbiguousAssetError(AssetAnalysisError):
    pass


class AnalysisPolicyError(AssetAnalysisError):
    pass


class TargetNotFoundError(AssetAnalysisError):
    pass


def _casefold(value: object) -> str:
    return str(value or "").casefold()


def resolve_asset(query: str, *, catalog_path: Path = CATALOG_PATH) -> dict:
    catalog = load_catalog(catalog_path)
    needle = query.strip()
    if not needle:
        raise AssetNotFoundError("asset query must not be empty")

    assets = [item for item in catalog["assets"] if isinstance(item, dict)]
    exact = [
        item
        for item in assets
        if needle == item.get("id")
        or _casefold(needle) == _casefold(item.get("path"))
        or _casefold(needle) == _casefold(item.get("name"))
    ]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        paths = ", ".join(sorted(str(item.get("path")) for item in exact))
        raise AmbiguousAssetError(f"asset query is ambiguous: {needle}: {paths}")

    partial = [
        item
        for item in assets
        if _casefold(needle) in _casefold(item.get("name"))
        or _casefold(needle) in _casefold(item.get("path"))
    ]
    if len(partial) == 1:
        return partial[0]
    if len(partial) > 1:
        paths = ", ".join(sorted(str(item.get("path")) for item in partial))
        raise AmbiguousAssetError(f"asset query is ambiguous: {needle}: {paths}")
    raise AssetNotFoundError(f"asset not found: {needle}")


def require_ai_analysis_allowed(asset: dict) -> None:
    policy = asset.get("analysisPolicy", {})
    access = policy.get("aiAccess") if isinstance(policy, dict) else None
    if access != "allowed":
        raise AnalysisPolicyError(
            f"{asset.get('id', '<unknown>')} aiAccess={access!r}; deep analysis requires aiAccess='allowed'"
        )


def asset_root(asset: dict, *, root: Path = ROOT) -> Path:
    path = asset.get("path")
    if not isinstance(path, str) or not path:
        raise AssetAnalysisError("asset path is missing")
    resolved = root / path
    if not resolved.is_dir():
        raise AssetAnalysisError(f"asset root is unavailable locally: {path}")
    return resolved


def _ignored(relative: Path) -> bool:
    return any(part in IGNORED_DIR_NAMES for part in relative.parts)


def _iter_files(base: Path, suffixes: set[str] | None = None):
    for path in sorted(base.rglob("*"), key=lambda item: item.as_posix().casefold()):
        if not path.is_file():
            continue
        relative = path.relative_to(base)
        if _ignored(relative):
            continue
        if suffixes is not None and path.suffix.casefold() not in suffixes:
            continue
        yield path


def _read_text(path: Path, limit: int = 2 * 1024 * 1024) -> str:
    try:
        if path.stat().st_size > limit:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def load_inventory(asset: dict, *, root: Path = ROOT) -> dict:
    path = asset_root(asset, root=root) / ".mrc" / "inventory.json"
    if path.exists():
        return load_json(path)
    return {
        "editorWindows": list(asset.get("inventorySummary", {}).get("editorWindows", [])),
        "detected": dict(asset.get("inventorySummary", {}).get("detected", {})),
    }


def discover_editor_windows(asset: dict, *, root: Path = ROOT) -> list[dict]:
    base = asset_root(asset, root=root)
    windows: list[dict] = []
    for path in _iter_files(base, {".cs"}):
        text = _read_text(path)
        if not text:
            continue
        for match in EDITOR_WINDOW_DECL_RE.finditer(text):
            windows.append(
                {
                    "name": match.group("name"),
                    "source": path.relative_to(base).as_posix(),
                }
            )
    return sorted(windows, key=lambda item: (item["name"].casefold(), item["source"].casefold()))


def resolve_editor_window(asset: dict, target: str, *, root: Path = ROOT) -> dict:
    candidates = discover_editor_windows(asset, root=root)
    needle = target.strip().casefold()
    exact = [item for item in candidates if item["name"].casefold() == needle]
    if len(exact) == 1:
        return exact[0]
    partial = [item for item in candidates if needle in item["name"].casefold()]
    if len(partial) == 1:
        return partial[0]
    if not exact and not partial:
        names = ", ".join(item["name"] for item in candidates) or "<none>"
        raise TargetNotFoundError(f"EditorWindow target not found: {target}; candidates: {names}")
    choices = exact or partial
    raise TargetNotFoundError(
        f"EditorWindow target is ambiguous: {target}; matches: "
        + ", ".join(item["name"] for item in choices)
    )


def _related_ui_files(base: Path, source_rel: str, source_text: str) -> list[Path]:
    source_path = base / source_rel
    candidates: dict[str, Path] = {}
    ui_files = list(_iter_files(base, {".uxml", ".uss"}))

    for match in PATH_LITERAL_RE.finditer(source_text):
        literal = match.group("path").replace("\\", "/")
        literal_name = Path(literal).name.casefold()
        for path in ui_files:
            if path.name.casefold() == literal_name or path.relative_to(base).as_posix().casefold() == literal.casefold():
                candidates[path.relative_to(base).as_posix()] = path

    stem = source_path.stem.casefold()
    for path in ui_files:
        rel = path.relative_to(base)
        if path.stem.casefold() == stem or stem in path.stem.casefold():
            candidates[rel.as_posix()] = path

    for path in source_path.parent.glob("*"):
        if path.is_file() and path.suffix.casefold() in {".uxml", ".uss"}:
            candidates[path.relative_to(base).as_posix()] = path

    return [candidates[key] for key in sorted(candidates)]


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _signal_hits(texts: list[str]) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {}
    joined = "\n".join(texts)
    for key, tokens in UI_SIGNALS.items():
        matched = sorted({token for token in tokens if token in joined})
        if matched:
            hits[key] = matched
    return hits


def _infer_layout_pattern(signals: dict[str, list[str]], ui_system: str) -> str:
    if "splitView" in signals and ("tree" in signals or "list" in signals):
        return "MASTER_DETAIL"
    if "splitView" in signals:
        return "SPLIT_VIEW"
    if "tree" in signals or "list" in signals:
        return "NAVIGATION_CONTENT"
    if "toolbar" in signals:
        return "TOOLBAR_CONTENT"
    if ui_system == "IMGUI":
        return "IMGUI_WINDOW"
    return "CUSTOM"


def _analysis_cache_path(asset: dict, target: str, profile: str, *, analysis_root: Path = ANALYSIS_ROOT) -> Path:
    safe_target = re.sub(r"[^A-Za-z0-9_.-]+", "-", target).strip("-") or "target"
    return analysis_root / str(asset["id"]) / profile / f"{safe_target}.json"


def analyze_ui_layout(
    asset: dict,
    target: str,
    *,
    root: Path = ROOT,
    analysis_root: Path | None = None,
    force: bool = False,
) -> dict:
    if asset.get("category") != "Unity":
        raise AssetAnalysisError("ui-layout profile currently supports Unity assets only")
    require_ai_analysis_allowed(asset)

    base = asset_root(asset, root=root)
    resolved_target = resolve_editor_window(asset, target, root=root)
    source_path = base / resolved_target["source"]
    source_text = _read_text(source_path)
    if not source_text:
        raise AssetAnalysisError(f"target source is unreadable or too large: {resolved_target['source']}")

    related = _related_ui_files(base, resolved_target["source"], source_text)
    read_set = [source_path, *related]
    texts = [source_text, *[_read_text(path) for path in related]]
    joined = "\n".join(texts)

    ui_toolkit = any(
        token in joined
        for token in ("CreateGUI(", "VisualElement", "VisualTreeAsset", "<ui:UXML", "<UXML")
    ) or any(path.suffix.casefold() in {".uxml", ".uss"} for path in related)
    imgui = any(token in source_text for token in ("OnGUI(", "EditorGUILayout.", "GUILayout."))
    ui_system = "Hybrid" if ui_toolkit and imgui else "UI Toolkit" if ui_toolkit else "IMGUI" if imgui else "Unknown"

    signals = _signal_hits(texts)
    evidence = []
    key_records = []
    for path in read_set:
        rel = path.relative_to(base).as_posix()
        digest = _hash_file(path)
        evidence.append({"path": rel, "sha256": digest})
        key_records.append(f"{rel}\0{digest}")

    cache_payload = "\n".join(
        [str(asset["id"]), "ui-layout", resolved_target["name"], *sorted(key_records)]
    )
    analysis_key = hashlib.sha256(cache_payload.encode("utf-8")).hexdigest()

    effective_analysis_root = analysis_root or (root / "sources" / "asset-analysis")
    cache_path = _analysis_cache_path(
        asset, resolved_target["name"], "ui-layout", analysis_root=effective_analysis_root
    )
    if cache_path.exists() and not force:
        cached = load_json(cache_path)
        if cached.get("analysisKey") == analysis_key:
            return {**cached, "cacheStatus": "HIT"}

    recommendations = []
    if "splitView" in signals:
        recommendations.append("Preserve the split-pane information architecture when it fits the target workflow.")
    if "search" in signals:
        recommendations.append("Treat search as a first-class navigation control rather than an afterthought.")
    if "tree" in signals or "list" in signals:
        recommendations.append("Reuse the navigation pattern, but choose virtualization based on target data volume.")
    if ui_system in {"UI Toolkit", "Hybrid"}:
        recommendations.append("Prefer reproducing the pattern with UI Toolkit instead of copying source implementation.")

    result = {
        "schemaVersion": "1.0.0",
        "analysisId": f"ANA-{hashlib.sha256((str(asset['id']) + resolved_target['name'] + 'ui-layout').encode()).hexdigest()[:16].upper()}",
        "analysisKey": analysis_key,
        "assetId": asset["id"],
        "assetName": asset.get("name"),
        "assetPath": asset.get("path"),
        "profile": "ui-layout",
        "target": {
            "type": "EditorWindow",
            "name": resolved_target["name"],
            "source": resolved_target["source"],
        },
        "uiSystem": ui_system,
        "layoutPattern": _infer_layout_pattern(signals, ui_system),
        "signals": signals,
        "evidenceFiles": evidence,
        "recommendedReadSet": [item["path"] for item in evidence],
        "recommendations": recommendations,
        "constraints": [
            "Reference findings are design evidence, not permission to copy implementation.",
            "Do not persist raw asset source in the analysis cache.",
            "Compare the reference pattern with the current target tool before adopting it.",
        ],
    }
    write_json(cache_path, result)
    return {**result, "cacheStatus": "MISS"}


def analyze_asset(
    query: str,
    *,
    target: str,
    profile: str = "ui-layout",
    root: Path = ROOT,
    catalog_path: Path | None = None,
    analysis_root: Path | None = None,
    force: bool = False,
) -> dict:
    if profile not in SUPPORTED_PROFILES:
        raise AssetAnalysisError(f"unsupported analysis profile: {profile}")
    asset = resolve_asset(query, catalog_path=catalog_path or (root / "catalog" / "assets.json"))
    if profile == "ui-layout":
        return analyze_ui_layout(
            asset,
            target,
            root=root,
            analysis_root=analysis_root,
            force=force,
        )
    raise AssetAnalysisError(f"unsupported analysis profile: {profile}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Resolve a registered Asset and run policy-gated Just-In-Time reference analysis."
    )
    parser.add_argument("asset", help="Asset ID, exact name, path, or unambiguous name fragment.")
    parser.add_argument("--target", required=True, help="Analysis target, e.g. an EditorWindow class name.")
    parser.add_argument("--profile", choices=SUPPORTED_PROFILES, default="ui-layout")
    parser.add_argument("--force", action="store_true", help="Ignore a matching analysis cache entry.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args()

    try:
        result = analyze_asset(
            args.asset,
            target=args.target,
            profile=args.profile,
            force=args.force,
        )
    except AssetAnalysisError as exc:
        raise SystemExit(f"BLOCKED: {exc}") from exc

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"{result['cacheStatus']} {result['assetId']} / "
            f"{result['target']['name']} / {result['layoutPattern']} / {result['uiSystem']}"
        )
        for path in result["recommendedReadSet"]:
            print(f"READ {path}")


if __name__ == "__main__":
    main()
