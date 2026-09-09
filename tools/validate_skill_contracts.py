from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".ai" / "skills"
GOVERNANCE_REF = ".ai/skills/resource-center-governance/SKILL.md"

REQUIRED_GOVERNANCE_CONSUMERS = [
    "register-document/SKILL.md",
    "document-language-routing/SKILL.md",
    "registered-source-grounding/SKILL.md",
    "portal-presentation-publish/SKILL.md",
    "library-maintenance/SKILL.md",
    "representation-decision/SKILL.md",
    "strengthen-markdown/SKILL.md",
    "compile-knowledge-skill/SKILL.md",
]

REQUIRED_TOKENS = {
    "resource-center-governance/SKILL.md": [
        "Google Drive",
        "GitHubへOriginal binaryを保存しない",
        "MarkdownをRepositoryへ永続保存しない",
        "BLOCKED_ORIGINAL_UNREADABLE",
        "LANGUAGE_UNVERIFIED",
        "PENDING_JAPANESE_PRESENTATION",
        "DONE_JAPANESE_PRESENTATION",
    ],
    "registered-source-grounding/SKILL.md": [
        "Google Drive",
        "BLOCKED_ORIGINAL_UNREADABLE",
    ],
    "portal-presentation-publish/SKILL.md": [
        "Google Drive",
        "DONE_JAPANESE_PRESENTATION",
        "PENDING_DEPLOY",
        "read-back",
    ],
}

FORBIDDEN_ACTIVE_CONTRACTS = [
    "Canonical Originalは**GitHub repository",
    "Canonical Originalが `sources/Original/`",
    "GitHub Original Binary  = AI / factual Source of Truth",
    "GitHub Original Binary = factual truth",
    "Legacy Git binary mirror: `sources/Original/`",
    "Legacy / optional build intermediate: `sources/markdown/`",
]


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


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


def validate_storage_contract(errors: list[str]) -> None:
    path = ROOT / "catalog" / "original-storage.json"
    if not path.exists():
        fail(errors, "missing catalog/original-storage.json")
        return
    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("canonicalStorage") != "google-drive":
        fail(errors, "canonicalStorage must be google-drive")
    root = data.get("root", {})
    if root.get("provider") != "google-drive" or root.get("name") != "Sources" or not root.get("id"):
        fail(errors, "canonical Google Drive /Sources root is invalid")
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

    github = data.get("github", {})
    if github.get("storesOriginalBinaries") is not False:
        fail(errors, "GitHub must not store Original binaries")
    if github.get("storesPersistedMarkdownCopies") is not False:
        fail(errors, "GitHub must not store persisted Markdown copies")
    if github.get("generatedFigureRoot") != "generated/figures/legacy/":
        fail(errors, "generatedFigureRoot must be generated/figures/legacy/")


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
    for token in ("Google Drive", "generated/figures/legacy/", "sources/evidence/"):
        if token not in text:
            fail(errors, f"README.md missing contract token: {token}")


def main() -> None:
    errors: list[str] = []
    validate_skill_files(errors)
    validate_storage_contract(errors)
    validate_removed_storage(errors)
    validate_readme(errors)
    if errors:
        print("Skill contract validation FAILED:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print("OK: Google Drive canonical storage; no GitHub Original/Markdown copies")


if __name__ == "__main__":
    main()
