from __future__ import annotations

import tempfile
from pathlib import Path

from asset_analysis import (
    AmbiguousAssetError,
    AnalysisPolicyError,
    analyze_asset,
    resolve_asset,
)
from asset_reference import register_asset


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def make_asset(root: Path, pipeline: str, name: str) -> Path:
    asset = root / "Asset" / "Unity" / pipeline / name
    asset.mkdir(parents=True, exist_ok=True)
    return asset


def test_ui_layout_analysis_and_cache() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        catalog = root / "catalog" / "assets.json"
        analysis_root = root / "sources" / "asset-analysis"

        asset = make_asset(root, "Common", "ReferenceEditor")
        (asset / "MainWindow.cs").write_text(
            """
using UnityEditor;
using UnityEngine.UIElements;
public class MainWindow : EditorWindow
{
    public void CreateGUI()
    {
        var split = new TwoPaneSplitView();
        var search = new ToolbarSearchField();
        var list = new ListView();
        rootVisualElement.Add(split);
    }
}
""".strip(),
            encoding="utf-8",
        )
        (asset / "MainWindow.uxml").write_text(
            '<ui:UXML xmlns:ui="UnityEngine.UIElements"><ui:ScrollView /></ui:UXML>',
            encoding="utf-8",
        )
        (asset / "MainWindow.uss").write_text(
            ".root { flex-grow: 1; }",
            encoding="utf-8",
        )
        (asset / "README.md").write_text("reference asset", encoding="utf-8")

        metadata = register_asset(
            asset,
            root=root,
            catalog_path=catalog,
            ai_access="allowed",
            git_storage="full",
        )

        result = analyze_asset(
            metadata["id"],
            target="MainWindow",
            root=root,
            catalog_path=catalog,
            analysis_root=analysis_root,
        )
        expect(result["cacheStatus"] == "MISS", "first analysis must miss cache")
        expect(result["uiSystem"] == "UI Toolkit", "UI Toolkit must be detected")
        expect(result["layoutPattern"] == "MASTER_DETAIL", "master-detail layout must be inferred")
        expect("splitView" in result["signals"], "split view signal missing")
        expect("search" in result["signals"], "search signal missing")
        expect("list" in result["signals"], "list signal missing")
        expect(
            set(result["recommendedReadSet"]) >= {"MainWindow.cs", "MainWindow.uxml", "MainWindow.uss"},
            "minimal read set must contain target UI files",
        )

        cache_path = analysis_root / metadata["id"] / "ui-layout" / "MainWindow.json"
        expect(cache_path.exists(), "analysis cache was not written")
        cache_text = cache_path.read_text(encoding="utf-8")
        expect("rootVisualElement.Add(split)" not in cache_text, "raw source must not be persisted")

        second = analyze_asset(
            "ReferenceEditor",
            target="MainWindow",
            root=root,
            catalog_path=catalog,
            analysis_root=analysis_root,
        )
        expect(second["cacheStatus"] == "HIT", "unchanged target must hit cache")

        (asset / "README.md").write_text("unrelated change", encoding="utf-8")
        unrelated = analyze_asset(
            "ReferenceEditor",
            target="MainWindow",
            root=root,
            catalog_path=catalog,
            analysis_root=analysis_root,
        )
        expect(unrelated["cacheStatus"] == "HIT", "unrelated asset changes must not invalidate target cache")

        (asset / "MainWindow.uss").write_text(".root { flex-grow: 2; }", encoding="utf-8")
        changed = analyze_asset(
            "ReferenceEditor",
            target="MainWindow",
            root=root,
            catalog_path=catalog,
            analysis_root=analysis_root,
        )
        expect(changed["cacheStatus"] == "MISS", "target evidence changes must invalidate cache")


def test_policy_gate_and_ambiguity() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        catalog = root / "catalog" / "assets.json"

        blocked = make_asset(root, "Common", "BlockedTool")
        (blocked / "BlockedWindow.cs").write_text(
            "using UnityEditor; public class BlockedWindow : EditorWindow { void OnGUI(){} }",
            encoding="utf-8",
        )
        register_asset(blocked, root=root, catalog_path=catalog, ai_access="unknown")

        try:
            analyze_asset(
                "BlockedTool",
                target="BlockedWindow",
                root=root,
                catalog_path=catalog,
                analysis_root=root / "sources" / "asset-analysis",
            )
        except AnalysisPolicyError:
            pass
        else:
            raise AssertionError("unknown aiAccess must block deep analysis")

        a = make_asset(root, "Common", "SharedName")
        b = make_asset(root, "URP", "SharedName")
        for path in (a, b):
            (path / "Window.cs").write_text(
                "using UnityEditor; public class Window : EditorWindow { void OnGUI(){} }",
                encoding="utf-8",
            )
            register_asset(path, root=root, catalog_path=catalog, ai_access="allowed")

        try:
            resolve_asset("SharedName", catalog_path=catalog)
        except AmbiguousAssetError:
            pass
        else:
            raise AssertionError("duplicate names across asset roots must be ambiguous")


def main() -> None:
    test_ui_layout_analysis_and_cache()
    test_policy_gate_and_ambiguity()
    print("OK: Asset Resolver / JIT UI analysis / cache behavior tests")


if __name__ == "__main__":
    main()
