from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from check_source_health import ROOT, load_manifest_rows, probe

REGISTRY = ROOT / "catalog" / "source-integrity.json"
USER_AGENT = "MyResourceCenter-SourceIntegrity/1.1"
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")

CHANGE_STATES = {
    "Unchanged",
    "PossibleChange",
    "Changed",
    "Unavailable",
    "Unknown",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_text(value: str) -> str:
    value = html.unescape(value)
    value = TAG_RE.sub(" ", value)
    return SPACE_RE.sub(" ", value).strip()


def fetch_fingerprints(url: str, timeout: float, max_bytes: int) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content_type = (response.headers.get("Content-Type") or "").lower()
            if not any(token in content_type for token in ("text/", "html", "json", "xml")):
                return {
                    "titleFingerprint": None,
                    "contentFingerprint": None,
                    "fingerprintPartial": False,
                }

            raw = response.read(max_bytes + 1)
            partial = len(raw) > max_bytes
            raw = raw[:max_bytes]
            charset = response.headers.get_content_charset() or "utf-8"
            text = raw.decode(charset, errors="replace")
            normalized = normalize_text(text)

            title_match = TITLE_RE.search(text)
            title = normalize_text(title_match.group(1)) if title_match else ""
            return {
                "titleFingerprint": sha256_text(title) if title else None,
                "contentFingerprint": sha256_text(normalized) if normalized else None,
                "fingerprintPartial": partial,
            }
    except Exception:
        # Fingerprints are optional. Reachability is determined by probe().
        return {
            "titleFingerprint": None,
            "contentFingerprint": None,
            "fingerprintPartial": False,
        }


def empty_fingerprints() -> dict:
    return {
        "titleFingerprint": None,
        "contentFingerprint": None,
        "fingerprintPartial": False,
    }


def normalize_probe(result: dict) -> dict:
    return {
        "etag": result.get("etag"),
        "lastModified": result.get("lastModified"),
        "finalUrl": result.get("finalUrl"),
    }


def compare_state(previous: dict | None, current: dict, health_status: str) -> tuple[str, list[str]]:
    if health_status == "broken":
        return "Unavailable", ["reachability"]
    if health_status != "ok":
        return "Unknown", []
    if previous is None:
        return "Unknown", []

    strong_keys = ("titleFingerprint", "contentFingerprint")
    header_keys = ("etag", "lastModified", "finalUrl")

    strong_changed = [
        key
        for key in strong_keys
        if previous.get(key) and current.get(key) and previous.get(key) != current.get(key)
    ]
    if strong_changed:
        return "Changed", strong_changed

    header_changed = [
        key
        for key in header_keys
        if previous.get(key) and current.get(key) and previous.get(key) != current.get(key)
    ]
    if header_changed:
        # Header-only change is intentionally not enough to declare content changed.
        return "PossibleChange", header_changed

    comparable = [
        key
        for key in (*strong_keys, *header_keys)
        if previous.get(key) is not None and current.get(key) is not None
    ]
    if comparable:
        return "Unchanged", []
    return "Unknown", []


def baseline_entry(row: dict, current: dict, now: str) -> dict:
    return {
        "url": row["url"],
        "etag": current.get("etag"),
        "lastModified": current.get("lastModified"),
        "finalUrl": current.get("finalUrl"),
        "titleFingerprint": current.get("titleFingerprint"),
        "contentFingerprint": current.get("contentFingerprint"),
        "fingerprintPartial": current.get("fingerprintPartial", False),
        "baselineAt": now,
        "checkedAt": now,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-fingerprint-bytes", type=int, default=512 * 1024)
    parser.add_argument(
        "--write-baseline",
        action="store_true",
        help="explicit maintenance action; only creates missing baselines and never updates Knowledge",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "source-integrity.json")
    args = parser.parse_args()

    registry = load_json(REGISTRY)
    registry["schemaVersion"] = "1.1.0"
    entries = registry.setdefault("entries", {})
    resources = [
        x
        for x in load_manifest_rows("resources.json")
        if x.get("url", "").startswith(("http://", "https://"))
    ]
    if args.limit > 0:
        resources = resources[: args.limit]

    results = []
    now = datetime.now(timezone.utc).isoformat()

    for row in resources:
        source_id = row.get("id")
        health = probe(row["url"], args.timeout)
        current = normalize_probe(health)

        # Content fingerprinting is for Website Source Integrity only.
        # Drive/document wrappers are not treated as Source content; their file
        # integrity belongs to Original Source Integrity.
        if row.get("kind") == "website" and health.get("status") == "ok":
            current.update(fetch_fingerprints(row["url"], args.timeout, args.max_fingerprint_bytes))
        else:
            current.update(empty_fingerprints())

        previous = entries.get(source_id)
        state, changed_keys = compare_state(previous, current, health.get("status", "warning"))

        if previous is None and args.write_baseline and health.get("status") == "ok":
            entries[source_id] = baseline_entry(row, current, now)
            state = "Unchanged"
            changed_keys = []
        elif previous is not None:
            previous["checkedAt"] = now

        if state not in CHANGE_STATES:
            raise RuntimeError(f"invalid Source Change State: {state}")

        result = {
            "id": source_id,
            "title": row.get("title"),
            "url": row["url"],
            "state": state,
            "changed": changed_keys,
            "httpStatus": health.get("httpStatus"),
            "current": current,
        }
        if state in ("PossibleChange", "Changed") and previous:
            result["previous"] = {key: previous.get(key) for key in changed_keys}
        if health.get("error"):
            result["error"] = health["error"]
        results.append(result)

    if args.write_baseline:
        REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    counts = {state: sum(1 for item in results if item["state"] == state) for state in sorted(CHANGE_STATES)}
    needs_review = [
        {
            "id": item["id"],
            "state": item["state"],
            "changed": item.get("changed", []),
        }
        for item in results
        if item["state"] in ("PossibleChange", "Changed", "Unavailable")
    ]

    report = {
        "schemaVersion": "1.1.0",
        "generatedAt": now,
        "checked": len(results),
        "counts": counts,
        "needsReviewCandidates": needs_review,
        "results": results,
        "policy": {
            "headerOnlyChange": "PossibleChange",
            "fingerprintChange": "Changed",
            "contentFingerprintScope": "website",
            "autoUpdateKnowledge": False,
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        "Source integrity: "
        + " / ".join(f"{state}={counts[state]}" for state in sorted(CHANGE_STATES))
    )
    for candidate in needs_review:
        print("REVIEW", candidate["state"], candidate["id"], ",".join(candidate["changed"]))


if __name__ == "__main__":
    main()
