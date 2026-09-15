from __future__ import annotations

from typing import Any

from asset_analysis import AssetAnalysisError, UI_SIGNALS, analyze_asset
from asset_reference import ROOT

PROTOCOL_VERSION = "1.0.0"
SUPPORTED_OPERATIONS = ("reference.inspect", "reference.adapt")
SUPPORTED_UI_SYSTEMS = ("Any", "UI Toolkit", "IMGUI", "Hybrid")
KNOWN_FEATURES = tuple(sorted(UI_SIGNALS))


class AssetQueryProtocolError(RuntimeError):
    pass


def _string_list(value: object, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise AssetQueryProtocolError(f"{field} must be an array of non-empty strings")
    return [item.strip() for item in value]


def validate_target_context(context: object) -> dict[str, Any]:
    if not isinstance(context, dict):
        raise AssetQueryProtocolError("targetContext must be an object")

    name = context.get("name")
    if not isinstance(name, str) or not name.strip():
        raise AssetQueryProtocolError("targetContext.name is required")

    preferred_ui_system = context.get("preferredUiSystem", "Any")
    if preferred_ui_system not in SUPPORTED_UI_SYSTEMS:
        raise AssetQueryProtocolError(
            "targetContext.preferredUiSystem must be one of: " + ", ".join(SUPPORTED_UI_SYSTEMS)
        )

    required = _string_list(context.get("requiredFeatures"), "targetContext.requiredFeatures")
    optional = _string_list(context.get("optionalFeatures"), "targetContext.optionalFeatures")
    forbidden = _string_list(context.get("forbiddenFeatures"), "targetContext.forbiddenFeatures")
    current = _string_list(context.get("currentFeatures"), "targetContext.currentFeatures")
    preferred_patterns = _string_list(
        context.get("preferredLayoutPatterns"), "targetContext.preferredLayoutPatterns"
    )

    for field_name, features in (
        ("requiredFeatures", required),
        ("optionalFeatures", optional),
        ("forbiddenFeatures", forbidden),
        ("currentFeatures", current),
    ):
        unknown = sorted(set(features) - set(KNOWN_FEATURES))
        if unknown:
            raise AssetQueryProtocolError(
                f"targetContext.{field_name} contains unsupported features: {', '.join(unknown)}"
            )

    required_set = set(required)
    optional_set = set(optional)
    forbidden_set = set(forbidden)
    if required_set & forbidden_set:
        overlap = ", ".join(sorted(required_set & forbidden_set))
        raise AssetQueryProtocolError(f"features cannot be both required and forbidden: {overlap}")
    if optional_set & forbidden_set:
        overlap = ", ".join(sorted(optional_set & forbidden_set))
        raise AssetQueryProtocolError(f"features cannot be both optional and forbidden: {overlap}")

    return {
        "name": name.strip(),
        "preferredUiSystem": preferred_ui_system,
        "requiredFeatures": sorted(required_set),
        "optionalFeatures": sorted(optional_set),
        "forbiddenFeatures": sorted(forbidden_set),
        "currentFeatures": sorted(set(current)),
        "preferredLayoutPatterns": preferred_patterns,
    }


def _feature_decision(
    feature: str,
    *,
    reference_features: set[str],
    required: set[str],
    optional: set[str],
    forbidden: set[str],
    current: set[str],
) -> dict[str, Any]:
    reference_has = feature in reference_features
    current_has = feature in current

    if feature in forbidden:
        return {
            "feature": feature,
            "decision": "REJECT",
            "referenceHasFeature": reference_has,
            "targetCurrentlyHasFeature": current_has,
            "reason": (
                "Target policy forbids this feature; do not carry it over from the reference."
                if reference_has
                else "Target policy forbids this feature; keep it absent."
            ),
        }

    if feature in required:
        if reference_has:
            return {
                "feature": feature,
                "decision": "ADOPT",
                "referenceHasFeature": True,
                "targetCurrentlyHasFeature": current_has,
                "reason": "Reference provides a pattern for a target-required feature.",
            }
        return {
            "feature": feature,
            "decision": "MODIFY",
            "referenceHasFeature": False,
            "targetCurrentlyHasFeature": current_has,
            "reason": "Target requires this feature, but the reference does not provide it; extend the adapted layout.",
        }

    if feature in optional:
        if reference_has:
            return {
                "feature": feature,
                "decision": "ADOPT" if not current_has else "MODIFY",
                "referenceHasFeature": True,
                "targetCurrentlyHasFeature": current_has,
                "reason": (
                    "Reference provides an optional feature that can be adopted."
                    if not current_has
                    else "Target already has this optional feature; align behavior without replacing working implementation."
                ),
            }
        return {
            "feature": feature,
            "decision": "REJECT",
            "referenceHasFeature": False,
            "targetCurrentlyHasFeature": current_has,
            "reason": "Optional feature is not evidenced by this reference; do not add it solely to imitate the reference.",
        }

    if reference_has:
        return {
            "feature": feature,
            "decision": "MODIFY",
            "referenceHasFeature": True,
            "targetCurrentlyHasFeature": current_has,
            "reason": "Reference uses this feature, but the target did not request it; adapt only if it improves the target workflow.",
        }

    return {
        "feature": feature,
        "decision": "MODIFY",
        "referenceHasFeature": False,
        "targetCurrentlyHasFeature": current_has,
        "reason": "Target already uses this feature; preserve it unless the reference gives a stronger reason to change.",
    }


def adapt_ui_layout(analysis: dict, target_context: object) -> dict:
    target = validate_target_context(target_context)
    reference_features = set(analysis.get("signals", {}).keys())
    required = set(target["requiredFeatures"])
    optional = set(target["optionalFeatures"])
    forbidden = set(target["forbiddenFeatures"])
    current = set(target["currentFeatures"])

    feature_space = sorted(reference_features | required | optional | forbidden | current)
    decisions = [
        _feature_decision(
            feature,
            reference_features=reference_features,
            required=required,
            optional=optional,
            forbidden=forbidden,
            current=current,
        )
        for feature in feature_space
    ]

    preferred_ui = target["preferredUiSystem"]
    reference_ui = analysis.get("uiSystem", "Unknown")
    if preferred_ui == "Any" or reference_ui == preferred_ui:
        ui_decision = {
            "decision": "ADOPT",
            "referenceUiSystem": reference_ui,
            "targetPreferredUiSystem": preferred_ui,
            "reason": "Reference UI system is compatible with the target preference.",
        }
    else:
        ui_decision = {
            "decision": "MODIFY",
            "referenceUiSystem": reference_ui,
            "targetPreferredUiSystem": preferred_ui,
            "reason": "Reuse the interaction/layout pattern, but implement it with the target UI system.",
        }

    reference_pattern = analysis.get("layoutPattern", "CUSTOM")
    preferred_patterns = target["preferredLayoutPatterns"]
    if not preferred_patterns or reference_pattern in preferred_patterns:
        layout_decision = {
            "decision": "ADOPT",
            "referencePattern": reference_pattern,
            "preferredPatterns": preferred_patterns,
            "reason": "Reference layout pattern is compatible with the target constraints.",
        }
    else:
        layout_decision = {
            "decision": "MODIFY",
            "referencePattern": reference_pattern,
            "preferredPatterns": preferred_patterns,
            "reason": "Use the reference as design evidence, but reshape it to one of the target-preferred patterns.",
        }

    missing_required = sorted(required - reference_features)
    counts = {
        decision: sum(1 for item in decisions if item["decision"] == decision)
        for decision in ("ADOPT", "MODIFY", "REJECT")
    }

    return {
        "schemaVersion": "1.0.0",
        "target": target,
        "reference": {
            "assetId": analysis.get("assetId"),
            "assetName": analysis.get("assetName"),
            "target": analysis.get("target"),
            "uiSystem": reference_ui,
            "layoutPattern": reference_pattern,
            "features": sorted(reference_features),
        },
        "uiSystemDecision": ui_decision,
        "layoutDecision": layout_decision,
        "featureDecisions": decisions,
        "missingRequiredFeatures": missing_required,
        "summary": counts,
        "implementationBrief": {
            "preserve": [item["feature"] for item in decisions if item["decision"] == "ADOPT"],
            "adapt": [item["feature"] for item in decisions if item["decision"] == "MODIFY"],
            "exclude": [item["feature"] for item in decisions if item["decision"] == "REJECT"],
            "preferredUiSystem": reference_ui if preferred_ui == "Any" else preferred_ui,
            "layoutPattern": (
                reference_pattern
                if layout_decision["decision"] == "ADOPT"
                else (preferred_patterns[0] if preferred_patterns else reference_pattern)
            ),
        },
    }


def _validate_reference_request(reference: object) -> dict:
    if not isinstance(reference, dict):
        raise AssetQueryProtocolError("reference must be an object")
    asset = reference.get("asset")
    target = reference.get("target")
    profile = reference.get("profile", "ui-layout")
    if not isinstance(asset, str) or not asset.strip():
        raise AssetQueryProtocolError("reference.asset is required")
    if not isinstance(target, str) or not target.strip():
        raise AssetQueryProtocolError("reference.target is required")
    if profile != "ui-layout":
        raise AssetQueryProtocolError("reference.profile currently supports only 'ui-layout'")
    return {"asset": asset.strip(), "target": target.strip(), "profile": profile}


def process_request(
    request: object,
    *,
    root=ROOT,
    catalog_path=None,
    analysis_root=None,
) -> dict:
    request_id = None
    try:
        if not isinstance(request, dict):
            raise AssetQueryProtocolError("request must be an object")
        if request.get("schemaVersion") != PROTOCOL_VERSION:
            raise AssetQueryProtocolError(f"schemaVersion must be {PROTOCOL_VERSION}")

        request_id = request.get("requestId")
        if request_id is not None and (not isinstance(request_id, str) or not request_id.strip()):
            raise AssetQueryProtocolError("requestId must be a non-empty string when supplied")

        operation = request.get("operation")
        if operation not in SUPPORTED_OPERATIONS:
            raise AssetQueryProtocolError(
                "operation must be one of: " + ", ".join(SUPPORTED_OPERATIONS)
            )

        reference = _validate_reference_request(request.get("reference"))
        analysis = analyze_asset(
            reference["asset"],
            target=reference["target"],
            profile=reference["profile"],
            root=root,
            catalog_path=catalog_path or (root / "catalog" / "assets.json"),
            analysis_root=analysis_root,
        )

        response = {
            "schemaVersion": PROTOCOL_VERSION,
            "requestId": request_id,
            "status": "ok",
            "operation": operation,
            "referenceAnalysis": analysis,
        }

        if operation == "reference.adapt":
            response["adaptation"] = adapt_ui_layout(analysis, request.get("targetContext"))

        return response
    except (AssetQueryProtocolError, AssetAnalysisError, ValueError, OSError) as exc:
        return {
            "schemaVersion": PROTOCOL_VERSION,
            "requestId": request_id,
            "status": "blocked",
            "error": {"type": exc.__class__.__name__, "message": str(exc)},
        }
