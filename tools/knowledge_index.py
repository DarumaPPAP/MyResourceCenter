from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"

HEADING_RE = re.compile(r"^(#{2,4})\s+(.+?)\s*$")
PAGE_RE = re.compile(r"\bpp?\.\s*(\d+)(?:\s*[-–—]\s*(\d+))?", re.IGNORECASE)
SLIDE_RE = re.compile(r"\bslides?\s+(\d+)(?:\s*[-–—]\s*(\d+))?", re.IGNORECASE)
RANGE_RE = re.compile(r"\b(\d+)\s*[-–—]\s*(\d+)\b")
NUMBER_RE = re.compile(r"\b(\d+)\b")
SPACE_RE = re.compile(r"\s+")
LEADING_NUMBER_RE = re.compile(r"^\d+(?:\.\d+)*\.\s*")


@dataclass(frozen=True)
class SectionChunk:
    heading: str
    level: int
    anchor: str
    line_start: int
    line_end: int
    body: str


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stable_document_id(document: dict) -> str:
    identity = document.get("path") or document.get("file")
    if not isinstance(identity, str) or not identity:
        raise ValueError("document requires path or file for deterministic identity")
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12].upper()
    return f"DOC-{digest}"


def stable_id(prefix: str, *parts: str, length: int = 16) -> str:
    payload = "\x1f".join(parts)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:length].upper()
    return f"{prefix}-{digest}"


def github_anchor(heading: str) -> str:
    value = heading.strip().lower()
    value = value.replace("`", "").replace("*", "").replace("_", "")
    chars: list[str] = []
    for char in value:
        category = unicodedata.category(char)
        if char.isspace() or char == "-":
            chars.append("-")
        elif category.startswith("P") or category.startswith("S"):
            continue
        else:
            chars.append(char)
    anchor = re.sub(r"-+", "-", "".join(chars)).strip("-")
    return anchor or stable_id("section", heading, length=10).lower()


def normalize_heading(heading: str) -> str:
    return SPACE_RE.sub(" ", LEADING_NUMBER_RE.sub("", heading).strip()).casefold()


def extract_summary(body: str, limit: int = 320) -> str:
    pieces: list[str] = []
    in_fence = False
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence or not line:
            continue
        if line.startswith(("<!--", "![", "|---", "| ---")):
            continue
        if line.startswith("|") and line.endswith("|"):
            continue
        line = re.sub(r"^[-*+>]\s*", "", line)
        line = re.sub(r"^\d+\.\s+", "", line)
        line = re.sub(r"\[(.*?)\]\([^)]*\)", r"\1", line)
        line = line.replace("**", "").replace("__", "").replace("`", "")
        line = SPACE_RE.sub(" ", line).strip()
        if line:
            pieces.append(line)
        if sum(len(piece) for piece in pieces) >= limit:
            break
    summary = " ".join(pieces)
    return summary[:limit].rstrip()


def parse_markdown_sections(text: str) -> list[SectionChunk]:
    lines = text.splitlines()
    headings: list[tuple[int, int, str]] = []
    in_fence = False

    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(raw)
        if match:
            headings.append((index, len(match.group(1)), match.group(2).strip()))

    anchors: dict[str, int] = {}
    chunks: list[SectionChunk] = []
    for position, (start_index, level, heading) in enumerate(headings):
        end_index = len(lines)
        for next_index, next_level, _ in headings[position + 1 :]:
            if next_level <= level:
                end_index = next_index
                break

        base_anchor = github_anchor(heading)
        count = anchors.get(base_anchor, 0)
        anchors[base_anchor] = count + 1
        anchor = base_anchor if count == 0 else f"{base_anchor}-{count}"
        body = "\n".join(lines[start_index + 1 : end_index])
        chunks.append(
            SectionChunk(
                heading=heading,
                level=level,
                anchor=anchor,
                line_start=start_index + 1,
                line_end=end_index,
                body=body,
            )
        )
    return chunks


def split_markdown_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    return [part.strip() for part in stripped.strip("|").split("|")]


def parse_source_location(value: str, source_format: str) -> dict | None:
    text = SPACE_RE.sub(" ", value.strip())
    match = PAGE_RE.search(text)
    location_type = "page"
    if not match:
        match = SLIDE_RE.search(text)
        location_type = "slide"

    # Bare ranges / numbers are accepted only when the entire Source範囲 cell is
    # the location. This prevents unrelated years or version numbers such as
    # "CEDEC 2024 overview" from being promoted into fabricated Evidence locations.
    if not match:
        match = RANGE_RE.fullmatch(text)
        if match:
            location_type = "slide" if source_format.upper() == "PPTX" else "page"
    if not match:
        match = NUMBER_RE.fullmatch(text)
        if match:
            location_type = "slide" if source_format.upper() == "PPTX" else "page"

    if not match:
        return None

    start = int(match.group(1))
    end_group = match.group(2) if match.lastindex and match.lastindex >= 2 else None
    end = int(end_group) if end_group else start
    return {
        "type": location_type,
        "start": start,
        "end": end,
        "notes": "notes" in text.casefold(),
        "sourceText": text,
    }


def parse_coverage_evidence(text: str, document: dict) -> list[dict]:
    lines = text.splitlines()
    heading_index = None
    for index, line in enumerate(lines):
        if line.strip() in ("## 原資料カバレッジ", "## Source Coverage Map", "## Source Coverage"):
            heading_index = index
            break
    if heading_index is None:
        return []

    rows: list[list[str]] = []
    started = False
    for line in lines[heading_index + 1 :]:
        cells = split_markdown_table_row(line)
        if not cells:
            if started:
                break
            continue
        started = True
        if len(cells) < 3:
            continue
        if cells[0].casefold() in {"source範囲", "source range", "source"}:
            continue
        if all(set(cell) <= {"-", ":", " "} for cell in cells[:3]):
            continue
        rows.append(cells[:3])

    document_id = stable_document_id(document)
    evidence: list[dict] = []
    for source_range, topic, section in rows:
        location = parse_source_location(source_range, document.get("sourceFormat", ""))
        if location is None:
            continue
        evidence.append(
            {
                "id": stable_id("EVD", document_id, source_range, topic, section),
                "topic": topic,
                "sourceLocation": location,
                "section": section,
            }
        )
    return evidence


def canonical_domains(tags: list[str], taxonomy: dict) -> list[str]:
    registry = taxonomy.get("tags", {}) if isinstance(taxonomy, dict) else {}
    domains = {
        entry.get("domain")
        for tag in tags
        for entry in [registry.get(tag, {})]
        if isinstance(entry, dict) and entry.get("domain")
    }
    return sorted(domains)


def match_evidence_ids(heading: str, evidence: list[dict]) -> list[str]:
    normalized_heading = normalize_heading(heading)
    matches: list[str] = []
    for item in evidence:
        section = str(item.get("section", ""))
        candidates = [normalize_heading(part) for part in section.split("/")]
        if any(
            candidate
            and len(candidate) >= 4
            and (candidate in normalized_heading or normalized_heading in candidate)
            for candidate in candidates
        ):
            matches.append(item["id"])
    return sorted(matches)
