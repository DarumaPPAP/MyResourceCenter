from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".ai" / "skills"
GOVERNANCE_REF = ".ai/skills/resource-center-governance/SKILL.md"

REQUIRED_GOVERNANCE_CONSUMERS = [
    "register-document/SKILL.md",
    "register-repository/SKILL.md",
    "document-language-routing/SKILL.md",
    "registered-source-grounding/SKILL.md",
    "portal-presentation-publish/SKILL.md",
    "library-maintenance/SKILL.md",
    "representation-decision/SKILL.md",
    "strengthen-markdown/SKILL.md",
    "compile-knowledge-skill/SKILL.md",
    "asset-library-intake/SKILL.md",
    "improvement-log/SKILL.md",
]

REQUIRED_TOKENS = {
    "resource-center-governance/SKILL.md": [
        "KnowledgeLibrary/Sources",
        "KnowledgeLibrary/Assets",
        "KnowledgeLibrary/Logs",
        "KnowledgeLibrary_Restricted",
        "GitHubへOriginal binaryを保存しない",
        "BLOCKED_ORIGINAL_UNREADABLE",
        "LANGUAGE_UNVERIFIED",
        "PENDING_JAPANESE_PRESENTATION",
        "DONE_JAPANESE_PRESENTATION",
    ],
    "asset-library-intake/SKILL.md": [
        "KnowledgeLibrary/Assets",
        "00_Inbox",
        "UnityPackages",
        "自動Mirrorしない",
    ],
    "improvement-log/SKILL.md": [
        "Runs",
        "Failures",
        "Evals",
        "Improvements",
        "KnowledgeLibrary_Restricted",
        "直接自己変更しない",
    ],
    "registered-source-grounding/SKILL.md": ["Google Drive", "BLOCKED_ORIGINAL_UNREADABLE"],
    "portal-presentation-publish/SKILL.md": ["Google Drive", "DONE_JAPANESE_PRESENTATION", "PENDING_DEPLOY", "read-back"],
}

FORBIDDEN_ACTIVE_CONTRACTS = [
    "Canonical Originalは**GitHub repository",
    "Canonical Originalが sources/Original/",
    "GitHub Original Binary  = AI / factual Source of Truth",
    "GitHub Original Binary = factual truth",
    "Legacy Git binary mirror: sources/Original/",
    "Legacy / optional build intermediate: sources/markdown/",
]

EXPECTED_LIBRARY_ID = "1moUIav1dHcqV03B0I8s1-2AoqrcJLAGj"
EXPECTED_SOURCES_ID = "1vuhaa1uwMAlcLlelNda6zi48O43-NJhs"
EXPECTED_ASSETS_ID = "13xkbNO-11NQPwg-Z_bHjCa_2Q_TSmnSZ"
EXPECTED_LOGS_ID = "1mCa0TI80Gpb31-IoyhXWDJbVH_JLPdPV"
EXPECTED_RESTRICTED_ID = "1VD5S-aK8-cDUakeNPqBpAZrTbC7TounW"
EXPECTED_LOG_AGENTS = {"UnityAgent", "Codex", "Other"}
EXPECTED_LOG_BUCKETS = {"Runs", "Failures", "Evals", "Improvements"}
EXPECTED_PACKAGE_CATEGORIES = {"00_Inbox", "Tools", "Shaders", "Other"}
EXPECTED_SHADER_CATEGORIES = {"Lighting", "Effects", "PostProcess", "Environment", "VFX"}


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_skill_files(errors: list[str]) -> None:
    governance = SKILLS / "resource-center-governance" / "SKILL.md"
    if not governance.exists():
        fail(errors, f"missing governance skill: {governance.relative_to(ROOT)}")
        return

    for relative in REQUIRED_GOVERNANCE_CONSUMERS:
        path = SKILLS / relative
        if not path.exists():
            fail(errors, f"missing required skill: {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        if GOVERNANCE_REF not in text:
            fail(errors, f"{path.relative_to(ROOT)} does not reference {GOVERNANCE_REF}")

    for relative, tokens in REQUIRED_TOKENS.items():
        path = SKILLS / relative
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for token in tokens:
            if token not in text:
                fail(errors, f"{path.relative_to(ROOT)} missing contract token: {token}")

    for path in SKILLS.rglob("SKILL.md"):
        text = path.read_text(encoding="utf-8")
        for forbidden in FORBIDDEN_ACTIVE_CONTRACTS:
            if forbidden in text:
                fail(errors, f"{path.relative_to(ROOT)} contains removed storage contract: {forbidden}")


def validate_knowledge_library(errors: list[str]) -> None:
    path = ROOT / "catalog" / "knowledge-library.json"
    if not path.exists():
        fail(errors, "missing catalog/knowledge-library.json")
        return

    data = load_json(path)
    if data.get("provider") != "google-drive":
        fail(errors, "KnowledgeLibrary provider must be google-drive")

    library = data.get("library", {})
    if library.get("id") != EXPECTED_LIBRARY_ID or library.get("name") != "KnowledgeLibrary":
        fail(errors, "KnowledgeLibrary root identity mismatch")

    children = library.get("children", {})
    sources = children.get("sources", {})
    assets = children.get("assets", {})
    logs = children.get("logs", {})

    if sources.get("id") != EXPECTED_SOURCES_ID or sources.get("name") != "Sources":
        fail(errors, "KnowledgeLibrary/Sources identity mismatch")
    if assets.get("id") != EXPECTED_ASSETS_ID or assets.get("name") != "Assets":
        fail(errors, "KnowledgeLibrary/Assets identity mismatch")
    if logs.get("id") != EXPECTED_LOGS_ID or logs.get("name") != "Logs":
        fail(errors, "KnowledgeLibrary/Logs identity mismatch")

    source_folders = sources.get("folders", {})
    for key, name in (("pdf", "pdf"), ("pptx", "pptx"), ("intake", "未登録")):
        row = source_folders.get(key, {})
        if row.get("name") != name or not row.get("id"):
            fail(errors, f"Sources folder contract invalid: {key}")

    unity_packages = assets.get("folders", {}).get("unity", {}).get("folders", {}).get("unityPackages", {})
    category_names = {
        row.get("name")
        for row in unity_packages.get("categories", {}).values()
        if isinstance(row, dict)
    }
    if category_names != EXPECTED_PACKAGE_CATEGORIES:
        fail(errors, f"UnityPackages categories mismatch: {sorted(category_names)}")

    shaders = unity_packages.get("categories", {}).get("shaders", {})
    shader_names = {
        row.get("name")
        for row in shaders.get("categories", {}).values()
        if isinstance(row, dict)
    }
    if shader_names != EXPECTED_SHADER_CATEGORIES:
        fail(errors, f"Shader categories mismatch: {sorted(shader_names)}")

    agents = logs.get("agents", {})
    if set(agents) != EXPECTED_LOG_AGENTS:
        fail(errors, f"normal Log agents mismatch: {sorted(agents)}")
    for agent, row in agents.items():
        if set(row.get("buckets", {})) != EXPECTED_LOG_BUCKETS:
            fail(errors, f"normal Log buckets mismatch: {agent}")

    restricted = data.get("restricted", {})
    if restricted.get("id") != EXPECTED_RESTRICTED_ID or restricted.get("name") != "KnowledgeLibrary_Restricted":
        fail(errors, "Restricted root identity mismatch")
    if restricted.get("shared") is not False:
        fail(errors, "Restricted root must be declared non-shared")

    restricted_agents = restricted.get("logs", {}).get("agents", {})
    if set(restricted_agents) != EXPECTED_LOG_AGENTS:
        fail(errors, f"restricted Log agents mismatch: {sorted(restricted_agents)}")
    for agent, row in restricted_agents.items():
        if set(row.get("buckets", {})) != EXPECTED_LOG_BUCKETS:
            fail(errors, f"restricted Log buckets mismatch: {agent}")

    publication = data.get("publication", {})
    if publication.get("publicDriveScope") != "sources-derived-metadata-only":
        fail(errors, "publicDriveScope must be sources-derived-metadata-only")
    for key in ("assetsPublic", "logsPublic", "restrictedPublic"):
        if publication.get(key) is not False:
            fail(errors, f"{key} must be false")

    invariants = data.get("invariants", {})
    if invariants.get("automaticDriveAssetMirroringToGit") is not False:
        fail(errors, "automatic Drive Asset mirroring to Git must be false")
    if invariants.get("logsMayDirectlyMutatePolicy") is not False:
        fail(errors, "Logs must not directly mutate Policy")
    if invariants.get("restrictedContentMayEnterPublicProjection") is not False:
        fail(errors, "Restricted content must not enter public projection")


def validate_storage_contract(errors: list[str]) -> None:
    path = ROOT / "catalog" / "original-storage.json"
    if not path.exists():
        fail(errors, "missing catalog/original-storage.json")
        return

    data = load_json(path)
    if data.get("canonicalStorage") != "google-drive":
        fail(errors, "canonicalStorage must be google-drive")
    if data.get("knowledgeLibraryContract") != "catalog/knowledge-library.json":
        fail(errors, "original-storage must reference catalog/knowledge-library.json")

    library_root = data.get("libraryRoot", {})
    if library_root.get("id") != EXPECTED_LIBRARY_ID or library_root.get("name") != "KnowledgeLibrary":
        fail(errors, "original-storage KnowledgeLibrary root mismatch")

    root = data.get("root", {})
    if root.get("provider") != "google-drive" or root.get("name") != "Sources" or root.get("id") != EXPECTED_SOURCES_ID:
        fail(errors, "canonical Google Drive KnowledgeLibrary/Sources root is invalid")
    if root.get("path") != "KnowledgeLibrary/Sources":
        fail(errors, "canonical Source path must be KnowledgeLibrary/Sources")

    for key in ("pdf", "pptx", "intake"):
        if not data.get("folders", {}).get(key, {}).get("id"):
            fail(errors, f"canonical Drive folder id missing: {key}")

    grounding = data.get("grounding", {})
    if grounding.get("sourceOfTruth") != "google-drive-original":
        fail(errors, "grounding.sourceOfTruth must be google-drive-original")
    if grounding.get("derivedArtifactsAreEvidence") is not False:
        fail(errors, "derivedArtifactsAreEvidence must be false")
    if grounding.get("githubOriginalBinaryMirrorAllowed") is not False:
        fail(errors, "GitHub Original binary mirror must be forbidden")
    if grounding.get("persistedMarkdownCopyAllowed") is not False:
        fail(errors, "persisted Markdown copy must be forbidden")
    if grounding.get("toolLimitationMayChangeCanonicalStorage") is not False:
        fail(errors, "tool limitations must not change canonical storage")


def validate_removed_storage(errors: list[str]) -> None:
    if (ROOT / "sources" / "Original").exists():
        fail(errors, "sources/Original/ must not exist")
    if (ROOT / "sources" / "markdown").exists():
        fail(errors, "sources/markdown/ must not exist")
    if not (ROOT / "generated" / "figures" / "legacy").exists():
        fail(errors, "generated/figures/legacy/ must exist")


def validate_readme(errors: list[str]) -> None:
    path = ROOT / "README.md"
    if not path.exists():
        fail(errors, "missing README.md")
        return

    text = path.read_text(encoding="utf-8")
    for token in (
        "KnowledgeLibrary/Sources",
        "KnowledgeLibrary/Assets",
        "KnowledgeLibrary/Logs",
        "KnowledgeLibrary_Restricted",
        "generated/figures/",
        "sources/evidence/",
    ):
        if token not in text:
            fail(errors, f"README.md missing contract token: {token}")


def main() -> None:
    errors: list[str] = []
    validate_skill_files(errors)
    validate_knowledge_library(errors)
    validate_storage_contract(errors)
    validate_removed_storage(errors)
    validate_readme(errors)
    if errors:
        print("Skill contract validation FAILED:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print("OK: KnowledgeLibrary Sources/Assets/Logs + Restricted contracts validated")


if __name__ == "__main__":
    main()
