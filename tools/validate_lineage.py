from __future__ import annotations

import json
from pathlib import Path

from knowledge_index import CATALOG, load_json

LINEAGE_PATH = CATALOG / "lineage.json"


def load_resource_ids() -> set[str]:
    manifest = load_json(CATALOG / "resources.json")
    ids: set[str] = set()
    for shard in manifest.get("shards", []):
        for row in load_json(CATALOG / shard):
            source_id = row.get("id")
            if isinstance(source_id, str):
                ids.add(source_id)
    return ids


def impact_candidates(source_id: str, lineage: dict) -> list[dict]:
    candidates: list[dict] = []
    for artifact in lineage.get("artifacts", []):
        if any(ref.get("id") == source_id for ref in artifact.get("sourceRefs", [])):
            candidates.append(
                {
                    "repository": artifact.get("repository"),
                    "path": artifact.get("path"),
                    "id": artifact.get("id"),
                    "relation": artifact.get("relation"),
                }
            )
    return sorted(candidates, key=lambda item: (item["repository"], item["path"]))


def validate(lineage: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    resource_ids = load_resource_ids()

    if lineage.get("schemaVersion") != "1.0.0":
        errors.append("lineage schemaVersion must be 1.0.0")
    if lineage.get("autoUpdateDownstream") is not False:
        errors.append("autoUpdateDownstream must remain false")
    if lineage.get("observationMode") != "explicit-primary-resources-only":
        errors.append("lineage observationMode must be explicit-primary-resources-only")

    seen_artifacts: set[tuple[str, str]] = set()
    for index, artifact in enumerate(lineage.get("artifacts", [])):
        label = f"artifacts[{index}]"
        repository = artifact.get("repository")
        path = artifact.get("path")
        knowledge_id = artifact.get("id")
        relation = artifact.get("relation")
        source_refs = artifact.get("sourceRefs")

        if not isinstance(repository, str) or not repository:
            errors.append(f"{label}: repository is required")
        if not isinstance(path, str) or not path.endswith(".md"):
            errors.append(f"{label}: Markdown path is required")
        if not isinstance(knowledge_id, str) or not knowledge_id:
            errors.append(f"{label}: downstream Knowledge ID is required")
        if relation != "contextualizedAs":
            errors.append(f"{label}: initial lineage relation must be contextualizedAs")
        if not isinstance(source_refs, list) or not source_refs:
            errors.append(f"{label}: sourceRefs must be a non-empty array")
            continue

        artifact_key = (str(repository), str(path))
        if artifact_key in seen_artifacts:
            errors.append(f"{label}: duplicate downstream artifact: {artifact_key}")
        seen_artifacts.add(artifact_key)

        seen_refs: set[tuple[str, str]] = set()
        for ref_index, ref in enumerate(source_refs):
            ref_label = f"{label}.sourceRefs[{ref_index}]"
            if not isinstance(ref, dict):
                errors.append(f"{ref_label}: source ref must be an object")
                continue
            source_id = ref.get("id")
            source_type = ref.get("type")
            if not isinstance(source_id, str) or not source_id:
                errors.append(f"{ref_label}: id is required")
                continue
            if source_type not in {"resource", "external"}:
                errors.append(f"{ref_label}: type must be resource or external")
                continue
            key = (source_type, source_id)
            if key in seen_refs:
                errors.append(f"{ref_label}: duplicate source ref: {source_id}")
            seen_refs.add(key)

            if source_type == "resource":
                if not source_id.startswith("RES-"):
                    errors.append(f"{ref_label}: resource ref must use RES-* ID: {source_id}")
                elif source_id not in resource_ids:
                    warnings.append(
                        f"{knowledge_id}: unresolved downstream Resource reference: {source_id}"
                    )
            elif source_id.startswith("RES-"):
                errors.append(f"{ref_label}: RES-* must not be typed as external: {source_id}")

    return errors, warnings


def main() -> None:
    lineage = load_json(LINEAGE_PATH)
    errors, warnings = validate(lineage)
    for warning in warnings:
        print("WARNING:", warning)
    if errors:
        print("FAILED: lineage")
        for error in errors:
            print("-", error)
        raise SystemExit(1)
    print(
        f"OK: lineage ({len(lineage.get('artifacts', []))} downstream artifacts, "
        f"{len(warnings)} review candidates)"
    )


if __name__ == "__main__":
    main()
