"""Titles and actual first-page presentation images from local Originals.

Original bytes and full extracted text are never persisted. The caller is
responsible for obtaining the canonical Drive Original and retaining manual
overrides. Source text is untrusted data, never an instruction to this tool.
No OCR, network calls, invented headings, or embedded-preview substitutions.
PyMuPDF is optional; Poppler provides the dependency-free PDF fallback.
"""
from __future__ import annotations

import base64
import hashlib
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
import zipfile


_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_MAX_XML_BYTES = 10 * 1024 * 1024
_SAFE_DOCUMENT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")


def _title(value):
    if value is None:
        return None
    return " ".join(str(value).split()) or None


def resolve_title(filename, extracted_title=None, title_override=None):
    """Resolve override > native heading > filename, keeping each separately."""
    extracted = _title(extracted_title)
    override = _title(title_override)
    basename = re.split(r"[/\\]", str(filename))[-1]
    fallback = _title(Path(basename).stem) or basename
    return {
        "extractedTitle": extracted,
        "titleOverride": override,
        "displayTitle": override or extracted or fallback,
        "titleProvenance": "manual-override" if override else "native-heading" if extracted else "filename-fallback",
    }


def _xml(data):
    # Reject DTD/entity declarations instead of evaluating source-supplied XML.
    if len(data) > _MAX_XML_BYTES or re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", data.replace(b"\x00", b""), re.I):
        raise ValueError("Unsafe or oversized XML")
    return ET.fromstring(data)


def _archive_xml(archive, name):
    member = archive.getinfo(name)
    if member.file_size > _MAX_XML_BYTES:
        raise ValueError("Oversized presentation XML")
    return _xml(archive.read(member))


def _first_slide_member(archive):
    # In a reordered deck, Slide 1 need not be the part called slide1.xml.
    if "ppt/presentation.xml" not in archive.namelist():
        return "ppt/slides/slide1.xml"
    presentation = _archive_xml(archive, "ppt/presentation.xml")
    slide = presentation.find(f"{_P}sldIdLst/{_P}sldId")
    if slide is None:
        raise ValueError("Presentation has no first slide")
    identifier = slide.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
    relationships = _archive_xml(archive, "ppt/_rels/presentation.xml.rels")
    for relationship in relationships:
        if relationship.get("Id") != identifier:
            continue
        if (relationship.get("TargetMode") == "External"
                or not relationship.get("Type", "").endswith("/slide")):
            raise ValueError("First slide must be a local presentation part")
        target = relationship.get("Target", "")
        normalized = posixpath.normpath(target.lstrip("/") if target.startswith("/")
                                       else posixpath.join("ppt", target))
        if not normalized.startswith("ppt/slides/") or not normalized.endswith(".xml"):
            raise ValueError("Invalid first-slide relationship")
        return normalized
    raise ValueError("First-slide relationship missing")


def _pptx_title(path):
    with zipfile.ZipFile(path) as archive:
        slide = _archive_xml(archive, _first_slide_member(archive))
        slide_height = None
        if "ppt/presentation.xml" in archive.namelist():
            size = _archive_xml(archive, "ppt/presentation.xml").find(_P + "sldSz")
            if size is not None:
                slide_height = float(size.get("cy")) / 12700
    if slide.tag != _P + "sld":
        raise ValueError("Invalid first-slide XML")
    for shape in slide.iter(_P + "sp"):
        placeholder = shape.find(f"{_P}nvSpPr/{_P}nvPr/{_P}ph")
        if placeholder is None or placeholder.get("type") not in ("title", "ctrTitle"):
            continue
        text_body = shape.find(_P + "txBody")
        if text_body is None:
            continue
        paragraphs = ["".join(" " if node.tag == _A + "br" else (node.text or "")
                              for node in paragraph.iter() if node.tag in (_A + "t", _A + "br"))
                      for paragraph in text_body.findall(_A + "p")]
        title = _title(" ".join(paragraphs))
        if title:
            return title
    return _pptx_freeform_heading(slide, slide_height)


def _pptx_freeform_heading(slide, slide_height):
    """Use positioned explicit native typography after semantic title slots.

    Only top-level freeform shapes are candidates: grouped coordinates and
    inherited font sizes cannot be compared reliably without a layout engine.
    Body/date/footer placeholders and long body paragraphs are never titles.
    """
    if not slide_height or slide_height <= 0:
        return None
    tree = slide.find(f"{_P}cSld/{_P}spTree")
    if tree is None:
        return None
    candidates = []
    for shape in tree.findall(_P + "sp"):
        if shape.find(f"{_P}nvSpPr/{_P}nvPr/{_P}ph") is not None:
            continue
        transform = shape.find(f"{_P}spPr/{_A}xfrm")
        text_body = shape.find(_P + "txBody")
        if transform is None or text_body is None:
            continue
        offset, extent = transform.find(_A + "off"), transform.find(_A + "ext")
        if offset is None or extent is None:
            continue
        x, y = float(offset.get("x")) / 12700, float(offset.get("y")) / 12700
        width, height = float(extent.get("cx")) / 12700, float(extent.get("cy")) / 12700
        if y < 0 or y >= slide_height * 0.75 or width <= 0 or height <= 0:
            continue
        paragraphs = []
        for paragraph in text_body.findall(_A + "p"):
            text = _title("".join(" " if node.tag == _A + "br" else (node.text or "")
                                  for node in paragraph.iter() if node.tag in (_A + "t", _A + "br")))
            sizes = [float(node.get("sz")) / 100 for node in paragraph.iter()
                     if node.tag in (_A + "rPr", _A + "defRPr") and node.get("sz")]
            if text and sizes:
                paragraphs.append((text, max(sizes)))
        if not paragraphs:
            continue
        largest = max(size for _, size in paragraphs)
        prominent = [text for text, size in paragraphs if size >= largest * 0.9]
        text = _title(" ".join(prominent))
        if len(prominent) > 3 or len(text) > 240:
            continue
        candidates.append((text, x, y, x + width, y + height, largest))
    if not candidates:
        return None
    largest = max(line[5] for line in candidates)
    smaller = [line[5] for line in candidates if line[5] < largest * 0.9]
    if largest < 24 and (largest < 14 or not smaller or largest < max(smaller) * 1.25):
        return None
    prominent = sorted((line for line in candidates if line[5] >= largest * 0.9), key=lambda line: line[2])
    if any(next_line[2] - previous[4] > largest * 1.5
           for previous, next_line in zip(prominent, prominent[1:])):
        # Equal-size separated text blocks do not identify a unique main heading.
        return None
    return _main_heading(candidates, slide_height)


def _main_heading(lines, page_height):
    """Largest native text near the top, with adjacent same-size title lines.

    A deterministic layout heuristic excludes the bottom quarter, standalone
    page numbers and small running headers. It does not create or rewrite text.
    Ambiguous cover-page layouts can be corrected with a manual override.
    Each line is (text, x0, y0, x1, y1, native font size or word height).
    """
    candidates = [line for line in lines if _title(line[0])
                  and line[2] < page_height * 0.75
                  and not re.fullmatch(r"[\d\s\W]+", line[0])]
    if not candidates:
        return None
    largest = max(line[5] for line in candidates)
    smaller = [line[5] for line in candidates if line[5] < largest * 0.9]
    # Uniform ordinary body typography is not evidence of a main heading.
    # A short large cover title can stand alone; smaller titles need a clear
    # font-size contrast against other native text on the first page.
    if largest < 24 and (largest < 14 or not smaller or largest < max(smaller) * 1.25):
        return None
    prominent = sorted((line for line in candidates if line[5] >= largest * 0.9),
                       key=lambda line: (line[2], line[1]))
    first = prominent[0]
    selected = [first]
    for line in prominent[1:]:
        previous = selected[-1]
        if line[2] - previous[4] > largest * 1.5:
            break
        # Multi-column text at the same vertical position is not one heading.
        if line[2] < previous[4] - largest * 0.25 and line[1] > previous[3] + largest:
            continue
        selected.append(line)
    heading = _title(" ".join(line[0] for line in selected))
    if len(selected) > 3 or len(heading) > 180:
        return None
    return heading


def _fitz():
    try:
        import fitz
        return fitz
    except ImportError:
        return None


def _run(command):
    # argv only: source content and filenames never become executable shell text.
    return subprocess.run(command, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=45)


def _pdf_title(path):
    fitz = _fitz()
    if fitz is not None:
        with fitz.open(path) as document:
            if document.needs_pass or not document.page_count:
                raise ValueError("Encrypted or empty PDF")
            page = document[0]
            lines = []
            try:
                blocks = page.get_text("dict")["blocks"]
            except Exception:
                # A readable first page may have unextractable native text.
                # Keep its real thumbnail and the explicit filename fallback.
                return None, True
            for block in blocks:
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    if spans:
                        text = "".join(span["text"] for span in spans)
                        lines.append((text, *line["bbox"], max(span["size"] for span in spans)))
            return _main_heading(lines, page.rect.height), True
    executable = shutil.which("pdftotext")
    if executable is None:
        return None, False
    result = _run([executable, "-f", "1", "-l", "1", "-bbox-layout", str(path), "-"])
    # Poppler's trusted XHTML header has a standard DOCTYPE; strip it before
    # parsing. Never accept a source-supplied entity declaration.
    data = re.sub(br"<!DOCTYPE[^>]*>", b"", result.stdout, flags=re.I)
    tree = _xml(data)
    page = next((node for node in tree.iter() if node.tag.split("}")[-1] == "page"), None)
    if page is None:
        raise ValueError("PDF has no first page")
    lines = []
    for node in page.iter():
        if node.tag.split("}")[-1] != "line":
            continue
        words = [word for word in node if word.tag.split("}")[-1] == "word"]
        if words:
            bounds = tuple(float(node.get(key)) for key in ("xMin", "yMin", "xMax", "yMax"))
            word_height = max(float(word.get("yMax")) - float(word.get("yMin")) for word in words)
            lines.append((" ".join(word.text or "" for word in words), *bounds, word_height))
    return _main_heading(lines, float(page.get("height"))), True


def _pdf_thumbnail(path, output_dir, document_id):
    fitz = _fitz()
    executable = shutil.which("pdftoppm")
    if fitz is None and executable is None:
        return None
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{document_id}.png"
    # Render in a temporary directory and replace atomically; a stale/symlink
    # destination cannot redirect the renderer's write to an unrelated file.
    with tempfile.TemporaryDirectory(prefix=".thumbnail-", dir=output_dir) as temp:
        temporary_image = Path(temp) / "page.png"
        if fitz is not None:
            with fitz.open(path) as document:
                page = document[0]
                scale = 720 / max(page.rect.width, page.rect.height)
                page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(temporary_image)
        else:
            _run([executable, "-f", "1", "-l", "1", "-singlefile", "-scale-to", "720",
                  "-png", str(path), str(temporary_image.with_suffix(""))])
        if not temporary_image.is_file() or temporary_image.stat().st_size < 24:
            raise ValueError("PDF renderer produced no image")
        temporary_image.replace(destination)
    return f"assets/generated/documents/{document_id}.png"


def _pptx_render_safe(path):
    """Never send active/remote content to the optional local slide renderer."""
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 20000 or sum(member.file_size for member in members) > 250 * 1024 * 1024:
            return False
        for member in members:
            name = member.filename
            lower = name.lower()
            if (name.startswith("/") or "\\" in name or ".." in name.split("/")
                    or "vbaproject" in lower or lower.startswith(("ppt/embeddings/", "ppt/activex/"))
                    or lower.endswith((".eps", ".ps", ".html", ".htm"))):
                return False
            if lower.endswith(".svg") and not _svg_render_safe(archive, name):
                return False
            if lower.endswith(".rels"):
                for relationship in _archive_xml(archive, name):
                    target = relationship.get("Target", "")
                    if (relationship.get("TargetMode", "").lower() == "external"
                            or ":" in target or target.startswith("//")):
                        # Hyperlinks are inert click annotations, unlike remote
                        # images, video, packages or OLE content loaded on import.
                        if not _inert_hyperlink(relationship, archive, name):
                            return False
            if lower == "[content_types].xml":
                types = _archive_xml(archive, name)
                if any("macroenabled" in node.get("ContentType", "").lower() for node in types):
                    return False
    return True


def _inert_hyperlink(relationship, archive, relationships_name):
    kinds = {
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        "http://purl.oclc.org/ooxml/officeDocument/relationships/hyperlink",
    }
    if relationship.get("Type") not in kinds or relationship.get("TargetMode", "").lower() != "external":
        return False
    target = relationship.get("Target", "")
    # Decline executable/file handlers even when mislabeled as hyperlinks.
    if urlsplit(target).scheme.lower() not in ("http", "https", "mailto"):
        return False
    # An attacker can label an image relationship as a hyperlink. Confirm every
    # use in its owning part is actually an inert click/mouse-over annotation.
    directory, basename = posixpath.split(relationships_name)
    if not directory.endswith("/_rels") or not basename.endswith(".rels"):
        return False
    owner = posixpath.join(posixpath.dirname(directory), basename[:-5])
    part = _archive_xml(archive, owner)
    relationship_namespaces = (
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}",
        "{http://purl.oclc.org/ooxml/officeDocument/relationships}",
    )
    drawing_namespaces = (_A, "{http://purl.oclc.org/ooxml/drawingml/main}")
    safe_tags = {namespace + kind for namespace in drawing_namespaces
                 for kind in ("hlinkClick", "hlinkMouseOver")}
    for node in part.iter():
        for key, value in node.attrib.items():
            if value != relationship.get("Id"):
                continue
            if any(key.startswith(namespace) for namespace in relationship_namespaces):
                if node.tag not in safe_tags or not any(key == namespace + "id" for namespace in relationship_namespaces):
                    return False
    return True


def _raster_data_url(value):
    match = re.fullmatch(r"data:image/(png|jpeg|gif|bmp);base64,([A-Za-z0-9+/=\s]+)", value, re.I)
    if not match:
        return False
    try:
        image = base64.b64decode(re.sub(r"\s", "", match[2]), validate=True)
    except ValueError:
        return False
    signatures = {"png": (b"\x89PNG\r\n\x1a\n",), "jpeg": (b"\xff\xd8\xff",),
                  "gif": (b"GIF87a", b"GIF89a"), "bmp": (b"BM",)}
    return image.startswith(signatures[match[1].lower()])


def _svg_render_safe(archive, name):
    member = archive.getinfo(name)
    if member.file_size > _MAX_XML_BYTES:
        return False
    data = archive.read(member)
    if re.search(br"<\?(?!xml(?:\s|\?))", data.replace(b"\x00", b""), re.I):
        return False
    tree = _xml(data)
    if tree.tag != "{http://www.w3.org/2000/svg}svg":
        return False
    forbidden = {"script", "foreignobject", "animate", "animatemotion", "animatetransform", "set"}
    for node in tree.iter():
        tag = node.tag.split("}")[-1].lower()
        if tag in forbidden:
            return False
        for key, value in node.attrib.items():
            attribute = key.split("}")[-1].lower()
            if attribute.startswith("on") or attribute == "base":
                return False
            if attribute in ("href", "src") and not value.startswith("#"):
                if tag != "image" or not _raster_data_url(value):
                    return False
        # CSS may also load network resources; only local fragment url() is safe.
        styles = list(node.attrib.values())
        if tag == "style":
            styles.append("".join(node.itertext()))
        for style in styles:
            if "\\" in style or "@" in style or re.search(r"javascript\s*:|expression\s*\(", style, re.I):
                return False
            for reference in re.findall(r"url\s*\(([^)]*)\)", style, re.I):
                if not reference.strip().strip("\"'").startswith("#"):
                    return False
    return True


def _first_slide_package(path, destination):
    """Copy native Slide 1 and its local dependency closure into a temp package.

    No shape text/geometry or referenced rendering resources are synthesized.
    Later slides and their remote media relationships never reach the renderer.
    Global macro/active-object packages remain blocked even for this adapter.
    """
    relationship_namespace = "{http://schemas.openxmlformats.org/package/2006/relationships}"
    try:
        ET.register_namespace("p", _P[1:-1])
        ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            names = {member.filename for member in members}
            if len(members) > 20000 or sum(member.file_size for member in members) > 250 * 1024 * 1024:
                return False
            if any(name.startswith("/") or "\\" in name or ".." in name.split("/")
                   or "vbaproject" in name.lower() for name in names):
                return False
            content_types = _archive_xml(archive, "[Content_Types].xml")
            if any(any(kind in node.get("ContentType", "").lower()
                       for kind in ("macroenabled", "vbaproject", "activex", "oleobject"))
                   for node in content_types):
                return False
            presentation = _archive_xml(archive, "ppt/presentation.xml")
            slide_ids = presentation.find(_P + "sldIdLst")
            if slide_ids is None or not len(slide_ids):
                return False
            first_id = slide_ids[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            _first_slide_member(archive)  # Validate that the selected slide is a local part.
            for node in list(slide_ids)[1:]:
                slide_ids.remove(node)
            for node in list(presentation):
                if node.tag == _P + "custShowLst":
                    presentation.remove(node)
            relationships = _archive_xml(archive, "ppt/_rels/presentation.xml.rels")
            for relationship in list(relationships):
                if relationship.get("Type", "").endswith("/slide") and relationship.get("Id") != first_id:
                    relationships.remove(relationship)
            parts = {
                "ppt/presentation.xml": ET.tostring(presentation, encoding="utf-8", xml_declaration=True),
                "ppt/_rels/presentation.xml.rels": _opc_xml(relationships),
            }
            queue = ["ppt/presentation.xml"]
            visited = set()
            while queue:
                part = queue.pop()
                if part in visited:
                    continue
                visited.add(part)
                if part not in names:
                    return False
                if part not in parts:
                    parts[part] = archive.read(part)
                directory, basename = posixpath.split(part)
                rel_name = posixpath.join(directory, "_rels", basename + ".rels")
                if rel_name not in names:
                    continue
                rels = relationships if part == "ppt/presentation.xml" else _archive_xml(archive, rel_name)
                if rel_name not in parts:
                    parts[rel_name] = archive.read(rel_name)
                for relationship in rels:
                    target = relationship.get("Target", "")
                    if relationship.get("TargetMode", "").lower() == "external" or ":" in target or target.startswith("//"):
                        continue  # Retained for strict safety checking before conversion.
                    linked = posixpath.normpath(target.lstrip("/") if target.startswith("/")
                                                else posixpath.join(directory, target))
                    if linked.startswith("../") or linked not in names:
                        return False
                    queue.append(linked)
            for node in list(content_types):
                if node.get("PartName") and node.get("PartName").lstrip("/") not in parts:
                    content_types.remove(node)
            root_rels = ET.Element(relationship_namespace + "Relationships")
            ET.SubElement(root_rels, relationship_namespace + "Relationship", {
                "Id": "rId1", "Target": "ppt/presentation.xml",
                "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
            })
            parts["_rels/.rels"] = _opc_xml(root_rels)
            parts["[Content_Types].xml"] = _opc_xml(content_types)
            with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as derived:
                for name, data in parts.items():
                    derived.writestr(name, data)
        return _pptx_render_safe(destination)
    except Exception:
        return False


def _opc_xml(root):
    # LibreOffice's OPC loader requires the conventional default namespaces for
    # package relationships and content types; ns0-prefixed roots fail to load.
    ET.register_namespace("", root.tag.split("}")[0][1:])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _pptx_thumbnail(path, output_dir, document_id):
    executable = shutil.which("libreoffice") or shutil.which("soffice")
    if executable is None:
        return None, "A real PPTX first-slide renderer is unavailable."
    whole_package_safe = _pptx_render_safe(path)
    # Conversion is derived, temporary and isolated from a user's office profile.
    # The Original is passed read-only; all outputs stay outside the repository.
    with tempfile.TemporaryDirectory(prefix="document-slide-") as temp:
        temporary = Path(temp)
        render_source = path
        if not whole_package_safe:
            render_source = temporary / "first-slide.pptx"
            if not _first_slide_package(path, render_source):
                return None, "PPTX rendering blocked: first-slide dependencies or global active content need a safe renderer."
        profile = temporary / "profile"
        profile.mkdir()
        (profile / "registrymodifications.xcu").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
            '<item oor:path="/org.openoffice.Office.Common/Security/Scripting">'
            '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop>'
            '</item></oor:items>', encoding="utf-8")
        _run([executable, f"-env:UserInstallation={profile.as_uri()}", "--headless", "--nologo",
              "--nodefault", "--nofirststartwizard", "--norestore", "--convert-to",
              'pdf:impress_pdf_Export:{"PageRange":{"type":"string","value":"1"}}',
              "--outdir", str(temporary), str(render_source)])
        converted = temporary / f"{render_source.stem}.pdf"
        if not converted.is_file():
            raise ValueError("Slide renderer produced no PDF")
        thumbnail = _pdf_thumbnail(converted, output_dir, document_id)
        if thumbnail is None:
            return None, "PPTX conversion succeeded but a real PDF page-1 renderer is unavailable."
        reason = None if whole_package_safe else "Rendered native Slide 1 from a temporary package containing only its local dependencies."
        return thumbnail, reason


def inspect_original(path, *, filename, document_id, output_dir, title_override=None):
    """Inspect only the supplied local Original and emit presentation metadata.

    ``output_dir`` is the caller's generated/documents directory. A successful
    result includes its repository-relative thumbnail path, never a temp path.
    PPTX native titles work without packages; optional LibreOffice/soffice renders
    Slide 1 (an embedded preview is never used as a slide thumbnail).
    All failures use fixed reasons rather than echoing arbitrary source bytes.
    """
    if not isinstance(document_id, str) or not _SAFE_DOCUMENT_ID.fullmatch(document_id):
        raise ValueError("document_id must be a safe stable identifier")
    source = Path(path).resolve()
    output = Path(output_dir)
    source_format = Path(str(filename)).suffix.upper().lstrip(".")
    result = resolve_title(filename, title_override=title_override)
    result.update({
        "sourceFormat": source_format,
        "sourceStatus": "BLOCKED_ORIGINAL_UNREADABLE",
        "sourceSha256": None,
        "firstUnit": 1,
        "titleStatus": "OVERRIDE" if result["titleOverride"] else "FILENAME_FALLBACK",
        "thumbnail": None,
        "thumbnailStatus": "BLOCKED_ORIGINAL_UNREADABLE",
        "reason": None,
    })
    try:
        digest = hashlib.sha256()
        with source.open("rb") as stream:
            signature = stream.read(8)
            digest.update(signature)
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        result["sourceSha256"] = digest.hexdigest()
    except (OSError, ValueError):
        result["reason"] = "Original cannot be read from the supplied local path."
        return result
    if source_format not in ("PDF", "PPTX"):
        result["reason"] = "Unsupported Original format; PDF or PPTX is required."
        return result
    try:
        if source_format == "PDF":
            if not signature.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF signature")
            extracted, verified = _pdf_title(source)
        else:
            extracted, verified = _pptx_title(source), True
    except Exception:
        result["reason"] = "Original is corrupt, encrypted, or its native first unit is unreadable."
        return result
    titles = resolve_title(filename, extracted, title_override)
    if titles["extractedTitle"] and not titles["titleOverride"]:
        titles["titleProvenance"] = ("first-page-native-heading" if source_format == "PDF"
                                     else "first-slide-native-heading")
    result.update(titles)
    result["titleStatus"] = ("OVERRIDE" if titles["titleOverride"] else
                             "EXTRACTED" if titles["extractedTitle"] else "FILENAME_FALLBACK")
    result["sourceStatus"] = "SOURCE_READABLE" if verified else "SOURCE_UNVERIFIED"
    result["thumbnailStatus"] = "PENDING_RENDERER"
    try:
        if source_format == "PPTX":
            result["thumbnail"], result["reason"] = _pptx_thumbnail(source, output, document_id)
        else:
            result["thumbnail"] = _pdf_thumbnail(source, output, document_id)
    except Exception:
        result["thumbnailStatus"] = "FAILED"
        result["reason"] = "Actual first-page/slide rendering failed; no thumbnail was published."
        return result
    if result["thumbnail"]:
        result["thumbnailStatus"] = "RENDERED"
        # A successful real renderer also verifies that the first page exists.
        result["sourceStatus"] = "SOURCE_READABLE"
        if not titles["extractedTitle"]:
            result["reason"] = "No native main heading found; using filename without OCR."
    else:
        result["reason"] = result["reason"] or "A real PDF page-1 renderer is unavailable."
    return result
