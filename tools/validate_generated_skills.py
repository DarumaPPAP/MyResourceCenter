from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "generated" / "skills"
MARKER = "<!-- GENERATED_FROM_MYRESOURCECENTER -->"
CHAPTER_RE = re.compile(r"(?<![\w/])(chapters/[A-Za-z0-9._/-]+\.md)")
EVIDENCE_RE = re.compile(r"\bE\d{6}\b")


def validate_skill(directory: Path) -> list[str]:
    errors: list[str] = []
    skill = directory / "SKILL.md"
    if not skill.exists():
        return [f"{directory.name}: missing SKILL.md"]
    text = skill.read_text(encoding="utf-8")
    if MARKER not in text:
        errors.append(f"{directory.name}: missing generated marker")
    if "regenerable: true" not in text:
        errors.append(f"{directory.name}: must declare regenerable: true")
    if "source_document:" not in text and "source_collection:" not in text:
        errors.append(f"{directory.name}: missing source_document/source_collection")

    for relative in sorted(set(CHAPTER_RE.findall(text))):
        if not (directory / relative).exists():
            errors.append(f"{directory.name}: missing referenced chapter: {relative}")

    for path in directory.rglob("*.md"):
        for evidence_id in EVIDENCE_RE.findall(path.read_text(encoding="utf-8")):
            if not re.fullmatch(r"E\d{6}", evidence_id):
                errors.append(f"{directory.name}: invalid evidence id: {evidence_id}")
    return errors


def main() -> None:
    errors: list[str] = []
    if SKILLS_ROOT.exists():
        for directory in sorted(path for path in SKILLS_ROOT.iterdir() if path.is_dir()):
            errors.extend(validate_skill(directory))
    if errors:
        print("FAILED")
        for error in errors:
            print("-", error)
        sys.exit(1)
    count = len([path for path in SKILLS_ROOT.iterdir() if path.is_dir()]) if SKILLS_ROOT.exists() else 0
    print(f"OK: generated knowledge skills={count}")


if __name__ == "__main__":
    main()
