from __future__ import annotations

import json
import tempfile
from pathlib import Path

from asset_reference import (
    iter_asset_roots,
    parse_asset_identity,
    register_asset,
    scan_asset,
    validate_catalog,
)


def expect(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_asset_boundary_and_unity_pipeline() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        asset = root / "Asset" / "Unity" / "URP" / "WaterTool"
        editor = asset / "Editor"
        editor.mkdir(parents=True)
        (editor / "WaterWindow.cs").write_text(
            "using UnityEditor;\n"
            "using UnityEngine.UIElements;\n"
            "class WaterWindow : EditorWindow { public void CreateGUI() { } }\n",
            encoding="utf-8",
        )
        (asset / "Water.shader").write_text("Shader \"Test/Water\" { SubShader { } }\n", encoding="utf-8")

        identity = parse_asset_identity(asset, root)
        expect(identity.category, "Unity", "Unity category")
        expect(identity.pipeline, "URP", "URP pipeline")
        expect(identity.name, "WaterTool", "asset name")

        inventory, fingerprint = scan_asset(asset, root)
        expect(inventory["editorWindows"], ["WaterWindow"], "EditorWindow discovery")
        expect(inventory["detected"]["uiToolkit"], True, "UI Toolkit discovery")
        expect(inventory["detected"]["shaderCode"], True, "shader discovery")
        if not fingerprint["assetFingerprint"]:
            raise AssertionError("asset fingerprint must be generated")

        try:
            parse_asset_identity(root / "Asset" / "Unity" / "URP", root)
        except ValueError:
            pass
        else:
            raise AssertionError("pipeline directory must not be registrable as an asset")


def test_asset_unit_registration_and_catalog() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        for path in (
            root / "Asset" / "Unity" / "Common" / "EditorUtility",
            root / "Asset" / "Unreal" / "PluginA",
            root / "Asset" / "GPU" / "CullingSample",
        ):
            path.mkdir(parents=True)

        (root / "Asset" / "Unity" / "Common" / "EditorUtility" / "Tool.cs").write_text(
            "class Tool {}\n", encoding="utf-8"
        )
        catalog_path = root / "catalog" / "assets.json"

        roots = iter_asset_roots(root)
        expect(len(roots), 3, "asset root discovery count")

        metadata = register_asset(
            root / "Asset" / "Unity" / "Common" / "EditorUtility",
            root=root,
            catalog_path=catalog_path,
            ai_access="allowed",
            git_storage="full",
        )
        expect(metadata["unity"]["pipeline"], "Common", "Common pipeline")
        expect(metadata["analysisPolicy"]["aiAccess"], "allowed", "AI policy")

        first_id = metadata["id"]
        metadata_again = register_asset(
            root / "Asset" / "Unity" / "Common" / "EditorUtility",
            root=root,
            catalog_path=catalog_path,
            ai_access="allowed",
            git_storage="full",
        )
        expect(metadata_again["id"], first_id, "asset id remains stable across re-registration")

        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        expect(len(catalog["assets"]), 1, "catalog deduplicates re-registration")
        expect(validate_catalog(catalog, root, check_paths=True), [], "registered catalog validates")

        mrc = root / "Asset" / "Unity" / "Common" / "EditorUtility" / ".mrc"
        for name in ("asset.json", "inventory.json", "fingerprint.json"):
            if not (mrc / name).is_file():
                raise AssertionError(f"missing sidecar metadata: {name}")


def main() -> None:
    test_asset_boundary_and_unity_pipeline()
    test_asset_unit_registration_and_catalog()
    print("OK: Asset Reference registration / discovery / validation tests")


if __name__ == "__main__":
    main()
