from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
EVIDENCE_ROOT = ROOT / "sources" / "evidence"
CEDEC_RESOURCE_SHARD = CATALOG / "resources-06.json"

V2_MARKER = "<!-- KNOWLEDGE_ENHANCED_V2 -->"
DRIVE_RE = re.compile(r"(?:gdrive://|/d/)([A-Za-z0-9_-]+)")
META_RE_TEMPLATE = r"^\s*{key}:\s*(.*?)\s*$"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def drive_id(value: str | None) -> str | None:
    if not value:
        return None
    match = DRIVE_RE.search(value)
    return match.group(1) if match else None


def clean_inline(value: object) -> str:
    text = str(value or "").replace("\r", " ").replace("\n", " ").strip()
    return re.sub(r"\s+", " ", text)


def clean_heading(value: object) -> str:
    text = clean_inline(value).replace("#", "＃").replace("|", "｜")
    return text or "Source Evidence"


def clean_cell(value: object) -> str:
    return clean_inline(value).replace("|", "｜")


def source_label(location: dict | None) -> str:
    if not isinstance(location, dict):
        return "Source Unit不明"
    kind = location.get("type", "page")
    start = location.get("start")
    end = location.get("end", start)
    if start is None:
        return "Source Unit不明"
    prefix = "slide" if kind == "slide" else "p."
    if start == end:
        return f"{prefix} {start}"
    return f"{prefix} {start}-{end}"


def markdown_meta(text: str, key: str) -> str | None:
    match = re.search(META_RE_TEMPLATE.format(key=re.escape(key)), text, flags=re.MULTILINE)
    return clean_inline(match.group(1)) if match else None


def load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    for raw in path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if raw:
            rows.append(json.loads(raw))
    return rows


def resource_map() -> dict[str, dict]:
    resources = load_json(CEDEC_RESOURCE_SHARD)
    selected = {}
    for row in resources:
        if "CEDEC2026" not in (row.get("tags") or []):
            continue
        source_drive = drive_id(row.get("url"))
        if not source_drive:
            raise RuntimeError(f"CEDEC2026 resource has no Drive ID: {row.get('id')}")
        selected[source_drive] = row
    return selected


def workspace_rows(resources_by_drive: dict[str, dict]) -> list[tuple[Path, dict, dict]]:
    rows: list[tuple[Path, dict, dict]] = []
    mapped: set[str] = set()
    for state_path in sorted(EVIDENCE_ROOT.glob("DOC-*/state.json")):
        state = load_json(state_path)
        source_drive = drive_id(state.get("sourcePath"))
        if source_drive not in resources_by_drive:
            continue
        rows.append((state_path.parent, state, resources_by_drive[source_drive]))
        mapped.add(source_drive)

    missing = sorted(set(resources_by_drive) - mapped)
    if missing:
        raise RuntimeError(
            "CEDEC2026 resources without Evidence Workspace: " + ", ".join(missing)
        )
    return rows


def group_evidence(evidence: list[dict], major_topics: list[str]) -> list[tuple[str, list[dict]]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in evidence:
        grouped[clean_heading(item.get("topic"))].append(item)

    ordered: list[tuple[str, list[dict]]] = []
    used: set[str] = set()
    for topic in major_topics:
        key = clean_heading(topic)
        if key in grouped and key not in used:
            ordered.append((key, grouped[key]))
            used.add(key)
    for key in sorted(grouped):
        if key not in used:
            ordered.append((key, grouped[key]))
    return ordered


def render_relation(value: object) -> str:
    if isinstance(value, str):
        return clean_inline(value)
    if isinstance(value, dict):
        parts = [f"{clean_inline(k)}={clean_inline(v)}" for k, v in value.items()]
        return "; ".join(parts)
    if isinstance(value, list):
        return "; ".join(render_relation(x) for x in value)
    return clean_inline(value)


def build_note(workspace: Path, state: dict, resource: dict) -> str:
    synthesis = load_json(workspace / "synthesis.json")
    evidence = load_jsonl(workspace / "evidence.jsonl")
    title = clean_inline(resource.get("title")) or Path(state["markdownPath"]).stem
    coverage = clean_inline(state.get("coverageStatus")) or "unknown"
    finalization = clean_inline(state.get("finalizationStatus")) or "unknown"
    unit_kind = clean_inline(state.get("unitKind")) or "unit"
    total_units = state.get("totalUnits", 0)
    source_format = "PDF" if unit_kind == "page" else "SourceDeck"
    source_scope = "full" if coverage == "complete" else "partial"
    document_id = clean_inline(state.get("documentId"))
    resource_id = clean_inline(resource.get("id"))
    source_url = clean_inline(resource.get("url"))
    thesis = clean_inline(synthesis.get("documentThesis"))
    major_topics = [clean_inline(x) for x in synthesis.get("majorTopics", []) if clean_inline(x)]
    grouped = group_evidence(evidence, major_topics)

    lines = [
        V2_MARKER,
        "<!--",
        "tags: CEDEC2026, SourceEvidence",
        "level: source-backed / synthesis",
        "engine: source-specific",
        f"source_format: {source_format}",
        f"source_scope: {source_scope}",
        f"coverage_status: {coverage}",
        "language: ja",
        f"source_units: {total_units}",
        f"document_id: {document_id}",
        f"source_resource: {resource_id}",
        f"original: {title}",
        "-->",
        "",
        f"# {title}",
        "",
        "## この資料で分かること",
        "",
    ]
    if thesis:
        lines += [thesis, ""]
    if coverage == "complete" and finalization == "complete":
        lines += [
            f"Evidence Workspaceでは原資料の **{total_units} {unit_kind}** を処理済みで、"
            "以下はそのSource EvidenceとSynthesisだけを使ってHuman Noteへ再構成している。",
            "",
        ]
    else:
        lines += [
            f"> **Coverage: {coverage} / Finalization: {finalization}**  "
            f"このノートは確認済みEvidenceだけを対象とする暫定版。未視認Source Unitを補完した完全版としては扱わない。",
            "",
        ]

    if major_topics:
        lines += ["主な論点は次の通り。", ""]
        lines += [f"- {topic}" for topic in major_topics]
        lines.append("")

    lines += ["---", ""]

    for topic, items in grouped:
        lines += [f"## {topic}", ""]
        for item in items:
            claim = clean_inline(item.get("claim"))
            if not claim:
                continue
            label = source_label(item.get("sourceLocation"))
            importance = clean_inline(item.get("importance"))
            evidence_type = clean_inline(item.get("type"))
            suffix_parts = [x for x in (evidence_type, importance, label) if x]
            suffix = " / ".join(suffix_parts)
            lines += [f"- {claim}  ", f"  *Source: {suffix}*", ""]
        if not items:
            lines += ["このTopicに直接紐づくEvidenceはWorkspace内に記録されていない。", ""]

    relationships = synthesis.get("relationships") or []
    lines += ["## Evidence間の関係", ""]
    if relationships:
        for relation in relationships:
            lines.append(f"- {render_relation(relation)}")
    else:
        lines.append("Workspaceでは追加の因果関係・依存関係を確定していない。Evidenceの並び以上の因果はここでは補わない。")
    lines.append("")

    open_questions = synthesis.get("openQuestions") or []
    contradictions = synthesis.get("contradictions") or []
    lines += ["## 制約・未解決事項", ""]
    if coverage != "complete" or finalization != "complete":
        failed = state.get("failedUnits") or []
        if failed:
            lines.append(f"- 未完了Source Unit: {len(failed)}件。")
        else:
            lines.append("- Workspaceはpartial/provisional。Source全体を確認済みとはみなさない。")
    for item in open_questions:
        lines.append(f"- Open Question: {render_relation(item)}")
    for item in contradictions:
        lines.append(f"- Contradiction: {render_relation(item)}")
    if coverage == "complete" and finalization == "complete" and not open_questions and not contradictions:
        lines.append("- Workspace上、未解決Questionや明示的Contradictionは記録されていない。")
    lines.append("")

    lines += [
        "## 情報境界",
        "",
        "- 本ノートの事実記述は、このDocument IDの `evidence.jsonl` と `synthesis.json` に限定している。",
        "- 一般知識・Web情報・Unity/Unreal等への移植判断は混ぜていない。",
        "- Evidenceにない因果関係、性能値、採用理由は補完していない。",
    ]
    if coverage != "complete" or finalization != "complete":
        lines.append("- `partial / provisional` の資料は、未確認範囲に重要情報が残る可能性があるため完全版として扱わない。")
    lines.append("")

    lines += [
        "## 原資料カバレッジ",
        "",
        "| Source範囲 | Topic | Section |",
        "|---|---|---|",
    ]
    if evidence:
        for item in evidence:
            label = clean_cell(source_label(item.get("sourceLocation")))
            topic = clean_cell(item.get("topic"))
            lines.append(f"| {label} | {topic} | {topic} |")
    else:
        lines.append("| Source Unit不明 | Evidence未記録 | 情報境界 |")
    lines.append("")

    lines += [
        "## Source / Evidence Workspace",
        "",
        f"- Resource: `{resource_id}`",
        f"- Document: `{document_id}`",
        f"- Coverage: `{coverage}`",
        f"- Finalization: `{finalization}`",
        f"- Evidence records: `{len(evidence)}`",
        f"- Source: {source_url}",
        "",
    ]
    return "\n".join(lines)


def ensure_document_row(docs: list[dict], state: dict, resource: dict, note_text: str) -> None:
    path = state["markdownPath"]
    existing = next((row for row in docs if row.get("path") == path), None)
    if existing is not None:
        return

    original = markdown_meta(note_text, "original") or clean_inline(resource.get("title"))
    source_format = markdown_meta(note_text, "source_format") or (
        "PDF" if state.get("unitKind") == "page" else "SourceDeck"
    )
    docs.append(
        {
            "file": Path(path).name,
            "path": path,
            "title": clean_inline(resource.get("title")),
            "original": original,
            "sourceFormat": source_format,
            "level": "source-backed / synthesis",
            "engine": "source-specific",
            "tags": ["CEDEC2026"],
            "imageCount": 0,
            "images": [],
            "localizedImageCount": 0,
            "sourceImages": [],
            "sourceImageCount": 0,
        }
    )


def ensure_original_row(originals: list[dict], resource: dict) -> None:
    source_drive = drive_id(resource.get("url"))
    if any(row.get("driveId") == source_drive for row in originals):
        return
    originals.append(
        {
            "kind": "drive",
            "file": clean_inline(resource.get("title")),
            "driveId": source_drive,
            "sizeBytes": None,
            "url": resource.get("url"),
        }
    )


def update_meta(meta: dict, docs: list[dict], originals: list[dict]) -> None:
    display_images = {
        image
        for doc in docs
        for image in (doc.get("images") or [])
    }
    localized_images = {image for image in display_images if image.endswith("_ja.svg")}
    source_images = {
        image
        for doc in docs
        for image in (doc.get("sourceImages") or [])
    }
    meta["generatedAt"] = "2026-08-13"
    meta["documentCount"] = len(docs)
    meta["originalCount"] = len(originals)
    meta["imageCount"] = len(display_images)
    meta["localizedImageCount"] = len(localized_images)
    meta["sourceImageCount"] = len(source_images)
    meta["imageAssetCount"] = len(display_images | source_images)


def main() -> None:
    resources_by_drive = resource_map()
    workspaces = workspace_rows(resources_by_drive)

    docs_path = CATALOG / "documents.json"
    originals_path = CATALOG / "originals.json"
    meta_path = CATALOG / "meta.json"
    docs = load_json(docs_path)
    originals = load_json(originals_path)
    meta = load_json(meta_path)

    generated = 0
    preserved = 0
    for workspace, state, resource in workspaces:
        note_path = ROOT / state["markdownPath"]
        if note_path.exists():
            note_text = note_path.read_text(encoding="utf-8")
            if V2_MARKER not in note_text:
                raise RuntimeError(f"Existing CEDEC note is not Human V2: {state['markdownPath']}")
            preserved += 1
        else:
            note_text = build_note(workspace, state, resource)
            note_path.parent.mkdir(parents=True, exist_ok=True)
            note_path.write_text(note_text, encoding="utf-8")
            generated += 1

        ensure_document_row(docs, state, resource, note_text)
        ensure_original_row(originals, resource)

    docs.sort(key=lambda row: row.get("path", "").casefold())
    originals.sort(key=lambda row: (str(row.get("file", "")).casefold(), str(row.get("driveId", ""))))
    update_meta(meta, docs, originals)

    write_json(docs_path, docs)
    write_json(originals_path, originals)
    write_json(meta_path, meta)

    print(
        "CEDEC2026 materialization:",
        f"resources={len(resources_by_drive)}",
        f"workspaces={len(workspaces)}",
        f"generated_notes={generated}",
        f"preserved_notes={preserved}",
        f"documents={len(docs)}",
        f"originals={len(originals)}",
    )


if __name__ == "__main__":
    main()
