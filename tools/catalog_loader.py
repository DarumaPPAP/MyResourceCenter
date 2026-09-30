from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
CEDEC_DOCUMENTS = CATALOG / "documents-cedec2026.json"
CEDEC_ORIGINALS = CATALOG / "originals-cedec2026.json"
META_RE = re.compile(r"^\s*([a-zA-Z_]+):\s*(.*?)\s*$", re.MULTILINE)
DRIVE_RE = re.compile(r"/d/([A-Za-z0-9_-]+)")


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest_rows(name: str) -> list[dict]:
    manifest = load_json(CATALOG / name, {})
    rows: list[dict] = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(CATALOG / shard, []))
    return rows


def load_resources() -> list[dict]:
    return load_manifest_rows("resources.json")


def note_metadata(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8")
    return {key: value.strip() for key, value in META_RE.findall(text)}


def load_documents() -> list[dict]:
    documents = list(load_json(CATALOG / "documents.json", []))
    extensions = load_json(CEDEC_DOCUMENTS, [])
    resources = {row.get("id"): row for row in load_resources()}
    existing_paths = {row.get("path") for row in documents}
    for extension in extensions:
        path = extension.get("path")
        resource_id = extension.get("resourceId")
        if not isinstance(path, str) or not path or path in existing_paths:
            continue
        resource = resources.get(resource_id, {})
        metadata = note_metadata(ROOT / path)
        title = str(resource.get("title") or Path(path).stem)
        documents.append({
            "file": Path(path).name,
            "path": path,
            "title": title,
            "original": metadata.get("original", title),
            "sourceFormat": metadata.get("source_format", "Source"),
            "level": metadata.get("level", "source-backed / synthesis"),
            "engine": metadata.get("engine", "source-specific"),
            "tags": list(resource.get("tags") or ["CEDEC2026"]),
            "imageCount": 0,
            "images": [],
            "localizedImageCount": 0,
            "sourceImages": [],
            "sourceImageCount": 0,
            "resourceId": resource_id,
            "coverageStatus": extension.get("coverageStatus", "unknown"),
        })
        existing_paths.add(path)
    return sorted(documents, key=lambda row: str(row.get("path", "")).casefold())


def load_originals() -> list[dict]:
    originals = list(load_json(CATALOG / "originals.json", []))
    refs = load_json(CEDEC_ORIGINALS, [])
    resources = {row.get("id"): row for row in load_resources()}
    identities = {row.get("resourceId"): row for row in load_json(CATALOG / "document-identities.json", [])}
    known = {row.get("driveId") for row in originals if row.get("driveId")}
    for ref in refs:
        resource = resources.get(ref.get("resourceId"), {})
        url = resource.get("url")
        match = DRIVE_RE.search(url) if isinstance(url, str) else None
        drive_id = match.group(1) if match else None
        if not drive_id or drive_id in known:
            continue
        originals.append({
            "kind": "drive",
            "file": identities.get(ref.get("resourceId"), {}).get("filename") or resource.get("title") or ref.get("resourceId"),
            "driveId": drive_id,
            "sizeBytes": None,
            "url": url,
            "resourceId": ref.get("resourceId"),
        })
        known.add(drive_id)
    return originals
