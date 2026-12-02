"""Safe per-resource OGP preview image cache for public Website presentation."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import io
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import tempfile
from urllib.error import URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, getproxies

from PIL import Image, UnidentifiedImageError

from catalog_loader import ROOT
from website_facets import _load_manifest_rows

MAX_PAGE_BYTES = 1024 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_OUTPUT_BYTES = 1024 * 1024
MAX_SOURCE_DIMENSION = 4096
MAX_SOURCE_PIXELS = 20_000_000
OUTPUT_SIZE = (1200, 630)
REQUEST_TIMEOUT = 8
ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "GIF", "WEBP"}
BLOCKED_MEDIA_TYPES = {"image/svg+xml", "text/html", "application/xhtml+xml"}


def link_preview_path(resource_id: str) -> str:
    """Return the deterministic public presentation path for one Website resource."""
    if not isinstance(resource_id, str) or not re.fullmatch(r"RES-[A-Za-z0-9][A-Za-z0-9_-]{0,127}", resource_id):
        raise ValueError("Link Preview resource ID must be a stable RES-* identifier")
    return f"assets/generated/link-previews/{resource_id}.webp"


def _safe_cache_location(root: Path, relative_path: str) -> Path | None:
    root = Path(root).resolve()
    target = root / relative_path
    current = root
    for part in Path(relative_path).parts:
        current = current / part
        if current.is_symlink():
            return None
        try:
            current.resolve().relative_to(root)
        except ValueError:
            return None
    return target


def _public_dns(host: str, port: int) -> bool:
    try:
        address = ipaddress.ip_address(host)
        return address.is_global
    except ValueError:
        try:
            results = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError:
            if not any(getproxies().values()):
                return False
            normalized = host.rstrip(".").lower()
            labels = normalized.split(".")
            reserved_suffixes = (".localhost", ".local", ".internal", ".test", ".invalid", ".example", ".onion", ".arpa")
            if (
                "." not in normalized
                or normalized.endswith(reserved_suffixes)
                or not re.fullmatch(r"[a-z0-9-]+", labels[-1])
                or len(labels[-1]) < 2
                or labels[-1].isdigit()
            ):
                return False
            return True
        addresses = {result[4][0] for result in results}
        return bool(addresses) and all(ipaddress.ip_address(value).is_global for value in addresses)


def _validate_public_url(value: str) -> str:
    if not isinstance(value, str) or not value or re.search(r"[\x00-\x20\x7f\\]", value):
        raise ValueError("Malformed Link Preview URL")
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Link Preview URL must be credential-free HTTP(S)")
        port = parsed.port if parsed.port is not None else (443 if parsed.scheme.lower() == "https" else 80)
    except ValueError as exc:
        raise ValueError("Malformed Link Preview URL") from exc
    host = parsed.hostname.rstrip(".").lower()
    if "%" in host or host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Unsafe Link Preview destination")
    try:
        host = ipaddress.ip_address(host).compressed
    except ValueError:
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise ValueError("Malformed Link Preview hostname") from exc
    if not _public_dns(host, port):
        raise ValueError("Link Preview destination is not public")
    return value


class _PublicRedirectHandler(HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        _validate_public_url(new_url)
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


class _PreviewMetaParser(HTMLParser):
    PRIORITY = {
        "og:image:secure_url": 0,
        "og:image:url": 1,
        "og:image": 2,
        "twitter:image": 3,
        "twitter:image:src": 4,
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images: list[tuple[int, int, str]] = []
        self._index = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        values = {str(key).lower(): value for key, value in attrs if key and value is not None}
        name = (values.get("property") or values.get("name") or "").strip().lower()
        content = (values.get("content") or "").strip()
        if name in self.PRIORITY and content:
            self.images.append((self.PRIORITY[name], self._index, content))
            self._index += 1


def preview_image_urls(page_url: str, html: str | None) -> list[str]:
    if not isinstance(html, str) or not html:
        return []
    parser = _PreviewMetaParser()
    parser.feed(html)
    parser.close()
    urls: list[str] = []
    for _, _, raw in sorted(parser.images):
        candidate = urljoin(page_url, raw)
        if candidate not in urls:
            urls.append(candidate)
    return urls


def fetch_page_html(url: str) -> tuple[str, str]:
    """Fetch one bounded public HTML page and return (HTML, final URL)."""
    try:
        _validate_public_url(url)
        opener = build_opener(_PublicRedirectHandler())
        request = Request(url, headers={
            "User-Agent": "MyResourceCenter-LinkPreview/1.0",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Encoding": "identity",
        })
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            final_url = response.geturl()
            _validate_public_url(final_url)
            media_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if media_type not in {"text/html", "application/xhtml+xml"}:
                raise ValueError("Link Preview source is not HTML")
            data = response.read(MAX_PAGE_BYTES + 1)
            if len(data) > MAX_PAGE_BYTES:
                raise ValueError("Link Preview HTML exceeds 1 MiB")
            charset = response.headers.get_content_charset() or "utf-8"
        return data.decode(charset, errors="replace"), final_url
    except (URLError, TimeoutError, OSError, LookupError) as exc:
        raise ValueError("Link Preview page could not be acquired safely") from exc


def fetch_image_bytes(url: str) -> tuple[bytes, str]:
    """Download one bounded public raster image; redirects are revalidated."""
    try:
        _validate_public_url(url)
        opener = build_opener(_PublicRedirectHandler())
        request = Request(url, headers={
            "User-Agent": "MyResourceCenter-LinkPreview/1.0",
            "Accept": "image/webp,image/png,image/jpeg,image/gif;q=0.8,*/*;q=0.1",
            "Accept-Encoding": "identity",
        })
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            _validate_public_url(response.geturl())
            if response.getcode() != 200:
                raise ValueError("Link Preview image request did not return HTTP 200")
            content_type = response.headers.get("Content-Type", "")
            data = response.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError("Link Preview image exceeds 5 MiB")
        return data, content_type
    except (URLError, TimeoutError, OSError) as exc:
        raise ValueError("Link Preview image could not be acquired safely") from exc


def normalize_preview_bytes(data: bytes, content_type: str | None = None) -> bytes:
    """Decode untrusted raster bytes and normalize one static frame to bounded WebP."""
    if not isinstance(data, (bytes, bytearray)) or not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Link Preview must be a non-empty raster image under 5 MiB")
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type in BLOCKED_MEDIA_TYPES:
        raise ValueError("active content is not accepted as a Link Preview")
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("unsupported Link Preview image format")
            if (
                image.width < 1 or image.height < 1
                or image.width > MAX_SOURCE_DIMENSION or image.height > MAX_SOURCE_DIMENSION
                or image.width * image.height > MAX_SOURCE_PIXELS
            ):
                raise ValueError("Link Preview source dimensions are outside the safe bound")
            image.seek(0)
            image.load()
            normalized = image.convert("RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB")
            normalized.thumbnail(OUTPUT_SIZE, Image.Resampling.LANCZOS)
            result = b""
            for quality in (82, 72, 62, 52):
                output = io.BytesIO()
                normalized.save(output, format="WEBP", quality=quality, method=6)
                result = output.getvalue()
                if len(result) <= MAX_OUTPUT_BYTES:
                    break
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Link Preview is not a valid bounded raster image") from exc
    if not result or len(result) > MAX_OUTPUT_BYTES:
        raise ValueError("normalized Link Preview exceeds 1 MiB")
    return result


def validate_link_preview(path: Path) -> bool:
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.suffix.lower() != ".webp" or path.stat().st_size > MAX_OUTPUT_BYTES:
        return False
    try:
        with Image.open(path) as image:
            if image.format != "WEBP" or image.width < 1 or image.height < 1:
                return False
            if image.width > OUTPUT_SIZE[0] or image.height > OUTPUT_SIZE[1]:
                return False
            image.load()
            return True
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
        return False


def _write_preview(root: Path, relative_path: str, data: bytes) -> bool:
    target = _safe_cache_location(root, relative_path)
    if target is None:
        return False
    temporary: Path | None = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if _safe_cache_location(root, relative_path) is None:
            return False
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            handle.write(data)
            temporary = Path(handle.name)
        os.replace(temporary, target)
        temporary = None
    except OSError:
        return False
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return validate_link_preview(target)


def acquire_link_preview(
    root: Path,
    resource_id: str,
    canonical_url: str,
    *,
    html: str | None = None,
    refresh: bool = False,
) -> str:
    """Cache an OGP/Twitter preview image or return an explicit pending state."""
    try:
        relative_path = link_preview_path(resource_id)
        _validate_public_url(canonical_url)
    except ValueError:
        return "PENDING_LINK_PREVIEW"
    target = _safe_cache_location(Path(root), relative_path)
    if target is None:
        return "PENDING_LINK_PREVIEW"
    old_valid = target.exists() and validate_link_preview(target)
    if old_valid and not refresh:
        return "READY"
    base_url = canonical_url
    page_html = html
    if page_html is None:
        try:
            page_html, base_url = fetch_page_html(canonical_url)
        except ValueError:
            return "READY" if old_valid else "PENDING_LINK_PREVIEW"
    for image_url in preview_image_urls(base_url, page_html):
        try:
            data, content_type = fetch_image_bytes(image_url)
            normalized = normalize_preview_bytes(data, content_type)
        except (ValueError, OSError):
            continue
        if _write_preview(Path(root), relative_path, normalized):
            return "READY"
    return "READY" if old_valid else "PENDING_LINK_PREVIEW"


def backfill_link_previews(root: Path, *, refresh: bool = False, resource_ids: list[str] | None = None) -> dict:
    selected = None if resource_ids is None else set(resource_ids)
    if selected is not None:
        if not selected or len(selected) != len(resource_ids):
            raise ValueError("Resource selection must be nonempty and unique")
        for resource_id in selected:
            link_preview_path(resource_id)
    root = Path(root)
    catalog = root / "catalog"
    websites = _load_manifest_rows(catalog, "websites.json")
    resources = {row.get("id"): row for row in _load_manifest_rows(catalog, "resources.json")}
    work: list[tuple[str, str]] = []
    for row in websites:
        resource_id = row.get("id")
        visibility = row.get("visibility", resources.get(resource_id, {}).get("visibility", "public-metadata"))
        canonical_url = row.get("canonicalUrl") or row.get("url")
        if visibility != "public-metadata" or not isinstance(resource_id, str) or not isinstance(canonical_url, str):
            continue
        try:
            link_preview_path(resource_id)
        except ValueError:
            continue
        if selected is None or resource_id in selected:
            work.append((resource_id, canonical_url))
    if selected is not None and selected != {resource_id for resource_id, _ in work}:
        raise ValueError("Resource selection contains unknown or non-public Websites")
    work.sort()
    with ThreadPoolExecutor(max_workers=min(4, len(work) or 1)) as executor:
        statuses = executor.map(
            lambda item: acquire_link_preview(root, item[0], item[1], refresh=refresh),
            work,
        )
        results = {resource_id: status for (resource_id, _), status in zip(work, statuses)}
    return {
        "websites": len(results),
        "ready": sum(status == "READY" for status in results.values()),
        "pending": sum(status != "READY" for status in results.values()),
        "pendingResourceIds": [resource_id for resource_id, status in results.items() if status != "READY"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("backfill",))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--refresh", action="store_true", help="replace valid cached previews")
    parser.add_argument("--resource-id", action="append", dest="resource_ids", help="only acquire the selected public Website RES IDs (repeatable)")
    args = parser.parse_args()
    result = backfill_link_previews(args.root, refresh=args.refresh, resource_ids=args.resource_ids)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
