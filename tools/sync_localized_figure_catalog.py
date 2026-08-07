from __future__ import annotations

from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
DOCS_PATH = CATALOG / "documents.json"
META_PATH = CATALOG / "meta.json"

IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")


def repo_image_path(markdown_path: Path, ref: str) -> str:
    target = (markdown_path.parent / ref).resolve()
    return target.relative_to(ROOT.resolve()).as_posix()


def main() -> None:
    docs = json.loads(DOCS_PATH.read_text(encoding="utf-8"))
    localized_unique: set[str] = set()
    source_unique: set[str] = set()

    for doc in docs:
        markdown_path = ROOT / doc["path"]
        text = markdown_path.read_text(encoding="utf-8")
        refs = [repo_image_path(markdown_path, ref) for ref in IMAGE_RE.findall(text)]

        if not refs:
            raise RuntimeError(f"No Markdown image references found: {doc['file']}")

        old_images = list(doc.get("sourceImages") or doc.get("images") or [])
        source_images = [p for p in old_images if not p.endswith("_ja.svg")]

        doc["images"] = refs
        doc["imageCount"] = len(refs)
        doc["localizedImageCount"] = sum(1 for p in refs if p.endswith("_ja.svg"))
        doc["sourceImages"] = source_images
        doc["sourceImageCount"] = len(source_images)

        localized_unique.update(refs)
        source_unique.update(source_images)

    DOCS_PATH.write_text(
        json.dumps(docs, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    meta["generatedAt"] = "2026-08-08"
    meta["imageCount"] = len(localized_unique)
    meta["localizedImageCount"] = len(localized_unique)
    meta["sourceImageCount"] = len(source_unique)
    meta["imageAssetCount"] = len(localized_unique | source_unique)
    META_PATH.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"Synced {len(docs)} documents: "
        f"{len(localized_unique)} localized figures, "
        f"{len(source_unique)} source figures, "
        f"{len(localized_unique | source_unique)} total image assets."
    )


if __name__ == "__main__":
    main()
