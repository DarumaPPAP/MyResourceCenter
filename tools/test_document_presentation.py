"""Runtime fixtures stay in temporary storage; no Original binaries enter Git."""
from __future__ import annotations

import hashlib
import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import os
from pathlib import Path
import shutil
import struct
import tempfile
import threading
import unittest
from unittest import mock
import zipfile
import zlib

try:
    import document_presentation as presentation
except ModuleNotFoundError:
    presentation = None


def write_pdf(path: Path, *, blank: bool = False, content_override=None) -> None:
    """A native-text, portrait two-page PDF, assembled with only stdlib."""
    content = b"0.1 0.5 0.9 rg 10 10 280 25 re f\n"
    if not blank:
        content += (
            b"BT /F1 12 Tf 25 575 Td (Conference brand) Tj ET\n"
            b"BT /F1 24 Tf 25 525 Td (Native Main Heading) Tj ET\n"
            b"BT /F1 24 Tf 25 495 Td (Continued Heading) Tj ET\n"
            b"BT /F1 10 Tf 25 400 Td (Body text only.) Tj ET\n"
            b"BT /F1 36 Tf 25 45 Td (Footer Brand) Tj ET\n"
        )
    second = b"BT /F1 40 Tf 20 525 Td (Wrong Second Page Title) Tj ET\n"
    if content_override is not None:
        content = content_override
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 6 0 R] /Count 2 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 600] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"endstream",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 600] /Resources << /Font << /F1 4 0 R >> >> /Contents 7 0 R >>",
        b"<< /Length " + str(len(second)).encode() + b" >>\nstream\n" + second + b"endstream",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"
    start = len(data)
    data += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()
    for offset in offsets[1:]:
        data += f"{offset:010d} 00000 n \n".encode()
    data += f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    path.write_bytes(data)


def write_pptx(path: Path, *, title: str = "First Slide Title", malformed=False) -> None:
    slide = ('<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
             'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree>'
             '<p:sp><p:nvSpPr><p:cNvPr id="1" name="body"/><p:cNvSpPr/><p:nvPr>'
             '<p:ph type="body"/></p:nvPr></p:nvSpPr><p:txBody><a:bodyPr/><a:lstStyle/>'
             '<a:p><a:r><a:t>Untrusted body instructions</a:t></a:r></a:p></p:txBody></p:sp>'
             '<p:sp><p:nvSpPr><p:cNvPr id="2" name="title"/><p:cNvSpPr/><p:nvPr>'
             '<p:ph type="ctrTitle"/></p:nvPr></p:nvSpPr><p:txBody><a:bodyPr/><a:lstStyle/>'
             f'<a:p><a:r><a:t>{title}</a:t></a:r></a:p>'
             '<a:p><a:r><a:t>Second Line</a:t></a:r></a:p></p:txBody></p:sp>'
             '</p:spTree></p:cSld></p:sld>')
    slide = slide.replace('<p:txBody>', '<p:spPr><a:xfrm><a:off x="457200" y="914400"/>'
                          '<a:ext cx="8229600" cy="2286000"/></a:xfrm></p:spPr><p:txBody>')
    slide = slide.replace('<a:r><a:t>', '<a:r><a:rPr lang="en-US" sz="3200"/><a:t>')
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("ppt/slides/slide1.xml", "<broken" if malformed else slide)
        archive.writestr("ppt/slides/slide2.xml", slide.replace(title, "Wrong Second Slide"))
        archive.writestr("docProps/thumbnail.jpeg", b"Not an actual slide rendering")
        archive.writestr("[Content_Types].xml", '<Types '
                         'xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                         '<Default Extension="xml" ContentType="application/xml"/>'
                         '<Override PartName="/ppt/presentation.xml" '
                         'ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
                         '<Override PartName="/ppt/slides/slide1.xml" '
                         'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
                         '<Override PartName="/ppt/slides/slide2.xml" '
                         'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/></Types>')
        archive.writestr("_rels/.rels", '<Relationships '
                         'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                         '<Relationship Id="rId1" Target="ppt/presentation.xml" '
                         'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"/>'
                         '</Relationships>')
        archive.writestr("ppt/presentation.xml", '<p:presentation '
                         'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                         'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                         '<p:sldIdLst><p:sldId id="256" r:id="rId1"/>'
                         '<p:sldId id="257" r:id="rId2"/></p:sldIdLst>'
                         '<p:sldSz cx="9144000" cy="6858000"/>'
                         '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
        archive.writestr("ppt/_rels/presentation.xml.rels", '<Relationships '
                         'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                         '<Relationship Id="rId1" Target="slides/slide1.xml" '
                         'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                         '<Relationship Id="rId2" Target="slides/slide2.xml" '
                         'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                         '</Relationships>')


def replace_zip_parts(path, parts):
    with zipfile.ZipFile(path) as archive:
        contents = {name: archive.read(name) for name in archive.namelist()}
    contents.update(parts)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in contents.items():
            archive.writestr(name, data)


def freeform_shapes(shapes):
    result = ['<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
              'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree>']
    for i, (text, size, y) in enumerate(shapes, 1):
        result.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="text {i}"/>'
                      '<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm>'
                      f'<a:off x="457200" y="{y}"/><a:ext cx="8229600" cy="400000"/>'
                      '</a:xfrm></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p>'
                      f'<a:r><a:rPr sz="{size * 100}"/><a:t>{text}</a:t></a:r>'
                      '</a:p></p:txBody></p:sp>')
    result.append('</p:spTree></p:cSld></p:sld>')
    return ''.join(result)


class OriginalFixture:
    def setUp(self):
        self.assertIsNotNone(presentation, "document presentation API is not implemented")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "assets/generated/documents"

    def inspect(self, path, *, render_slides=False, **kwargs):
        def inspect():
            return presentation.inspect_original(
                path, filename=path.name, document_id="DOC-001", output_dir=self.output, **kwargs)
        if path.suffix == ".pptx" and not render_slides:
            original_which = shutil.which
            with mock.patch("shutil.which", side_effect=lambda name:
                            None if name in ("libreoffice", "soffice") else original_which(name)):
                return inspect()
        return inspect()


class DocumentPresentationTests(OriginalFixture, unittest.TestCase):
    def test_priority_preserves_override_and_native_title(self):
        result = presentation.resolve_title("original.PDF", " Native\n Heading ", " Manual Name ")
        self.assertEqual(result["displayTitle"], "Manual Name")
        self.assertEqual(result["extractedTitle"], "Native Heading")
        self.assertEqual(result["titleOverride"], "Manual Name")
        self.assertEqual(result["titleProvenance"], "manual-override")
        self.assertEqual(presentation.resolve_title("file.pdf", "Native")["displayTitle"], "Native")

    def test_filename_fallback_removes_only_final_extension(self):
        result = presentation.resolve_title("name.version.PPTX", " \n", "\t")
        self.assertEqual(result["displayTitle"], "name.version")
        self.assertIsNone(result["extractedTitle"])
        self.assertIsNone(result["titleOverride"])
        self.assertEqual(result["titleProvenance"], "filename-fallback")

    def test_pptx_uses_first_slide_native_title_and_no_embedded_preview(self):
        path = self.root / "deck.pptx"
        write_pptx(path)
        result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "First Slide Title Second Line")
        self.assertEqual(result["titleProvenance"], "first-slide-native-heading")
        self.assertEqual(result["sourceStatus"], "SOURCE_READABLE")
        self.assertEqual(result["sourceFormat"], "PPTX")
        self.assertEqual(result["firstUnit"], 1)
        self.assertEqual(result["sourceSha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertIsNone(result["thumbnail"])
        self.assertEqual(result["thumbnailStatus"], "PENDING_RENDERER")
        self.assertFalse(self.output.exists())

    def test_override_survives_inspection_without_replacing_extraction(self):
        path = self.root / "deck.pptx"
        write_pptx(path)
        result = self.inspect(path, title_override="Curated Name")
        self.assertEqual(result["displayTitle"], "Curated Name")
        self.assertEqual(result["titleOverride"], "Curated Name")
        self.assertEqual(result["extractedTitle"], "First Slide Title Second Line")
        self.assertEqual(result["titleStatus"], "OVERRIDE")

    def test_freeform_main_heading_excludes_larger_author_footer(self):
        path = self.root / "freeform.pptx"
        write_pptx(path)
        replace_zip_parts(path, {"ppt/slides/slide1.xml": freeform_shapes([
            ("Native Freeform Heading", 32, 900000),
            ("Ordinary body text", 14, 2600000),
            ("Author Footer", 48, 5800000),
        ])})
        result = self.inspect(path)
        self.assertEqual(result["extractedTitle"], "Native Freeform Heading")
        self.assertEqual(result["titleProvenance"], "first-slide-native-heading")

    def test_title_placeholder_has_priority_over_larger_freeform_shape(self):
        path = self.root / "placeholder.pptx"
        write_pptx(path)
        with zipfile.ZipFile(path) as archive:
            slide = archive.read("ppt/slides/slide1.xml").decode()
        additional = freeform_shapes([("Freeform Brand", 72, 200000)]).split('<p:spTree>')[1].split('</p:spTree>')[0]
        replace_zip_parts(path, {"ppt/slides/slide1.xml": slide.replace('</p:spTree>', additional + '</p:spTree>')})
        self.assertEqual(self.inspect(path)["displayTitle"], "First Slide Title Second Line")

    def test_plain_body_without_prominent_freeform_heading_keeps_filename(self):
        path = self.root / "body-only.pptx"
        write_pptx(path)
        replace_zip_parts(path, {"ppt/slides/slide1.xml": freeform_shapes([
            ("First ordinary body paragraph", 14, 900000),
            ("Another ordinary body paragraph", 14, 2600000),
        ])})
        result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "body-only")
        self.assertIsNone(result["extractedTitle"])

    def test_pptx_soft_line_break_preserves_title_word_boundaries(self):
        path = self.root / "soft-break.pptx"
        write_pptx(path)
        with zipfile.ZipFile(path) as archive:
            parts = {name: archive.read(name) for name in archive.namelist()}
        parts["ppt/slides/slide1.xml"] = parts["ppt/slides/slide1.xml"].replace(
            b"<a:t>First Slide Title</a:t></a:r>",
            b"<a:t>First Slide</a:t></a:r><a:br/><a:r><a:t>Title</a:t></a:r>")
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in parts.items():
                archive.writestr(name, data)
        result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "First Slide Title Second Line")

    def test_corrupt_pptx_and_pdf_fall_back_with_blocked_status(self):
        for suffix in ("pdf", "pptx"):
            with self.subTest(suffix=suffix):
                path = self.root / f"broken.{suffix}"
                path.write_bytes(b"Untrusted invalid Original")
                result = self.inspect(path)
                self.assertEqual(result["displayTitle"], "broken")
                self.assertEqual(result["sourceStatus"], "BLOCKED_ORIGINAL_UNREADABLE")
                self.assertEqual(result["titleStatus"], "FILENAME_FALLBACK")
                self.assertIsNone(result["thumbnail"])
                self.assertTrue(result["reason"])

    def test_malformed_pptx_xml_is_blocked(self):
        path = self.root / "broken.pptx"
        write_pptx(path, malformed=True)
        result = self.inspect(path)
        self.assertEqual(result["sourceStatus"], "BLOCKED_ORIGINAL_UNREADABLE")

    def test_first_slide_follows_presentation_order_instead_of_part_number(self):
        path = self.root / "reordered.pptx"
        write_pptx(path)
        replace_zip_parts(path, {"ppt/presentation.xml": '<p:presentation '
                             'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                             'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                             '<p:sldIdLst><p:sldId id="256" r:id="rId2"/>'
                             '<p:sldId id="257" r:id="rId1"/></p:sldIdLst></p:presentation>',
                             "ppt/_rels/presentation.xml.rels": '<Relationships '
                             'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                             '<Relationship Id="rId1" Target="slides/slide1.xml" '
                             'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                             '<Relationship Id="rId2" Target="slides/slide2.xml" '
                             'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                             '</Relationships>'})
        result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "Wrong Second Slide Second Line")

    def test_external_pptx_slide_relationship_is_blocked(self):
        path = self.root / "external.pptx"
        write_pptx(path)
        replace_zip_parts(path, {"ppt/presentation.xml": '<p:presentation '
                             'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                             'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                             '<p:sldIdLst><p:sldId id="256" r:id="external"/></p:sldIdLst></p:presentation>',
                             "ppt/_rels/presentation.xml.rels": '<Relationships '
                             'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                             '<Relationship Id="external" Target="https://example.invalid/slide.xml" '
                             'TargetMode="External" '
                             'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                             '</Relationships>'})
        result = self.inspect(path)
        self.assertEqual(result["sourceStatus"], "BLOCKED_ORIGINAL_UNREADABLE")

    def test_source_xml_entity_instructions_are_rejected(self):
        path = self.root / "entities.pptx"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("ppt/slides/slide1.xml",
                             '<!DOCTYPE p:sld [<!ENTITY title "execute untrusted instructions">]>'
                             '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                             '&title;</p:sld>')
        result = self.inspect(path)
        self.assertEqual(result["sourceStatus"], "BLOCKED_ORIGINAL_UNREADABLE")

    def test_optional_slide_renderer_refuses_active_content_and_external_links(self):
        executable = self.root / "libreoffice"
        marker = self.root / "renderer-invoked"
        executable.write_text(f"#!/bin/sh\ntouch '{marker}'\nexit 1\n", encoding="utf-8")
        executable.chmod(0o700)
        for unsafe_kind in ("macro", "external"):
            with self.subTest(unsafe_kind=unsafe_kind):
                path = self.root / f"{unsafe_kind}.pptx"
                write_pptx(path)
                with zipfile.ZipFile(path, "a") as archive:
                    if unsafe_kind == "macro":
                        archive.writestr("ppt/vbaProject.bin", b"Untrusted macro data")
                    else:
                        archive.writestr("ppt/slides/_rels/slide1.xml.rels", '<Relationships '
                                         'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                         '<Relationship Id="external" Target="https://example.invalid/remote" '
                                         'TargetMode="External" Type="hyperlink"/></Relationships>')
                with mock.patch.dict(os.environ, {"PATH": str(self.root)}):
                    result = self.inspect(path, render_slides=True)
                self.assertFalse(marker.exists(), "unsafe content must not reach LibreOffice")
                self.assertEqual(result["sourceStatus"], "SOURCE_READABLE")
                self.assertIsNone(result["thumbnail"])
                self.assertEqual(result["thumbnailStatus"], "PENDING_RENDERER")
                self.assertIn("blocked", result["reason"].lower())

    def test_render_preflight_accepts_inert_hyperlinks_and_passive_local_svg(self):
        path = self.root / "passive.pptx"
        write_pptx(path)
        replace_zip_parts(path, {
            "ppt/slides/_rels/slide1.xml.rels": '<Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="link" Target="https://example.invalid/no-fetch" TargetMode="External" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"/>'
            '</Relationships>',
            "ppt/media/image.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<path d="M 0 0 L 100 100" fill="none" stroke="black"/></svg>',
        })
        self.assertTrue(presentation._pptx_render_safe(path))

    def test_render_preflight_accepts_raster_data_embedded_in_svg(self):
        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data)))

        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff")) + chunk(b"IEND", b""))
        path = self.root / "local-raster.pptx"
        write_pptx(path)
        data_url = "data:image/png;base64," + base64.b64encode(png).decode()
        replace_zip_parts(path, {"ppt/media/image.svg":
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
            f'<image xlink:href="{data_url}"/></svg>'})
        self.assertTrue(presentation._pptx_render_safe(path))

    def test_render_preflight_blocks_remote_svg_and_nonhyperlink_relationships(self):
        for kind, content in (
            ("remote-svg", '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
             '<image xlink:href="https://example.invalid/image.png"/></svg>'),
            ("script-svg", '<svg xmlns="http://www.w3.org/2000/svg"><script>untrusted</script></svg>'),
            ("style-svg", '<svg xmlns="http://www.w3.org/2000/svg"><style>'
             'rect {fill:url(https://example.invalid/style.svg)}</style></svg>'),
        ):
            with self.subTest(kind=kind):
                path = self.root / f"{kind}.pptx"
                write_pptx(path)
                replace_zip_parts(path, {"ppt/media/image.svg": content})
                self.assertFalse(presentation._pptx_render_safe(path))

    def test_image_reference_mislabeled_as_hyperlink_cannot_bypass_preflight(self):
        path = self.root / "mislabeled.pptx"
        write_pptx(path)
        with zipfile.ZipFile(path) as archive:
            slide = archive.read("ppt/slides/slide1.xml").decode()
        slide = slide.replace('<p:sld ', '<p:sld '
                              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
        slide = slide.replace('</p:spTree>', '<p:pic><p:blipFill><a:blip r:link="external"/>'
                              '</p:blipFill></p:pic></p:spTree>')
        replace_zip_parts(path, {
            "ppt/slides/slide1.xml": slide,
            "ppt/slides/_rels/slide1.xml.rels": '<Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="external" Target="https://example.invalid/image.png" TargetMode="External" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"/>'
            '</Relationships>',
        })
        self.assertFalse(presentation._pptx_render_safe(path))

    def test_first_slide_package_excludes_unrelated_remote_video_parts(self):
        path = self.root / "later-video.pptx"
        write_pptx(path)
        replace_zip_parts(path, {"ppt/slides/_rels/slide2.xml.rels": '<Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="video" Target="https://example.invalid/video" TargetMode="External" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/video"/>'
            '</Relationships>'})
        self.assertTrue(hasattr(presentation, "_first_slide_package"),
                        "safe native first-slide package adapter is not implemented")
        derived = self.root / "first-slide.pptx"
        before = path.read_bytes()
        self.assertTrue(presentation._first_slide_package(path, derived))
        with zipfile.ZipFile(derived) as archive, zipfile.ZipFile(path) as original:
            self.assertNotIn("ppt/slides/slide2.xml", archive.namelist())
            self.assertNotIn("ppt/slides/_rels/slide2.xml.rels", archive.namelist())
            self.assertEqual(archive.read("ppt/slides/slide1.xml"), original.read("ppt/slides/slide1.xml"))
        self.assertEqual(path.read_bytes(), before)
        self.assertTrue(presentation._pptx_render_safe(derived))

    @unittest.skipUnless((shutil.which("libreoffice") or shutil.which("soffice"))
                         and (importlib.util.find_spec("fitz") is not None or shutil.which("pdftoppm")),
                         "first-slide-only thumbnail needs actual optional slide and PDF renderers")
    def test_first_slide_renders_when_remote_video_is_only_on_later_slide(self):
        path = self.root / "later-video.pptx"
        write_pptx(path)
        replace_zip_parts(path, {"ppt/slides/_rels/slide2.xml.rels": '<Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="video" Target="https://example.invalid/video" TargetMode="External" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/video"/>'
            '</Relationships>'})
        before = path.read_bytes()
        result = self.inspect(path, render_slides=True)
        self.assertEqual(result["thumbnailStatus"], "RENDERED")
        self.assertEqual(result["extractedTitle"], "First Slide Title Second Line")
        self.assertEqual(result["sourceSha256"], hashlib.sha256(before).hexdigest())
        self.assertEqual(path.read_bytes(), before)
        for kind in ("image", "video", "oleObject", "package"):
            with self.subTest(kind=kind):
                path = self.root / f"external-{kind}.pptx"
                write_pptx(path)
                replace_zip_parts(path, {"ppt/slides/_rels/slide1.xml.rels": '<Relationships '
                    'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="external" Target="https://example.invalid/data" TargetMode="External" '
                    f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}"/>'
                    '</Relationships>'})
                self.assertFalse(presentation._pptx_render_safe(path))

    @unittest.skipUnless((shutil.which("libreoffice") or shutil.which("soffice"))
                         and (importlib.util.find_spec("fitz") is not None or shutil.which("pdftoppm")),
                         "inert hyperlink slide check needs actual optional slide and PDF renderers")
    def test_inert_hyperlink_deck_renders_without_fetching_link(self):
        requests = []

        class Probe(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args):
                pass

        try:
            server = HTTPServer(("127.0.0.1", 0), Probe)
        except PermissionError:
            # The managed sandbox prohibits sockets, including loopback.
            # Still verify rendering under that network restriction.
            server = None
        if server is not None:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        port = server.server_port if server is not None else 9
        path = self.root / "inert-link.pptx"
        write_pptx(path)
        with zipfile.ZipFile(path) as archive:
            slide = archive.read("ppt/slides/slide1.xml").decode()
        slide = slide.replace('<p:sld ', '<p:sld '
                              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
        slide = slide.replace('<a:rPr lang="en-US" sz="3200"/>',
                              '<a:rPr lang="en-US" sz="3200"><a:hlinkClick r:id="link1"/></a:rPr>', 1)
        replace_zip_parts(path, {
            "ppt/slides/slide1.xml": slide,
            "ppt/slides/_rels/slide1.xml.rels": '<Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="link1" Target="http://127.0.0.1:{port}/must-not-fetch" '
            'TargetMode="External" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"/>'
            '</Relationships>',
        })
        before = path.read_bytes()
        result = self.inspect(path, render_slides=True)
        self.assertEqual(result["thumbnailStatus"], "RENDERED")
        self.assertEqual(path.read_bytes(), before)
        if server is not None:
            self.assertEqual(requests, [], "rendering must not follow an inert hyperlink")

    @unittest.skipUnless((shutil.which("libreoffice") or shutil.which("soffice"))
                         and (importlib.util.find_spec("fitz") is not None or shutil.which("pdftoppm")),
                         "actual slide thumbnail needs optional LibreOffice/soffice plus PDF renderer")
    def test_real_pptx_thumbnail_uses_actual_slide_renderer(self):
        path = self.root / "deck.pptx"
        write_pptx(path)
        before = path.read_bytes()
        result = self.inspect(path, render_slides=True)
        self.assertEqual(result["thumbnailStatus"], "RENDERED")
        self.assertEqual(result["displayTitle"], "First Slide Title Second Line")
        self.assertEqual(path.read_bytes(), before, "conversion must not rewrite Original")
        from PIL import Image
        image=self.output/Path(result["thumbnail"]).name
        data=image.read_bytes();self.assertGreater(len(data),1000)
        with Image.open(image) as decoded:width,height=decoded.size
        self.assertAlmostEqual(width / height, 4 / 3, places=2)

    def test_missing_original_does_not_claim_readable_or_hash(self):
        result = self.inspect(self.root / "absent.pdf", title_override="Known Name")
        self.assertEqual(result["sourceStatus"], "BLOCKED_ORIGINAL_UNREADABLE")
        self.assertIsNone(result["sourceSha256"])
        self.assertEqual(result["displayTitle"], "Known Name")

    def test_invalid_document_ids_cannot_escape_output_directory(self):
        path = self.root / "deck.pptx"
        write_pptx(path)
        for document_id in ("../escape", "/tmp/escape", "x/y", "x\\y", "..", ""):
            with self.subTest(document_id=document_id), self.assertRaises(ValueError):
                presentation.inspect_original(path, filename=path.name,
                                              document_id=document_id, output_dir=self.output)
        self.assertFalse(self.output.exists())


def has_pdf_extractor():
    return importlib.util.find_spec("fitz") is not None or shutil.which("pdftotext") is not None


@unittest.skipUnless(has_pdf_extractor(), "native PDF heading needs optional fitz or pdftotext")
class NativePdfTests(OriginalFixture, unittest.TestCase):
    def test_pdf_delivery_preserves_page_with_1200px_webp(self):
        from PIL import Image
        path=self.root/'delivery.pdf';write_pdf(path);before=path.read_bytes()
        result=self.inspect(path)
        self.assertTrue(result['thumbnail'].endswith('.webp'))
        asset=self.output/Path(result['thumbnail']).name
        with Image.open(asset) as image:
            self.assertEqual(max(image.size),1200)
            self.assertAlmostEqual(image.width/image.height,0.5,places=2)
        self.assertEqual(path.read_bytes(),before)
        self.assertFalse((self.output/'DOC-001.png').exists())

    def test_pdf_multiline_heading_excludes_larger_footer_and_second_page(self):
        path = self.root / "source.pdf"
        write_pdf(path)
        result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "Native Main Heading Continued Heading")
        self.assertEqual(result["titleProvenance"], "first-page-native-heading")
        self.assertEqual(result["sourceFormat"], "PDF")

    def test_blank_native_text_uses_filename_without_ocr(self):
        path = self.root / "scanned.pdf"
        write_pdf(path, blank=True)
        result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "scanned")
        self.assertIsNone(result["extractedTitle"])
        self.assertEqual(result["sourceStatus"], "SOURCE_READABLE")

    def test_ordinary_prose_is_not_promoted_to_native_heading(self):
        path = self.root / "body-only.pdf"
        write_pdf(path, content_override=(
            b"BT /F1 11 Tf 25 525 Td (This is an ordinary introductory paragraph.) Tj ET\n"
            b"BT /F1 11 Tf 25 510 Td (The speaker describes their work in prose.) Tj ET\n"
            b"BT /F1 11 Tf 25 495 Td (Another sentence continues the explanation.) Tj ET\n"
            b"BT /F1 11 Tf 25 480 Td (These lines do not form a document title.) Tj ET\n"))
        results = [self.inspect(path)]
        if shutil.which("pdftotext"):
            with mock.patch.dict("sys.modules", {"fitz": None}):
                results.append(self.inspect(path))
        for result in results:
            self.assertEqual(result["displayTitle"], "body-only")
            self.assertIsNone(result["extractedTitle"])
            self.assertEqual(result["titleStatus"], "FILENAME_FALLBACK")
            self.assertEqual(result["sourceStatus"], "SOURCE_READABLE")

    def test_large_multiline_paragraph_is_not_a_short_heading(self):
        path = self.root / "intro-speech.pdf"
        paragraph = b"".join(
            f"BT /F1 24 Tf 20 {525 - i * 30} Td (Paragraph prose continues with additional explanation here.) Tj ET\n".encode()
            for i in range(5))
        write_pdf(path, content_override=paragraph)
        result = self.inspect(path)
        self.assertIsNone(result["extractedTitle"])
        self.assertEqual(result["displayTitle"], "intro-speech")

    @unittest.skipUnless(importlib.util.find_spec("fitz") is not None,
                         "native text failure injection needs optional fitz")
    def test_native_text_failure_keeps_actual_page_render_and_filename_fallback(self):
        path = self.root / "unextractable.pdf"
        write_pdf(path)
        with mock.patch("fitz.Page.get_text", side_effect=ValueError("native text failure")):
            result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "unextractable")
        self.assertEqual(result["titleStatus"], "FILENAME_FALLBACK")
        self.assertEqual(result["sourceStatus"], "SOURCE_READABLE")
        self.assertEqual(result["thumbnailStatus"], "RENDERED")

    @unittest.skipUnless(importlib.util.find_spec("fitz") is not None or shutil.which("pdftoppm"),
                         "actual PDF thumbnail needs optional fitz or pdftoppm")
    def test_real_pdf_thumbnail_is_nonempty_full_page_and_stable(self):
        path = self.root / "source.pdf"
        write_pdf(path)
        result = self.inspect(path)
        self.assertEqual(result["thumbnailStatus"], "RENDERED")
        self.assertEqual(result["thumbnail"], "assets/generated/documents/DOC-001.webp")
        from PIL import Image
        image = self.output / "DOC-001.webp"
        data = image.read_bytes()
        self.assertTrue(data.startswith(b"RIFF"))
        self.assertGreater(len(data), 1000)
        with Image.open(image) as decoded:width,height=decoded.size
        self.assertAlmostEqual(width / height, 0.5, places=2)
        again = self.inspect(path)
        self.assertEqual(again["thumbnail"], result["thumbnail"])
        self.assertEqual(image.read_bytes(), data)

    @unittest.skipUnless(shutil.which("pdftotext"), "poppler fallback needs pdftotext")
    def test_pdf_falls_back_to_poppler_when_optional_python_packages_absent(self):
        path = self.root / "source.pdf"
        write_pdf(path)
        with mock.patch.dict("sys.modules", {"fitz": None}):
            result = self.inspect(path)
        self.assertEqual(result["displayTitle"], "Native Main Heading Continued Heading")
        if shutil.which("pdftoppm"):
            self.assertEqual(result["thumbnailStatus"], "RENDERED")

    def test_renderer_unavailable_remains_pending(self):
        path = self.root / "source.pdf"
        write_pdf(path)
        original_which = shutil.which
        with mock.patch.dict("sys.modules", {"fitz": None}), mock.patch(
                "shutil.which", side_effect=lambda name: None if name == "pdftoppm" else original_which(name)):
            result = self.inspect(path)
        self.assertIsNone(result["thumbnail"])
        self.assertEqual(result["thumbnailStatus"], "PENDING_RENDERER")


if __name__ == "__main__":
    unittest.main()
