"""Deterministic Website Site/Author facet identity and candidate lifecycle."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
import hashlib
import ipaddress
import idna
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

from website_metadata import UNKNOWN_AUTHOR


def website_host(url: str) -> str:
    """Return a normalized hostname (including subdomain) from a safe HTTP URL."""
    if not isinstance(url, str) or not url or any(ord(c) <= 0x20 or ord(c) == 0x7f for c in url):
        raise ValueError("Website URL must be a credential-free HTTP(S) URL")
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        _ = parsed.port  # Reject malformed or out-of-range ports.
    except ValueError:
        raise ValueError("Website URL must be a credential-free HTTP(S) URL") from None
    if parsed.scheme.lower() not in {"http", "https"} or not host or parsed.username or parsed.password:
        raise ValueError("Website URL must be a credential-free HTTP(S) URL")
    host = host.rstrip(".")
    try:
        address = ipaddress.ip_address(host)
        return address.compressed.lower()
    except ValueError:
        try:
            normalized = idna.encode(host, uts46=True, transitional=False, std3_rules=True).decode("ascii").lower()
        except (idna.IDNAError, UnicodeError):
            raise ValueError("Website URL has an invalid hostname") from None
        if len(normalized) > 253:
            raise ValueError("Website URL has an invalid hostname")
        labels = normalized.split(".")
        if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels):
            raise ValueError("Website URL has an invalid hostname")
        return normalized


def normalize_site_key(value: str) -> str:
    """Normalize a CLI host key while rejecting paths, ports, and URL credentials."""
    if not isinstance(value, str) or not value or "/" in value or "@" in value or ":" in value:
        raise ValueError("Site key must be a hostname without a path or port")
    return website_host(f"https://{value}")


def normalize_author(name: str) -> str:
    """Normalize an Author only for matching; canonical source spelling is retained."""
    if not isinstance(name, str):
        raise ValueError("Author must be a string")
    normalized = unicodedata.normalize("NFKC", name)
    normalized = re.sub(r"\s+", " ", normalized.strip()).casefold()
    if not normalized:
        raise ValueError("Author must be non-empty")
    return normalized


def _public_rows(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row.get("kind", "website") == "website" and row.get("visibility", "public-metadata") == "public-metadata"]


def _approved_keys(approvals: dict, kind: str) -> set[str]:
    return {item.get("key") for item in approvals.get("sites" if kind == "site" else "authors", []) if item.get("key")}


def _display_names(rows: list[dict]) -> tuple[dict[str, Counter[str]], dict[str, Counter[str]]]:
    site_names: dict[str, Counter[str]] = defaultdict(Counter)
    author_names: dict[str, Counter[str]] = defaultdict(Counter)
    for row in _public_rows(rows):
        site_key = website_host(row.get("canonicalUrl") or row.get("url") or "")
        publisher = row.get("publisher")
        if isinstance(publisher, str) and publisher.strip():
            site_names[site_key][publisher.strip()] += 1
        seen_authors: set[str] = set()
        for author in row.get("authors") or []:
            if isinstance(author, str) and author.strip():
                author_key = normalize_author(author)
                if author_key != UNKNOWN_AUTHOR and author_key not in seen_authors:
                    author_names[author_key][author.strip()] += 1
                    seen_authors.add(author_key)
    return site_names, author_names


def _preferred_display_name(values: Counter[str], fallback: str) -> str:
    if not values:
        return fallback
    return min(
        values,
        key=lambda value: (
            -values[value],
            unicodedata.normalize("NFKC", value).casefold(),
            value,
        ),
    )


def build_candidate_state(
    rows: list[dict],
    approvals: dict,
    existing: list[dict],
    *,
    today: str | None = None,
) -> list[dict]:
    """Return deterministic pending/rejected candidates; never auto-approve."""
    today = today or date.today().isoformat()
    counts: dict[tuple[str, str], set[str]] = defaultdict(set)
    site_names, author_names = _display_names(rows)
    for index, row in enumerate(_public_rows(rows)):
        identity = str(row.get("id") or f"row-{index}")
        site_key = website_host(row.get("canonicalUrl") or row.get("url") or "")
        counts[("site", site_key)].add(identity)
        seen_authors: set[str] = set()
        for author in row.get("authors") or []:
            if not isinstance(author, str) or not author.strip():
                continue
            author_key = normalize_author(author)
            if author_key == UNKNOWN_AUTHOR or author_key in seen_authors:
                continue
            seen_authors.add(author_key)
            counts[("author", author_key)].add(identity)

    previous = {(item.get("kind"), item.get("key")): item for item in existing if item.get("kind") in {"site", "author"} and item.get("key")}
    result: list[dict] = []
    for pair, item in previous.items():
        kind, key = pair
        count = len(counts.get(pair, set()))
        names = site_names.get(key, Counter()) if kind == "site" else author_names.get(key, Counter())
        display_name = _preferred_display_name(names, key)
        if item.get("status") == "rejected":
            result.append({**item, "displayName": display_name, "count": count, "status": "rejected"})
        elif item.get("status") == "pending" and count > 3 and key not in _approved_keys(approvals, kind):
            result.append({**item, "displayName": display_name, "count": count, "status": "pending"})

    existing_pairs = set(previous)
    for kind, key in sorted(counts):
        pair = (kind, key)
        count = len(counts[pair])
        if count <= 3 or key in _approved_keys(approvals, kind) or pair in existing_pairs:
            continue
        names = site_names.get(key, set()) if kind == "site" else author_names.get(key, set())
        display_name = _preferred_display_name(names, key)
        prefix = "SITE" if kind == "site" else "AUTHOR"
        candidate_id = f"{prefix}-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:12].upper()}"
        result.append({
            "id": candidate_id,
            "kind": kind,
            "key": key,
            "displayName": display_name,
            "count": count,
            "status": "pending",
            "firstQualifiedAt": today,
        })
    return sorted(result, key=lambda item: (item["kind"], item["key"]))


def project_approved_facets(rows: list[dict], approvals: dict) -> dict:
    """Project approved facets only while they still meet the four-Website threshold."""
    public_rows = _public_rows(rows)
    site_names, author_names = _display_names(public_rows)
    site_ids: dict[str, set[str]] = defaultdict(set)
    author_ids: dict[str, set[str]] = defaultdict(set)
    for index, row in enumerate(public_rows):
        identity = str(row.get("id") or f"row-{index}")
        site_ids[website_host(row.get("canonicalUrl") or row.get("url") or "")].add(identity)
        seen_authors: set[str] = set()
        for author in row.get("authors") or []:
            if not isinstance(author, str) or not author.strip():
                continue
            key = normalize_author(author)
            if key != UNKNOWN_AUTHOR and key not in seen_authors:
                author_ids[key].add(identity)
                seen_authors.add(key)
    active_sites = {key for key, identities in site_ids.items() if len(identities) > 3}
    active_authors = {key for key, identities in author_ids.items() if len(identities) > 3}

    def projected(kind: str) -> list[dict]:
        field = "sites" if kind == "site" else "authors"
        active = active_sites if kind == "site" else active_authors
        names = site_names if kind == "site" else author_names
        output = []
        seen = set()
        for item in approvals.get(field, []):
            key = item.get("key")
            if not isinstance(key, str) or key not in active or key in seen:
                continue
            seen.add(key)
            display_name = item.get("displayName")
            if not isinstance(display_name, str) or not display_name.strip():
                display_values = names.get(key, Counter())
                display_name = _preferred_display_name(display_values, key)
            output.append({"key": key, "displayName": display_name.strip()})
        return sorted(output, key=lambda value: (value["displayName"].casefold(), value["key"]))

    return {"schemaVersion": "1.0.0", "sites": projected("site"), "authors": projected("author")}


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _load_manifest_rows(catalog: Path, manifest_name: str) -> list[dict]:
    manifest = load_json(catalog / manifest_name, {})
    rows = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(catalog / shard, []))
    return rows


def rebuild_candidates(root: Path) -> list[dict]:
    root = Path(root)
    catalog = root / "catalog"
    websites = _load_manifest_rows(catalog, "websites.json")
    resources = {row.get("id"): row for row in _load_manifest_rows(catalog, "resources.json")}
    rows = []
    for row in websites:
        resource = resources.get(row.get("id"), {})
        rows.append({**row, "visibility": row.get("visibility", resource.get("visibility", "public-metadata"))})
    approvals = load_json(catalog / "website-facet-approvals.json", {"schemaVersion":"1.0.0","sites":[],"authors":[]})
    existing = load_json(catalog / "website-facet-candidates.json", [])
    candidates = build_candidate_state(rows, approvals, existing)
    (catalog / "website-facet-candidates.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return candidates
