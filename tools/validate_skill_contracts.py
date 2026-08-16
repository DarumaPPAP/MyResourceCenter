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
        "sources/Original/",
        "BLOCKED_ORIGINAL_UNREADABLE",
        "LANGUAGE_UNVERIFIED",
        "PENDING_JAPANESE_PRESENTATION",
        "DONE_JAPANESE_PRESENTATION",
        "Tool limitation is not architecture",
    ],
    "document-language-routing/SKILL.md": [
        "LANGUAGE_UNVERIFIED",
        "PENDING_JAPANESE_PRESENTATION",
        "Primary: 日本語版を読む",
        "Secondary: Originalを見る",
    ],
    "registered-source-grounding/SKILL.md": [
        "BLOCKED_ORIGINAL_UNREADABLE",
        "Git LFS pointer",
        "sources/Original/",
    ],
    "portal-presentation-publish/SKILL.md": [
        "DONE_JAPANESE_PRESENTATION",
        "PENDING_DEPLOY",
        "read-back",
        "Primary action",
    ],
}

FORBIDDEN_REGRESSIONS = [
    "Google Drive `/Sources` をCanonical Original Storage",
    "Canonical Drive Original",
    "Catalogに登録されたGoogle Drive Originalへ固定",
    "Google Drive Original   = AI / factual Source of Truth",
    "GitHub sources/Original = Legacy mirror",
]

REQUIRED_LFS_ATTRIBUTES = [
    "*.pdf filter=lfs diff=lfs merge=lfs -text",
    "*.pptx filter=lfs diff=lfs merge=lfs -text",
    "*.png filter=lfs diff=lfs merge=lfs -text",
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
                fail(errors, f"{path.relative_to(ROOT)} contains forbidden legacy contract: {forbidden}")


def validate_storage_contract(errors: list[str]) -> None:
    path = ROOT / "catalog" / "original-storage.json"
    if not path.exists():
        fail(errors, "missing catalog/original-storage.json")
        return

    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("canonicalStorage") != "github-repository":
        fail(errors, "canonicalStorage must be github-repository")

    if data.get("root", {}).get("path") != "sources/Original/":
        fail(errors, "canonical root path must be sources/Original/")

    grounding = data.get("grounding", {})
    if grounding.get("sourceOfTruth") != "github-original-binary":
        fail(errors, "grounding.sourceOfTruth must be github-original-binary")
    if grounding.get("lfsPointerIsOriginalContent") is not False:
        fail(errors, "grounding.lfsPointerIsOriginalContent must be false")
    if grounding.get("toolLimitationMayChangeCanonicalStorage") is not False:
        fail(errors, "tool limitations must not be allowed to change canonical storage")

    transport = data.get("transport", {})
    if transport.get("pointerIsOriginalContent") is not False:
        fail(errors, "transport.pointerIsOriginalContent must be false")
    if transport.get("pointerOnlyState") != "BLOCKED_ORIGINAL_UNREADABLE":
        fail(errors, "pointerOnlyState must be BLOCKED_ORIGINAL_UNREADABLE")


def validate_lfs_attributes(errors: list[str]) -> None:
    path = ROOT / ".gitattributes"
    if not path.exists():
        fail(errors, "missing .gitattributes")
        return

    lines = {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    for required in REQUIRED_LFS_ATTRIBUTES:
        if required not in lines:
            fail(errors, f".gitattributes missing required LFS rule: {required}")


def validate_readmes(errors: list[str]) -> None:
    for relative in ["README.md", "sources/Original/README.md"]:
        path = ROOT / relative
        if not path.exists():
            fail(errors, f"missing {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        if "sources/Original/" not in text:
            fail(errors, f"{relative} must identify sources/Original/")
        for forbidden in FORBIDDEN_REGRESSIONS:
            if forbidden in text:
                fail(errors, f"{relative} contains forbidden legacy contract: {forbidden}")


def main() -> None:
    errors: list[str] = []
    validate_skill_files(errors)
    validate_storage_contract(errors)
    validate_lfs_attributes(errors)
    validate_readmes(errors)

    if errors:
        print("Skill contract validation FAILED:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print("OK: resource center Skill / storage / LFS contracts are consistent")


if __name__ == "__main__":
    main()
