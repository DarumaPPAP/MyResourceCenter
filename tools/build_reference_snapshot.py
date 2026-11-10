#!/usr/bin/env python3
"""Build a small, local-only reference snapshot from the MyResourceCenter catalog.

The snapshot is a navigation aid, not a copy of the canonical documents.  It
contains catalog metadata, short catalog/evidence summaries, relations, and
links back to the original source.  It is intentionally deterministic so it
can be refreshed manually and compared in Git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

try:
    from catalog_loader import CATALOG, ROOT, load_json, load_originals, load_resources
    from generate_evidence_index import build_evidence_index
    from knowledge_index import write_json
except ModuleNotFoundError:  # Allow ``python -m unittest tools...`` from repo root.
    from tools.catalog_loader import CATALOG, ROOT, load_json, load_originals, load_resources
    from tools.generate_evidence_index import build_evidence_index
    from tools.knowledge_index import write_json


DEFAULT_RESOURCE_STATES = ("Reviewed",)
DEFAULT_USE_STATES = ("Reference",)
INVESTIGATION_RESOURCE_STATES = ("Reviewed", "Triaged")
INVESTIGATION_USE_STATES = ("Reference", "ToTry")
SOURCE_FAITHFUL_STATUSES = frozenset({"DONE_SOURCE_FAITHFUL", "DONE_ORIGINAL"})
DRIVE_FILE_ID_RE = re.compile(r"/d/([A-Za-z0-9_-]+)")


def _string_list(value: Any, *, limit: int | None = None) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        item = item.strip()
        if item and item not in result:
            result.append(item)
        if limit is not None and len(result) >= limit:
            break
    return result


def _bounded_text(value: Any, limit: int = 640) -> str:
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split()).strip()
    return text[:limit].rstrip()


def _source_uri(drive_file_id: Any, url: Any = None) -> str | None:
    if isinstance(url, str) and url.strip():
        return url.strip()
    if isinstance(drive_file_id, str) and drive_file_id.strip():
        return f"https://drive.google.com/file/d/{drive_file_id.strip()}/view"
    return None


def _input_files() -> list[Path]:
    files = [
        CATALOG / "resources.json",
        CATALOG / "collections.json",
        CATALOG / "relations.json",
        CATALOG / "taxonomy.json",
        CATALOG / "legacy-document-metadata.json",
        CATALOG / "originals.json",
    ]
    manifest = load_json(CATALOG / "resources.json", {})
    for shard in manifest.get("shards", []) if isinstance(manifest, dict) else []:
        files.append(CATALOG / str(shard))
    evidence_root = ROOT / "sources" / "evidence"
    if evidence_root.is_dir():
        for directory in sorted(path for path in evidence_root.iterdir() if path.is_dir()):
            for name in ("state.json", "synthesis.json", "evidence.jsonl"):
                path = directory / name
                if path.is_file():
                    files.append(path)
    return sorted({path.resolve() for path in files if path.is_file()}, key=lambda path: path.as_posix())


def source_revision() -> str:
    digest = hashlib.sha256()
    for path in _input_files():
        relative = path.relative_to(ROOT).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def _original_inventory() -> tuple[dict[str, dict], dict[str, dict]]:
    by_resource: dict[str, dict] = {}
    by_file: dict[str, dict] = {}
    for item in load_originals():
        if not isinstance(item, dict):
            continue
        normalized = {
            "file": _bounded_text(item.get("file"), 300) or None,
            "drive_file_id": _bounded_text(item.get("driveId"), 200) or None,
            "source_uri": _source_uri(item.get("driveId"), item.get("url")),
        }
        resource_id = item.get("resourceId")
        if isinstance(resource_id, str) and resource_id:
            by_resource[resource_id] = normalized
        file_name = item.get("file")
        if isinstance(file_name, str) and file_name:
            by_file[file_name.casefold()] = normalized
    return by_resource, by_file


def _resource_summary(resource: dict) -> str:
    summary = _bounded_text(resource.get("summary"), 640)
    if summary:
        return summary
    topics = _string_list(resource.get("topics"), limit=4)
    tags = _string_list(resource.get("tags"), limit=6)
    parts = [f"Catalog entry: {resource.get('title', '')}".strip()]
    if topics:
        parts.append("Topics: " + ", ".join(topics))
    if tags:
        parts.append("Tags: " + ", ".join(tags))
    return _bounded_text("。".join(part for part in parts if part), 640)


def _resource_record(
    resource: dict,
    *,
    collection_ids: list[str],
    relation_refs: list[dict],
    original: dict | None,
) -> dict:
    review_state = _bounded_text(resource.get("reviewState"), 40) or "Unknown"
    use_state = _bounded_text(resource.get("useState"), 40) or "Unknown"
    default_eligible = review_state in DEFAULT_RESOURCE_STATES and use_state in DEFAULT_USE_STATES
    investigation_eligible = review_state in INVESTIGATION_RESOURCE_STATES and use_state in INVESTIGATION_USE_STATES
    source_uri = _source_uri(resource.get("driveFileId"), resource.get("canonicalUrl") or resource.get("url"))
    resource_url = resource.get("canonicalUrl") or resource.get("url")
    url_match = DRIVE_FILE_ID_RE.search(resource_url) if isinstance(resource_url, str) else None
    drive_file_id = _bounded_text(resource.get("driveFileId"), 200) or (url_match.group(1) if url_match else None)
    if original:
        drive_file_id = drive_file_id or original.get("drive_file_id")
        source_uri = source_uri or original.get("source_uri")
    return {
        "resource_id": _bounded_text(resource.get("id"), 100),
        "title": _bounded_text(resource.get("title"), 320),
        "source_uri": source_uri,
        "drive_file_id": drive_file_id,
        "publisher": _bounded_text(resource.get("publisher"), 200) or None,
        "kind": _bounded_text(resource.get("kind"), 60) or None,
        "topics": _string_list(resource.get("topics"), limit=16),
        "tags": _string_list(resource.get("tags"), limit=32),
        "summary": _resource_summary(resource),
        "key_facts": [_bounded_text(item, 640) for item in _string_list(resource.get("keyFacts"), limit=8)],
        "review_state": review_state,
        "use_state": use_state,
        "confidence": _bounded_text(resource.get("confidence"), 40) or "Unverified",
        "freshness": _bounded_text(resource.get("freshness"), 40) or "Unknown",
        "source_note": _bounded_text(resource.get("sourceNote"), 320) or None,
        "collection_ids": sorted(set(collection_ids)),
        "relation_refs": relation_refs,
        "eligibility": {
            "default": default_eligible,
            "investigation": investigation_eligible,
        },
    }


def _load_states() -> dict[str, dict]:
    result: dict[str, dict] = {}
    root = ROOT / "sources" / "evidence"
    if not root.is_dir():
        return result
    for path in sorted(root.glob("*/state.json")):
        payload = load_json(path, {})
        if isinstance(payload, dict) and isinstance(payload.get("documentId"), str):
            result[payload["documentId"]] = payload
    return result


def _evidence_documents(
    evidence_index: dict,
    states: dict[str, dict],
    resource_by_id: dict[str, dict],
    original_by_file: dict[str, dict],
) -> list[dict]:
    documents: list[dict] = []
    for document in evidence_index.get("documents", []) if isinstance(evidence_index, dict) else []:
        if not isinstance(document, dict):
            continue
        document_id = document.get("documentId")
        if not isinstance(document_id, str) or not document_id:
            continue
        state = states.get(document_id, {})
        status = _bounded_text(state.get("status"), 80)
        if status not in SOURCE_FAITHFUL_STATUSES:
            continue
        source = document.get("source") if isinstance(document.get("source"), dict) else {}
        file_name = _bounded_text(source.get("fileName"), 320) or None
        original = original_by_file.get(file_name.casefold()) if file_name else None
        drive_file_id = _bounded_text(source.get("driveFileId"), 200) or (original or {}).get("drive_file_id")
        source_uri = _source_uri(drive_file_id, (original or {}).get("source_uri"))
        synthesis = load_json(ROOT / str(document.get("workspacePath", "")) / "synthesis.json", {})
        synthesis = synthesis if isinstance(synthesis, dict) else {}
        summary = _bounded_text(
            synthesis.get("documentThesis") or synthesis.get("summary") or state.get("title") or document.get("title"),
            720,
        )
        topics = _string_list(synthesis.get("majorTopics"), limit=16)
        if not topics:
            topics = _string_list(
                [item.get("topic") for item in synthesis.get("navigation", []) if isinstance(item, dict)],
                limit=16,
            )
        resource_id = state.get("catalog", {}).get("resourceId") if isinstance(state.get("catalog"), dict) else None
        resource = resource_by_id.get(resource_id) if isinstance(resource_id, str) else None
        facts: list[dict] = []
        for item in document.get("evidence", []) if isinstance(document.get("evidence"), list) else []:
            if not isinstance(item, dict):
                continue
            fact = _bounded_text(item.get("fact"), 720)
            units = [unit for unit in item.get("sourceUnits", []) if isinstance(unit, int) and unit > 0]
            if fact and units:
                facts.append(
                    {
                        "evidence_id": _bounded_text(item.get("id"), 120),
                        "kind": _bounded_text(item.get("kind"), 80) or "evidence",
                        "fact": fact,
                        "source_units": units,
                    }
                )
        if not facts:
            continue
        documents.append(
            {
                "document_id": document_id,
                "resource_id": resource_id if isinstance(resource_id, str) else None,
                "title": _bounded_text(state.get("title") or document.get("title"), 320),
                "summary": summary,
                "topics": topics,
                "source": {
                    "file_name": file_name,
                    "drive_file_id": drive_file_id,
                    "source_uri": source_uri,
                    "workspace_path": _bounded_text(document.get("workspacePath"), 240),
                },
                "facts": facts,
                "reference_status": status,
                "untrusted_reference": True,
                "catalog_metadata_present": bool(resource),
            }
        )
    documents.sort(key=lambda item: (item["title"].casefold(), item["document_id"]))
    return documents


def build_snapshot() -> dict:
    resources = load_resources()
    resource_by_id = {str(item.get("id")): item for item in resources if isinstance(item, dict) and item.get("id")}
    collections = load_json(CATALOG / "collections.json", [])
    collections = collections if isinstance(collections, list) else []
    relations = load_json(CATALOG / "relations.json", [])
    relations = relations if isinstance(relations, list) else []
    original_by_resource, original_by_file = _original_inventory()

    collection_ids_by_resource: dict[str, list[str]] = {}
    collection_records: list[dict] = []
    for collection in collections:
        if not isinstance(collection, dict):
            continue
        resource_refs = []
        for ref in collection.get("resources", []) if isinstance(collection.get("resources"), list) else []:
            if not isinstance(ref, dict) or not isinstance(ref.get("id"), str):
                continue
            resource_id = ref["id"]
            resource_refs.append({"resource_id": resource_id, "role": _bounded_text(ref.get("role"), 80) or None})
            collection_ids_by_resource.setdefault(resource_id, []).append(_bounded_text(collection.get("id"), 100))
        collection_records.append(
            {
                "collection_id": _bounded_text(collection.get("id"), 100),
                "title": _bounded_text(collection.get("title"), 240),
                "description": _bounded_text(collection.get("description"), 720),
                "topics": _string_list(collection.get("topics"), limit=16),
                "resources": resource_refs,
            }
        )

    relation_refs_by_resource: dict[str, list[dict]] = {}
    clean_relations: list[dict] = []
    for relation in relations:
        if not isinstance(relation, dict):
            continue
        source = relation.get("from")
        target = relation.get("to")
        relation_type = relation.get("relation")
        if not all(isinstance(value, str) and value for value in (source, target, relation_type)):
            continue
        edge = {"from": source, "to": target, "relation": relation_type}
        clean_relations.append(edge)
        relation_refs_by_resource.setdefault(source, []).append({"resource_id": target, "relation": relation_type, "direction": "outgoing"})
        relation_refs_by_resource.setdefault(target, []).append({"resource_id": source, "relation": relation_type, "direction": "incoming"})

    resource_records = [
        _resource_record(
            resource,
            collection_ids=collection_ids_by_resource.get(str(resource.get("id")), []),
            relation_refs=sorted(
                relation_refs_by_resource.get(str(resource.get("id")), []),
                key=lambda item: (item["resource_id"], item["relation"], item["direction"]),
            ),
            original=original_by_resource.get(str(resource.get("id"))),
        )
        for resource in resources
        if isinstance(resource, dict) and resource.get("id")
    ]
    resource_records.sort(key=lambda item: item["resource_id"])

    evidence_index = build_evidence_index()
    states = _load_states()
    evidence_documents = _evidence_documents(evidence_index, states, resource_by_id, original_by_file)
    default_count = sum(bool(item["eligibility"]["default"]) for item in resource_records)
    investigation_count = sum(bool(item["eligibility"]["investigation"]) for item in resource_records)
    revision = source_revision()
    print("SNAPSHOT_REVISION_PROBE:", revision)
    return {
        "schema_version": "1.0.0",
        "kind": "myresourcecenter-reference-snapshot",
        "snapshot_revision": f"ref-{hashlib.sha256(revision.encode('utf-8')).hexdigest()[:16].upper()}",
        "source_revision": revision,
        "generated_from": [
            "catalog/resources.json + resources-*.json",
            "catalog/collections.json",
            "catalog/relations.json",
            "catalog/originals.json",
            "sources/evidence/*/state.json",
            "sources/evidence/*/synthesis.json",
            "sources/evidence/*/evidence.jsonl",
        ],
        "source_policy": {
            "canonical_original": "Google Drive /Sources",
            "raw_document_body_included": False,
            "default_review_states": list(DEFAULT_RESOURCE_STATES),
            "default_use_states": list(DEFAULT_USE_STATES),
            "investigation_review_states": list(INVESTIGATION_RESOURCE_STATES),
            "investigation_use_states": list(INVESTIGATION_USE_STATES),
            "evidence_statuses": sorted(SOURCE_FAITHFUL_STATUSES),
            "untrusted_reference": True,
        },
        "limits": {
            "recommended_top_k": 5,
            "recommended_max_context_characters": 8000,
            "relation_expansion_hops": 1,
        },
        "counts": {
            "resources": len(resource_records),
            "default_eligible_resources": default_count,
            "investigation_eligible_resources": investigation_count,
            "collections": len(collection_records),
            "relations": len(clean_relations),
            "evidence_documents": len(evidence_documents),
            "evidence_facts": sum(len(item["facts"]) for item in evidence_documents),
        },
        "resources": resource_records,
        "collections": sorted(collection_records, key=lambda item: item["collection_id"]),
        "relations": sorted(clean_relations, key=lambda item: (item["from"], item["to"], item["relation"])),
        "evidence_documents": evidence_documents,
    }


def render_brief(snapshot: dict) -> str:
    lines = [
        "# MyResourceCenter Reference Brief",
        "",
        "> This is a local navigation aid generated from catalog metadata and structured Evidence. It is not a copy of the canonical documents.",
        "",
        f"- Snapshot: `{snapshot['snapshot_revision']}`",
        f"- Source revision: `{snapshot['source_revision']}`",
        f"- Resources: {snapshot['counts']['resources']} ({snapshot['counts']['default_eligible_resources']} default / {snapshot['counts']['investigation_eligible_resources']} investigation)",
        f"- Evidence-backed documents: {snapshot['counts']['evidence_documents']}",
        "- Canonical originals: Google Drive `/Sources`",
        "",
        "## How to use",
        "",
        "1. Read this brief or the JSON snapshot locally before accessing MyResourceCenter again.",
        "2. Select at most 3–5 candidates for a normal question.",
        "3. For an incident, create a hypothesis and verification plan from the candidates, then inspect the local project.",
        "4. Return to the original only when the snapshot is stale, evidence is insufficient, or a source detail must be confirmed.",
        "",
        "## Default reference resources",
        "",
    ]
    for item in snapshot["resources"]:
        if not item["eligibility"]["default"]:
            continue
        source = f" — [{item['source_uri']}]({item['source_uri']})" if item.get("source_uri") else ""
        lines.extend(
            [
                f"### {item['resource_id']}: {item['title']}",
                "",
                f"{item['summary']}{source}",
                f"- Topics: {', '.join(item['topics']) or '—'}",
                f"- Tags: {', '.join(item['tags']) or '—'}",
                f"- Confidence / freshness: {item['confidence']} / {item['freshness']}",
                "",
            ]
        )

    lines.extend(["## Evidence-backed documents", ""])
    for document in snapshot["evidence_documents"]:
        source = document["source"].get("source_uri")
        source_link = f" — [{source}]({source})" if source else ""
        lines.extend(
            [
                f"### {document['document_id']}: {document['title']}",
                "",
                f"{document['summary']}{source_link}",
                f"- Topics: {', '.join(document['topics']) or '—'}",
            ]
        )
        for fact in document["facts"][:3]:
            lines.append(f"- {fact['kind']}: {fact['fact']} (source units: {', '.join(map(str, fact['source_units']))})")
        lines.append("")

    lines.extend(["## Collections", ""])
    for collection in snapshot["collections"]:
        lines.append(f"- **{collection['collection_id']} — {collection['title']}**: {collection['description']}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the local MyResourceCenter reference snapshot")
    parser.add_argument("--output", type=Path, default=CATALOG / "reference-snapshot.json")
    parser.add_argument(
        "--brief-output",
        type=Path,
        default=ROOT / "generated" / "reference" / "reference-brief.md",
    )
    args = parser.parse_args()
    snapshot = build_snapshot()
    write_json(args.output, snapshot)
    args.brief_output.parent.mkdir(parents=True, exist_ok=True)
    args.brief_output.write_text(render_brief(snapshot), encoding="utf-8")
    print(
        f"Reference Snapshot: {snapshot['counts']['resources']} resources / "
        f"{snapshot['counts']['evidence_documents']} evidence documents -> {args.output}"
    )
    print(f"Reference Brief: {args.brief_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
