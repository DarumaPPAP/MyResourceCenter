import io
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import link_preview


def image_bytes(fmt="PNG", size=(1600, 900)):
    output = io.BytesIO()
    Image.new("RGB", size, "white").save(output, fmt)
    return output.getvalue()


class LinkPreviewTests(unittest.TestCase):
    def test_preview_path_is_resource_scoped_and_rejects_traversal(self):
        self.assertEqual(
            link_preview.link_preview_path("RES-20260730-001"),
            "assets/generated/link-previews/RES-20260730-001.webp",
        )
        for value in ("", "../RES-X", "RES-X/../../secret", "DOC-X", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                link_preview.link_preview_path(value)

    def test_og_image_priority_and_relative_resolution(self):
        html = """
        <meta name="twitter:image" content="/twitter.png">
        <meta property="og:image" content="/og.png">
        <meta property="og:image:secure_url" content="https://cdn.example.com/secure.png">
        """
        self.assertEqual(
            link_preview.preview_image_urls("https://example.com/articles/1", html),
            [
                "https://cdn.example.com/secure.png",
                "https://example.com/og.png",
                "https://example.com/twitter.png",
            ],
        )

    def test_raster_is_normalized_to_bounded_static_webp(self):
        normalized = link_preview.normalize_preview_bytes(image_bytes(size=(2400, 1200)), "image/png")
        self.assertLessEqual(len(normalized), link_preview.MAX_OUTPUT_BYTES)
        with Image.open(io.BytesIO(normalized)) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertLessEqual(image.width, 1200)
            self.assertLessEqual(image.height, 630)

    def test_active_content_and_oversized_dimensions_are_rejected(self):
        with self.assertRaises(ValueError):
            link_preview.normalize_preview_bytes(b"<svg></svg>", "image/svg+xml")
        with self.assertRaises(ValueError):
            link_preview.normalize_preview_bytes(image_bytes(size=(4097, 20)), "image/png")

    def test_private_destinations_are_rejected(self):
        with self.assertRaises(ValueError):
            link_preview._validate_public_url("http://127.0.0.1/private")
        with patch.object(link_preview.socket, "getaddrinfo", return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 443))
        ]):
            with self.assertRaises(ValueError):
                link_preview._validate_public_url("https://example.com/private")

    def test_acquisition_uses_cross_origin_og_image_and_caches_webp(self):
        html = '<meta property="og:image" content="https://cdn.example.net/card.png">'
        with tempfile.TemporaryDirectory() as temp,              patch.object(link_preview, "_public_dns", return_value=True),              patch.object(link_preview, "fetch_image_bytes", return_value=(image_bytes(), "image/png")) as fetch:
            root = Path(temp)
            status = link_preview.acquire_link_preview(
                root, "RES-TEST", "https://example.com/article", html=html
            )
            self.assertEqual(status, "READY")
            fetch.assert_called_once_with("https://cdn.example.net/card.png")
            target = root / link_preview.link_preview_path("RES-TEST")
            self.assertTrue(link_preview.validate_link_preview(target))
            fetch.reset_mock()
            self.assertEqual(
                link_preview.acquire_link_preview(
                    root, "RES-TEST", "https://example.com/article", html=html
                ),
                "READY",
            )
            fetch.assert_not_called()

    def test_missing_or_unsafe_preview_is_pending_without_intake_failure(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(link_preview, "_public_dns", return_value=True):
            self.assertEqual(
                link_preview.acquire_link_preview(
                    Path(temp), "RES-TEST", "https://example.com/article", html="<html></html>"
                ),
                "PENDING_LINK_PREVIEW",
            )
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(
                link_preview.acquire_link_preview(
                    Path(temp), "RES-TEST", "http://127.0.0.1/private", html="<html></html>"
                ),
                "PENDING_LINK_PREVIEW",
            )

    def test_symlink_cache_destination_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(link_preview, "_public_dns", return_value=True):
            root = Path(temp)
            target = root / link_preview.link_preview_path("RES-TEST")
            target.parent.mkdir(parents=True)
            secret = root / "secret.webp"
            secret.write_bytes(b"keep")
            target.symlink_to(secret)
            self.assertEqual(
                link_preview.acquire_link_preview(
                    root,
                    "RES-TEST",
                    "https://example.com/article",
                    html='<meta property="og:image" content="https://cdn.example.net/card.png">',
                ),
                "PENDING_LINK_PREVIEW",
            )
            self.assertTrue(target.is_symlink())
            self.assertEqual(secret.read_bytes(), b"keep")

    def test_targeted_backfill_only_fetches_selected_public_websites(self):
        public = {"id": "RES-PUBLIC", "url": "https://example.com/public"}
        other = {"id": "RES-OTHER", "url": "https://example.com/other"}
        private = {"id": "RES-PRIVATE", "url": "https://example.com/private", "visibility": "private"}
        with tempfile.TemporaryDirectory() as temp, patch.object(
            link_preview, "_load_manifest_rows", side_effect=lambda _root, name: [public, other, private]
        ), patch.object(link_preview, "acquire_link_preview", return_value="READY") as acquire:
            root = Path(temp)
            result = link_preview.backfill_link_previews(root, resource_ids=["RES-PUBLIC"])
            self.assertEqual(result, {"websites": 1, "ready": 1, "pending": 0, "pendingResourceIds": []})
            acquire.assert_called_once_with(root, "RES-PUBLIC", public["url"], refresh=False)
            for selection in (["RES-PRIVATE"], ["RES-UNKNOWN"], ["RES-PUBLIC", "RES-PUBLIC"], []):
                with self.subTest(selection=selection), self.assertRaises(ValueError):
                    link_preview.backfill_link_previews(root, resource_ids=selection)
            self.assertEqual(acquire.call_count, 1)


if __name__ == "__main__":
    unittest.main()
