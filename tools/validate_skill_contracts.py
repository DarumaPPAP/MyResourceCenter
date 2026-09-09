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
        "Legacy mirror",
        "BLOCKED_ORIGINAL_UNREADABLE",
        "LANGUAGE_UNVERIFIED",
        "PENDING_JAPANESE_PRESENTATION",
        "DONE_JAPANESE_PRESENTATION",
        "Tool limitation is not architecture",
    ],
    "document-language-routing/SKILL.md": [
        "Google Drive",
        "LANGUAGE_UNVERIFIED",
        "PENDING_JAPANESE_PRESENTATION",
        "Primary: 日本語版を読む",
        "Secondary: Originalを見る",
    ],
    "registered-source-grounding/SKILL.md": [
        "Google Drive",
        "BLOCKED_ORIGINAL_UNREADABLE",
        "Legacy mirror",
    ],
    "portal-presentation-publish/SKILL.md": [
        "Google Drive",
        "DONE_JAPANESE_PRESENTATION",
        "PENDING_DEPLOY",
        "read-back",
    ],
}

FORBIDDEN_REGRESSIONS = [
    "canonicalStorage must be github-repository",
    "Canonical Originalは**GitHub repository",
    "Canonical Originalが `sources/Original/`",
    "GitHub Original Binary  = AI / factual Source of Truth",
    "GitHub Original Binary = factual truth",
    "Tool制約でDrive等へCanonicalを切り替えない",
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
        for forbidden in FORBIDDEN_REGRESSIONS:
            if forbidden in text:
                fail(errors, f"{path.relative_to(ROOT)} contains forbidden GitHub-canonical regression: {forbidden}")


def validate_storage_contract(errors: list[str]) -> None:
    path = ROOT / "catalog" / "original-storage.json"
    if not path.exists():
        fail(errors, "missing catalog/original-storage.json")
        return

    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("canonicalStorage") != "google-drive":
        fail(errors, "canonicalStorage must be google-drive")

    root = data.get("root", {})
    if root.get("provider") != "google-drive":
        fail(errors, "canonical root provider must be google-drive")
    if root.get("name") != "Sources":
        fail(errors, "canonical root name must be Sources")
    if not root.get("id"):
        fail(errors, "canonical Drive root id is required")

    folders = data.get("folders", {})
    for key in ("pdf", "pptx", "intake"):
        if not folders.get(key, {}).get("id"):
            fail(errors, f"canonical Drive folder id missing: {key}")

    grounding = data.get("grounding", {})
    if grounding.get("sourceOfTruth") != "google-drive-original":
        fail(errors, "grounding.sourceOfTruth must be google-drive-original")
    if grounding.get("derivedArtifactsAreEvidence") is not False:
        fail(errors, "derivedArtifactsAreEvidence must be false")
    if grounding.get("githubLegacyMirrorIsCanonical") is not False:
        fail(errors, "GitHub legacy mirror must not be canonical")
    if grounding.get("toolLimitationMayChangeCanonicalStorage") is not False:
        fail(errors, "tool limitations must not be allowed to change canonical storage")

    github = data.get("github", {})
    if github.get("legacyOriginalMirror") != "sources/Original/":
        fail(errors, "GitHub legacy mirror path must be sources/Original/")
    if github.get("legacyOriginalMirrorCanonical") is not False:
        fail(errors, "GitHub legacy mirror must be explicitly non-canonical")


def validate_readmes(errors: list[str]) -> None:
    required = {
        "README.md": ["Google Drive", "sources/Original/", "Legacy"],
        "sources/Original/README.md": ["Google Drive", "Legacy mirror", "Canonical"],
    }

    for relative, tokens in required.items():
        path = ROOT / relative
        if not path.exists():
            fail(errors, f"missing {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        for token in tokens:
            if token not in text:
                fail(errors, f"{relative} missing storage contract token: {token}")


def main() -> None:
    errors: list[str] = []
    validate_skill_files(errors)
    validate_storage_contract(errors)
    validate_readmes(errors)

    if errors:
        print("Skill contract validation FAILED:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print("OK: resource center Skill / Google Drive storage contracts are consistent")


if __name__ == "__main__":
    main()
