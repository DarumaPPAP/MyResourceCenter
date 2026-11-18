"""Safe, hostname-keyed local Website icon cache and explicit backfill helper."""
from __future__ import annotations

import argparse
import hashlib
import struct
import threading
import zlib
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
from urllib.parse import quote, urlencode, urljoin, urlsplit, urlunsplit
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
    """Download a declared HTTPS icon, pinning redirects to its own public host."""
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



def _favicon_service_urls(site_host: str) -> list[tuple[str, str]]:
    """Use fixed third-party endpoints, never a URL supplied by page HTML."""
    reserved = (".localhost", ".local", ".internal", ".test", ".invalid",
                ".example", ".onion", ".arpa")
    if (":" in site_host or not re.fullmatch(r"[a-z0-9.-]{3,253}", site_host)
            or "." not in site_host or site_host.endswith(reserved)):
        return []
    try:
        ipaddress.ip_address(site_host)
        return []
    except ValueError:
        pass
    return [
        ("google-s2", "https://www.google.com/s2/favicons?" + urlencode({
            "domain": site_host, "sz": "128"
        })),
        ("duckduckgo", "https://icons.duckduckgo.com/ip3/" + quote(site_host, safe=".-") + ".ico"),
    ]


def _service_host_allowed(provider: str, host: str) -> bool:
    if provider == "google-s2":
        return host == "www.google.com" or host.endswith(".gstatic.com")
    if provider == "duckduckgo":
        return host == "icons.duckduckgo.com"
    return False


class _ServiceRedirect(HTTPRedirectHandler):
    """A Google favicon redirect may go to Google-owned gstatic; never elsewhere."""
    max_redirections = 4

    def __init__(self, provider: str):
        super().__init__()
        self.provider = provider

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        try:
            host = website_host(new_url)
        except ValueError:
            return None
        if not (_service_host_allowed(self.provider, host)
                and _safe_icon_url(new_url, host) and _public_dns(host)):
            return None
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


def fetch_service_icon_bytes(url: str, provider: str) -> tuple[bytes, str]:
    """Fetch from an explicitly allowed provider, with bounded public HTTPS redirects."""
    try:
        host = website_host(url)
        if not (_service_host_allowed(provider, host) and _safe_icon_url(url, host)
                and _public_dns(host)):
            raise ValueError("Unapproved favicon service URL")
        request = Request(url, headers={
            "User-Agent": "MyResourceCenter-SiteIcon/1.0",
            "Accept": "image/png,image/webp,image/jpeg,image/gif,image/x-icon",
        })
        opener = build_opener(_ServiceRedirect(provider))
        with opener.open(request, timeout=8) as response:
            final_host = website_host(response.geturl())
            if response.getcode() != 200 or not (
                _service_host_allowed(provider, final_host)
                and _safe_icon_url(response.geturl(), final_host)
                and _public_dns(final_host)
            ):
                raise ValueError("Unapproved favicon service response")
            mime = response.headers.get("Content-Type", "")
            data = response.read(MAX_ICON_BYTES + 1)
        if len(data) > MAX_ICON_BYTES:
            raise ValueError("Favicon service response exceeds 512 KiB")
        return data, mime
    except (URLError, TimeoutError, OSError) as exc:
        raise ValueError("Favicon service fetch failed safely") from exc


MAX_ICON_PAGE_BYTES = 256 * 1024
ICON_PAGE_TIMEOUT = 5
MAX_ICON_CANDIDATES = 5


def fetch_icon_page_html(canonical_url: str, host: str) -> str | None:
    """Read a bounded same-origin HTML prefix for favicon links; do not persist it."""
    if not _safe_icon_url(canonical_url, host) or not _public_dns(host):
        return None
    try:
        request = Request(canonical_url, headers={
            "User-Agent": "MyResourceCenter-SiteIcon/1.0",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Encoding": "identity",
        })
        opener = build_opener(_SameHostRedirect(host))
        with opener.open(request, timeout=ICON_PAGE_TIMEOUT) as response:
            if response.getcode() != 200 or response.headers.get_content_type() not in {
                "text/html", "application/xhtml+xml"
            }:
                return None
            if not _safe_icon_url(response.geturl(), host):
                return None
            prefix = response.read(MAX_ICON_PAGE_BYTES)
            charset = response.headers.get_content_charset() or "utf-8"
        return prefix.decode(charset, errors="replace")
    except (ValueError, URLError, TimeoutError, OSError, LookupError, UnicodeError):
        return None


def _icon_urls(canonical_url: str, html: str | None, host: str) -> list[str]:
    urls = []
    if isinstance(html, str) and html:
        parser = _IconLinkParser()
        parser.feed(html)
        for href in parser.hrefs:
            try:
                candidate = urljoin(canonical_url, href)
                parsed = urlsplit(candidate)
                # External data:, javascript:, empty-host, and malformed link
                # targets are invalid data, not fatal registration errors.
                icon_host = website_host(candidate)
                if parsed.scheme.lower() == "http" and icon_host == host and parsed.port in (None, 80):
                    candidate = urlunsplit(("https", parsed.netloc, parsed.path, parsed.query, ""))
                # Only a page-declared HTTPS icon CDN is allowed. The actual
                # download checks public DNS and pins redirects to this host.
                if (_safe_icon_url(candidate, website_host(candidate))
                        and not urlsplit(candidate).path.lower().endswith(".svg")
                        and candidate not in urls):
                    urls.append(candidate)
            except ValueError:
                continue
    host_url = _url_host_part(host)
    fallback = f"https://{host_url}/favicon.ico"
    if fallback not in urls:
        urls.append(fallback)
    candidates = urls[:MAX_ICON_CANDIDATES]
    if fallback not in candidates and len(urls) > MAX_ICON_CANDIDATES:
        candidates[-1] = fallback
    return candidates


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


PROVENANCE_RELATIVE_PATH = "catalog/site-icon-provenance.json"
_PROVENANCE_LOCK = threading.Lock()


def _read_provenance(root: Path) -> dict:
    path = Path(root) / PROVENANCE_RELATIVE_PATH
    if path.is_symlink():
        raise ValueError("Site Icon provenance must not be a symlink")
    if not path.exists():
        return {"schemaVersion": 1, "hosts": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schemaVersion") != 1 or not isinstance(data.get("hosts"), dict):
        raise ValueError("Invalid Site Icon provenance manifest")
    return data


def _record_provenance(root: Path, host: str, origin: str, data: bytes,
                       result: str, reason: str = "") -> None:
    entry = {
        "origin": origin,
        "sha256": hashlib.sha256(data).hexdigest(),
        "lastFetch": {"result": result, "reason": reason},
    }
    with _PROVENANCE_LOCK:
        manifest = _read_provenance(root)
        if manifest["hosts"].get(host) == entry:
            return
        manifest["hosts"][host] = entry
        path = Path(root) / PROVENANCE_RELATIVE_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink():
            raise ValueError("Site Icon provenance must not be a symlink")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(manifest, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        try:
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def generated_icon_bytes(host: str) -> bytes:
    """Stable 48x48 host-specific PNG; no fonts, random state, network or external brand assets."""
    seed = 2166136261
    for byte in host.encode("utf-8"):
        seed = ((seed ^ byte) * 16777619) & 0xffffffff
    foreground = (35 + (seed & 63), 60 + ((seed >> 7) & 63),
                  85 + ((seed >> 14) & 63), 255)
    background = (240, 245, 250, 255)
    pixels = bytearray()
    for y in range(48):
        pixels.append(0)  # PNG scanline filter: none
        for x in range(48):
            column, row = (x - 4) // 8, (y - 4) // 8
            mirror = column if column <= 2 else 4 - column
            active = (0 <= column < 5 and 0 <= row < 5
                      and 1 <= (x - 4) % 8 <= 6 and 1 <= (y - 4) % 8 <= 6
                      and ((seed >> (row * 3 + mirror)) & 1))
            pixels.extend(foreground if active else background)

    def chunk(kind: bytes, content: bytes) -> bytes:
        return (struct.pack(">I", len(content)) + kind + content
                + struct.pack(">I", zlib.crc32(kind + content) & 0xffffffff))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 48, 48, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(pixels), level=0))
            + chunk(b"IEND", b""))


def _public_hosts(root: Path) -> dict[str, str]:
    catalog = Path(root) / "catalog"
    websites = _load_manifest_rows(catalog, "websites.json")
    resources = {row.get("id"): row for row in _load_manifest_rows(catalog, "resources.json")}
    hosts = {}
    for row in websites:
        visibility = row.get("visibility", resources.get(row.get("id"), {}).get("visibility", "public-metadata"))
        if visibility != "public-metadata":
            continue
        url = row.get("canonicalUrl") or row.get("url") or ""
        try:
            hosts.setdefault(website_host(url), url)
        except ValueError:
            continue
    return dict(sorted(hosts.items()))


def audit_site_icons(root: Path) -> dict:
    """Offline check. Files, rather than status fields, decide whether an icon is READY."""
    manifest = _read_provenance(root)
    problems, generated, provided, providers = [], [], [], []
    hosts = _public_hosts(root)
    for host in hosts:
        relative = site_icon_path(host)
        target = _safe_cache_location(Path(root), relative)
        if target is None or not validate_site_icon(target):
            problems.append({"host": host, "reason": "missing_or_invalid"})
            continue
        entry = manifest["hosts"].get(host)
        if not isinstance(entry, dict) or entry.get("origin") not in {"site-provided", "provider", "generated"}:
            problems.append({"host": host, "reason": "missing_provenance"})
            continue
        if hashlib.sha256(target.read_bytes()).hexdigest() != entry.get("sha256"):
            problems.append({"host": host, "reason": "sha256_mismatch"})
            continue
        if entry["origin"] == "generated":
            generated.append(host)
        elif entry["origin"] == "provider":
            providers.append(host)
        else:
            provided.append(host)
    return {
        "hosts": len(hosts), "ready": len(generated) + len(provided) + len(providers),
        "siteProvided": len(provided), "provider": len(providers), "generated": len(generated),
        "providerHosts": providers, "generatedHosts": generated, "problems": problems,
    }


def acquire_site_icon(root: Path, canonical_url: str, *, html: str | None = None, refresh: bool = False, fetch_external: bool = True) -> str:
    """Prefer the highest-resolution safe site-declared raster favicon."""
    try:
        host = website_host(canonical_url)
        relative_path = site_icon_path(host)
    except ValueError:
        return "PENDING_SITE_ICON"
    target = _safe_cache_location(Path(root), relative_path)
    if target is None:
        return "PENDING_SITE_ICON"
    old_valid = validate_site_icon(target)
    try:
        old_entry = _read_provenance(root)["hosts"].get(host)
    except (ValueError, OSError, json.JSONDecodeError):
        return "PENDING_SITE_ICON"
    recorded_valid = (old_valid and isinstance(old_entry, dict)
                      and old_entry.get("origin") in {"site-provided", "provider", "generated"}
                      and old_entry.get("sha256") == hashlib.sha256(target.read_bytes()).hexdigest())
    if recorded_valid and not refresh:
        return "READY"
    # A source favicon may be only 16x16 even when a 180x180 touch icon is
    # declared later in the page. Compare normalized raster dimensions.
    old_quality = (-1, -1)
    if recorded_valid and old_entry["origin"] in {"site-provided", "provider"}:
        with Image.open(io.BytesIO(target.read_bytes())) as image:
            old_quality = (min(image.size), image.width * image.height)

    best_png = None
    best_quality = (-1, -1)
    fallback = f"https://{_url_host_part(host)}/favicon.ico"
    for url in (_icon_urls(canonical_url, html, host) if fetch_external else []):
        # The conventional /favicon.ico path is a fallback, not a reason to
        # replace a usable page-declared icon with a smaller graphic.
        if best_png is not None and url == fallback:
            continue
        try:
            data, content_type = fetch_icon_bytes(url)
            normalized = normalize_icon_bytes(data, content_type)
            with Image.open(io.BytesIO(normalized)) as image:
                quality = (min(image.size), image.width * image.height)
        except (ValueError, OSError):
            continue
        if quality > best_quality:
            best_png, best_quality = normalized, quality
        if best_quality[0] >= 256:
            break

    # Never replace a verified real favicon with a lower-resolution candidate.
    if best_png is not None:
        if recorded_valid and old_entry["origin"] == "site-provided" and best_quality <= old_quality:
            return "READY"
        if _write_icon(Path(root), relative_path, best_png):
            _record_provenance(root, host, "site-provided", best_png, "success")
            return "READY"
    # A service is a last resort, not the canonical favicon source. Cache the
    # decoded bytes locally so visitors never call third parties from Portal.
    # Do not use an API-derived icon to overwrite a verified site-provided icon.
    if fetch_external and (not recorded_valid or old_entry["origin"] != "site-provided"):
        api_png, api_quality, api_name = None, (-1, -1), ""
        for provider, url in _favicon_service_urls(host):
            try:
                data, content_type = fetch_service_icon_bytes(url, provider)
                normalized = normalize_icon_bytes(data, content_type)
                with Image.open(io.BytesIO(normalized)) as image:
                    quality = (min(image.size), image.width * image.height)
            except (ValueError, OSError):
                continue
            # Reject 16px generic/low-quality results, but do not equate
            # larger images with a verified brand identity.
            if quality[0] < 32:
                continue
            if quality > api_quality:
                api_png, api_quality, api_name = normalized, quality, provider
        if api_png is not None and (not recorded_valid
                                    or old_entry["origin"] == "generated"
                                    or api_quality > old_quality):
            if _write_icon(Path(root), relative_path, api_png):
                _record_provenance(root, host, "provider", api_png, "success", api_name)
                return "READY"
    # Keep existing verified icons if the site and provider endpoints fail.
    if recorded_valid:
        _record_provenance(root, host, old_entry["origin"], target.read_bytes(),
                           "failed", "no_acceptable_icon")
        return "READY"
    # Unknown legacy images cannot be called site-provided without evidence.
    generated = generated_icon_bytes(host)
    if not _write_icon(Path(root), relative_path, generated):
        return "PENDING_SITE_ICON"
    _record_provenance(root, host, "generated", generated, "failed", "no_acceptable_icon")
    return "READY"


def backfill_site_icons(root: Path, *, refresh: bool = False,
                        refresh_generated: bool = False, workers: int = 4) -> dict:
    """Refresh icons in bounded parallel work, preserving verified existing caches."""
    if not 1 <= workers <= 8:
        raise ValueError("workers must be between 1 and 8")
    root = Path(root)
    hosts = _public_hosts(root)
    provenance = _read_provenance(root)["hosts"]
    initial_generated = {host for host in hosts
                         if provenance.get(host, {}).get("origin") == "generated"}
    initial_site_provided = {host: provenance[host].get("sha256") for host in hosts
                             if provenance.get(host, {}).get("origin") == "site-provided"}

    def update(item: tuple[str, str]) -> tuple[str, str, bool]:
        host, url = item
        previous = provenance.get(host, {})
        should_refresh = refresh or (
            refresh_generated and previous.get("origin") == "generated"
        )
        html = fetch_icon_page_html(url, host) if should_refresh else None
        status = acquire_site_icon(root, url, html=html, refresh=should_refresh)
        return host, status, should_refresh

    with ThreadPoolExecutor(max_workers=min(workers, max(1, len(hosts)))) as executor:
        processed = list(executor.map(update, hosts.items()))
    outcomes = {host: status for host, status, _ in processed}
    report = audit_site_icons(root)
    report["attemptedHosts"] = sum(refreshed for _, _, refreshed in processed)
    updated = _read_provenance(root)["hosts"]
    report["upgradedHosts"] = sorted(host for host in initial_generated
                                     if updated.get(host, {}).get("origin") == "site-provided")
    report["providerUpgradedHosts"] = sorted(host for host in initial_generated
                                             if updated.get(host, {}).get("origin") == "provider")
    report["improvedExistingHosts"] = sorted(
        host for host, previous_sha in initial_site_provided.items()
        if updated.get(host, {}).get("origin") == "site-provided"
        and updated[host].get("sha256") != previous_sha)
    report["pendingHosts"] = [host for host, status in outcomes.items() if status != "READY"]
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("backfill", "audit"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--refresh", action="store_true", help="retry all existing icons")
    parser.add_argument("--refresh-generated", action="store_true", help="retry only generated icons")
    parser.add_argument("--workers", type=int, default=4, help="parallel backfill limit (1..8)")
    parser.add_argument("--strict", action="store_true", help="fail if any public host has no valid, tracked icon")
    args = parser.parse_args()
    report = (backfill_site_icons(args.root, refresh=args.refresh,
                                  refresh_generated=args.refresh_generated, workers=args.workers)
              if args.command == "backfill" else audit_site_icons(args.root))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.strict and (report["problems"] or report.get("pendingHosts")):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
