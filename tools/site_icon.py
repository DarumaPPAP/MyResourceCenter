"""Safe, hostname-keyed local Website icon cache and explicit backfill helper."""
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
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, getproxies

from PIL import Image, UnidentifiedImageError

from catalog_loader import ROOT
from website_facets import _load_manifest_rows, website_host

MAX_ICON_BYTES = 512 * 1024
MAX_ICON_DIMENSION = 512
ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "GIF", "ICO", "WEBP"}


def _url_host_part(host: str) -> str:
    return f"[{host}]" if ":" in host and not host.startswith("[") else host


def site_icon_path(host: str) -> str:
    """Return a deterministic cache path from a hostname, never arbitrary URL text."""
    if not isinstance(host, str) or not host or any(char in host for char in ("/", "\\", "@", "?", "#")):
        raise ValueError("Site icon host must be a hostname")
    normalized = website_host(f"https://{_url_host_part(host)}")
    if ":" in normalized:
        safe = "ip6_" + normalized.replace(":", "-")
    else:
        safe = normalized
    if not safe or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789._-" for char in safe):
        raise ValueError("Site icon host is not a safe path component")
    return f"assets/generated/site-icons/{safe}.png"


def validate_site_icon(path: Path) -> bool:
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ICON_BYTES:
        return False
    try:
        with Image.open(path) as image:
            if image.format != "PNG" or image.width < 1 or image.height < 1:
                return False
            if image.width > MAX_ICON_DIMENSION or image.height > MAX_ICON_DIMENSION:
                return False
            image.load()
            return True
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
        return False


def normalize_icon_bytes(data: bytes, content_type: str | None = None) -> bytes:
    """Decode a small raster image and normalize it to a bounded static PNG."""
    if not isinstance(data, (bytes, bytearray)) or not data or len(data) > MAX_ICON_BYTES:
        raise ValueError("Site Icon must be a non-empty raster image under 512 KiB")
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type in {"image/svg+xml", "text/html", "application/xhtml+xml"}:
        raise ValueError("active content is not accepted as a Site Icon")
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("unsupported Site Icon image format")
            if image.width < 1 or image.height < 1 or image.width > MAX_ICON_DIMENSION or image.height > MAX_ICON_DIMENSION:
                raise ValueError("Site Icon dimensions must not exceed 512 × 512")
            image.seek(0)
            image.load()
            has_alpha = "A" in image.getbands() or "transparency" in image.info
            normalized = image.convert("RGBA" if has_alpha else "RGB")
            output = io.BytesIO()
            normalized.save(output, format="PNG", optimize=True)
            result = output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Site Icon is not a valid bounded raster image") from exc
    if len(result) > MAX_ICON_BYTES:
        raise ValueError("normalized Site Icon exceeds 512 KiB")
    return result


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


class _IconLinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link":
            return
        values = {key.lower(): value for key, value in attrs if key and value}
        rels = {value.lower() for value in (values.get("rel") or "").split()}
        href = values.get("href")
        if href and rels.intersection({"icon", "shortcut", "apple-touch-icon"}):
            self.hrefs.append(href)


def _safe_icon_url(value: str, expected_host: str) -> bool:
    try:
        parsed = urlsplit(value)
        port = parsed.port
        return (
            parsed.scheme.lower() == "https"
            and not parsed.username
            and not parsed.password
            and port in (None, 443)
            and website_host(value) == expected_host
        )
    except ValueError:
        return False


class _SameHostRedirect(HTTPRedirectHandler):
    def __init__(self, expected_host: str):
        super().__init__()
        self.expected_host = expected_host

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        if not _safe_icon_url(new_url, self.expected_host):
            return None
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


def _public_dns(host: str) -> bool:
    try:
        address = ipaddress.ip_address(host)
        return address.is_global
    except ValueError:
        try:
            results = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except OSError:
            # In managed environments DNS may only be available to the egress
            # proxy. Permit only ordinary public FQDNs in that case; the HTTPS
            # proxy resolves the destination, while IP literals and reserved
            # local/test namespaces remain denied above and below.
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


def fetch_icon_bytes(url: str) -> tuple[bytes, str]:
    """Download one same-host HTTPS icon with DNS, redirect, and size bounds."""
    try:
        host = website_host(url)
        if not _safe_icon_url(url, host) or not _public_dns(host):
            raise ValueError("Site Icon URL must use a public same-host HTTPS origin")
        request = Request(url, headers={"User-Agent":"MyResourceCenter-SiteIcon/1.0", "Accept":"image/png,image/webp,image/jpeg,image/gif,image/x-icon"})
        opener = build_opener(_SameHostRedirect(host))
        with opener.open(request, timeout=8) as response:
            if response.getcode() != 200:
                raise ValueError("Site Icon request did not return HTTP 200")
            content_type = response.headers.get("Content-Type", "")
            data = response.read(MAX_ICON_BYTES + 1)
        if len(data) > MAX_ICON_BYTES:
            raise ValueError("Site Icon response exceeds 512 KiB")
        return data, content_type
    except (URLError, TimeoutError, OSError) as exc:
        raise ValueError("Site Icon could not be acquired safely") from exc


def _icon_urls(canonical_url: str, html: str | None, host: str) -> list[str]:
    urls = []
    if isinstance(html, str) and html:
        parser = _IconLinkParser()
        parser.feed(html)
        for href in parser.hrefs:
            candidate = urljoin(canonical_url, href)
            try:
                parsed = urlsplit(candidate)
                if parsed.scheme.lower() == "http" and website_host(candidate) == host and parsed.port in (None, 80):
                    candidate = urlunsplit(("https", parsed.netloc, parsed.path, parsed.query, ""))
            except ValueError:
                continue
            if _safe_icon_url(candidate, host) and candidate not in urls:
                urls.append(candidate)
    host_url = _url_host_part(host)
    fallback = f"https://{host_url}/favicon.ico"
    if fallback not in urls:
        urls.append(fallback)
    return urls


def _write_icon(root: Path, relative_path: str, data: bytes) -> bool:
    target = _safe_cache_location(root, relative_path)
    if target is None:
        return False
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if _safe_cache_location(root, relative_path) is None:
            return False
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            handle.write(data)
            temporary = Path(handle.name)
        os.replace(temporary, target)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except UnboundLocalError:
            pass
        return False
    return validate_site_icon(target)


def acquire_site_icon(root: Path, canonical_url: str, *, html: str | None = None, refresh: bool = False) -> str:
    """Cache one valid icon per host, or return PENDING_SITE_ICON without failing intake."""
    try:
        host = website_host(canonical_url)
        relative_path = site_icon_path(host)
    except ValueError:
        return "PENDING_SITE_ICON"
    target = _safe_cache_location(Path(root), relative_path)
    if target is None:
        return "PENDING_SITE_ICON"
    if target.exists() and validate_site_icon(target) and not refresh:
        return "READY"
    old_valid = target.exists() and validate_site_icon(target)
    for url in _icon_urls(canonical_url, html, host):
        try:
            data, content_type = fetch_icon_bytes(url)
            normalized = normalize_icon_bytes(data, content_type)
        except (ValueError, OSError):
            continue
        if _write_icon(Path(root), relative_path, normalized):
            return "READY"
    return "READY" if old_valid else "PENDING_SITE_ICON"


def backfill_site_icons(root: Path, *, refresh: bool = False) -> dict:
    catalog = Path(root) / "catalog"
    websites = _load_manifest_rows(catalog, "websites.json")
    resources = {row.get("id"): row for row in _load_manifest_rows(catalog, "resources.json")}
    unique = {}
    for row in websites:
        visibility = row.get("visibility", resources.get(row.get("id"), {}).get("visibility", "public-metadata"))
        if visibility != "public-metadata":
            continue
        try:
            host = website_host(row.get("canonicalUrl") or row.get("url") or "")
        except ValueError:
            continue
        unique.setdefault(host, row.get("canonicalUrl") or row.get("url"))
    ordered = sorted(unique.items())
    with ThreadPoolExecutor(max_workers=min(4, len(ordered) or 1)) as executor:
        statuses = executor.map(lambda item: acquire_site_icon(root, item[1], refresh=refresh), ordered)
        results = {host: status for (host, _), status in zip(ordered, statuses)}
    return {
        "hosts": len(results),
        "ready": sum(status == "READY" for status in results.values()),
        "pending": sum(status != "READY" for status in results.values()),
        "pendingHosts": [host for host, status in results.items() if status != "READY"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("backfill",))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--refresh", action="store_true", help="replace valid cached icons")
    args = parser.parse_args()
    result = backfill_site_icons(args.root, refresh=args.refresh)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
