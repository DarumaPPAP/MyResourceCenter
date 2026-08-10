from __future__ import annotations

import argparse
import json
import socket
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest_rows(name: str):
    manifest = load_json(CATALOG / name)
    rows = []
    for shard in manifest.get("shards", []):
        rows.extend(load_json(CATALOG / shard))
    return rows


def probe(url: str, timeout: float) -> dict:
    headers = {"User-Agent": "MyResourceCenter-SourceHealth/1.0"}
    request = urllib.request.Request(url, headers=headers, method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return {
                "status": "ok",
                "httpStatus": response.status,
                "finalUrl": response.geturl(),
                "etag": response.headers.get("ETag"),
                "lastModified": response.headers.get("Last-Modified"),
            }
    except urllib.error.HTTPError as error:
        if error.code in (403, 405):
            try:
                request = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-0"}, method="GET")
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    return {
                        "status": "ok",
                        "httpStatus": response.status,
                        "finalUrl": response.geturl(),
                        "etag": response.headers.get("ETag"),
                        "lastModified": response.headers.get("Last-Modified"),
                    }
            except Exception as retry_error:
                return {"status": "warning", "error": str(retry_error), "httpStatus": error.code}
        return {"status": "broken" if error.code in (404, 410) else "warning", "httpStatus": error.code, "error": str(error)}
    except (urllib.error.URLError, socket.timeout, TimeoutError) as error:
        return {"status": "warning", "error": str(error)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--limit", type=int, default=0, help="0 means all sources")
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "source-health.json")
    args = parser.parse_args()

    resources = load_manifest_rows("resources.json")
    rows = [row for row in resources if row.get("url", "").startswith(("http://", "https://"))]
    if args.limit > 0:
        rows = rows[: args.limit]

    results = []
    for row in rows:
        result = probe(row["url"], args.timeout)
        results.append({"id": row.get("id"), "title": row.get("title"), "url": row["url"], **result})
        print(f"[{result['status']}] {row.get('id', '-')}: {row['url']}")

    report = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "checked": len(results),
        "ok": sum(1 for x in results if x["status"] == "ok"),
        "warning": sum(1 for x in results if x["status"] == "warning"),
        "broken": sum(1 for x in results if x["status"] == "broken"),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Source health: {report['ok']} ok / {report['warning']} warning / {report['broken']} broken")


if __name__ == "__main__":
    main()
