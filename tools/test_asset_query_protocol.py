from __future__ import annotations

import json
import tempfile
from pathlib import Path

from asset_query_protocol import process_request
from asset_reference import register_asset


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def _write_fixture(root: Path, *, ai_access: str = "allowed") -> tuple[dict, Path]:
    asset_root = root / "Asset" / "Unity" / "Common" / "ReferenceEditor"
    asset_root.mkdir(parents=True)
    (root / "catalog").mkdir(parents=True)
    (root / "catalog" / "assets.json").write_text(
        json.dumps({"schemaVersion": "1.0.0", "assets": []}),
        encoding="utf-8",
    )

    (asset_root / "ReferenceWindow.cs").write_text(
        """
using UnityEditor;
using UnityEditor.UIElements;
using UnityEngine.UIElements;

public class ReferenceWindow : EditorWindow
{
    public void CreateGUI()
    {
        var split = new TwoPaneSplitView();
        var toolbar = new Toolbar();
        var search = new ToolbarSearchField();
        var list = new ListView();
        rootVisualElement.Add(toolbar);
        rootVisualElement.Add(split);
        split.Add(list);
    }
}
""".strip(),
        encoding="utf-8",
    )
    (asset_root / "ReferenceWindow.uxml").write_text(
        '<ui:UXML xmlns:ui="UnityEngine.UIElements"><ui:ScrollView /></ui:UXML>',
        encoding="utf-8",
    )
    (asset_root / "ReferenceWindow.uss").write_text(
        ".reference-window { flex-grow: 1; }",
        encoding="utf-8",
    )

    metadata = register_asset(
        asset_root,
        root=root,
        catalog_path=root / "catalog" / "assets.json",
        ai_access=ai_access,
    )
    return metadata, asset_root


def test_inspect_and_adapt() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        metadata, _ = _write_fixture(root)
        analysis_root = root / "sources" / "asset-analysis"

        inspect_request = {
            "schemaVersion": "1.0.0",
            "requestId": "inspect-1",
            "operation": "reference.inspect",
            "reference": {
                "asset": metadata["id"],
                "target": "ReferenceWindow",
                "profile": "ui-layout",
            },
        }
        inspected = process_request(
            inspect_request,
            root=root,
            catalog_path=root / "catalog" / "assets.json",
            analysis_root=analysis_root,
        )
        expect(inspected["status"], "ok", "inspect status")
        expect(inspected["referenceAnalysis"]["layoutPattern"], "MASTER_DETAIL", "layout pattern")
        expect(inspected["referenceAnalysis"]["uiSystem"], "UI Toolkit", "ui system")

        adapt_request = {
            "schemaVersion": "1.0.0",
            "requestId": "adapt-1",
            "operation": "reference.adapt",
            "reference": {
                "asset": "ReferenceEditor",
                "target": "ReferenceWindow",
                "profile": "ui-layout",
            },
            "targetContext": {
                "name": "ShaderVariantForensics",
                "preferredUiSystem": "UI Toolkit",
                "preferredLayoutPatterns": ["MASTER_DETAIL"],
                "requiredFeatures": ["search", "list"],
                "optionalFeatures": ["splitView", "toolbar"],
                "forbiddenFeatures": ["tabs"],
                "currentFeatures": ["toolbar"],
            },
        }
        adapted = process_request(
            adapt_request,
            root=root,
            catalog_path=root / "catalog" / "assets.json",
            analysis_root=analysis_root,
        )
        expect(adapted["status"], "ok", "adapt status")
        expect(adapted["adaptation"]["layoutDecision"]["decision"], "ADOPT", "layout decision")
        expect(adapted["adaptation"]["uiSystemDecision"]["decision"], "ADOPT", "ui decision")

        decisions = {
            item["feature"]: item["decision"]
            for item in adapted["adaptation"]["featureDecisions"]
        }
        expect(decisions["search"], "ADOPT", "search decision")
        expect(decisions["list"], "ADOPT", "list decision")
        expect(decisions["tabs"], "REJECT", "tabs decision")

        second = process_request(
            adapt_request,
            root=root,
            catalog_path=root / "catalog" / "assets.json",
            analysis_root=analysis_root,
        )
        expect(second["referenceAnalysis"]["cacheStatus"], "HIT", "second request cache")


def test_missing_required_feature_becomes_modify() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        _write_fixture(root)
        result = process_request(
            {
                "schemaVersion": "1.0.0",
                "operation": "reference.adapt",
                "reference": {
                    "asset": "ReferenceEditor",
                    "target": "ReferenceWindow",
                },
                "targetContext": {
                    "name": "TargetWindow",
                    "requiredFeatures": ["tree"],
                },
            },
            root=root,
            catalog_path=root / "catalog" / "assets.json",
            analysis_root=root / "sources" / "asset-analysis",
        )
        expect(result["status"], "ok", "missing feature response")
        expect(result["adaptation"]["missingRequiredFeatures"], ["tree"], "missing required")
        decisions = {
            item["feature"]: item["decision"]
            for item in result["adaptation"]["featureDecisions"]
        }
        expect(decisions["tree"], "MODIFY", "missing required feature decision")


def test_policy_and_contract_blocking() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        _write_fixture(root, ai_access="unknown")

        blocked = process_request(
            {
                "schemaVersion": "1.0.0",
                "operation": "reference.inspect",
                "reference": {
                    "asset": "ReferenceEditor",
                    "target": "ReferenceWindow",
                },
            },
            root=root,
            catalog_path=root / "catalog" / "assets.json",
            analysis_root=root / "sources" / "asset-analysis",
        )
        expect(blocked["status"], "blocked", "policy blocking")
        expect(blocked["error"]["type"], "AnalysisPolicyError", "policy error type")


def main() -> None:
    test_inspect_and_adapt()
    test_missing_required_feature_becomes_modify()
    test_policy_and_contract_blocking()
    print("OK: Asset Query Protocol / Adaptation behavior tests")


if __name__ == "__main__":
    main()
