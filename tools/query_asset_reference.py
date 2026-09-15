from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from asset_query_protocol import process_request


def _read_request(path_text: str):
    if path_text == "-":
        return json.load(sys.stdin)
    return json.loads(Path(path_text).read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Machine-readable Asset Reference query boundary for UnityAgent and other clients."
    )
    parser.add_argument(
        "--request",
        default="-",
        help="JSON request file path, or '-' to read JSON from stdin.",
    )
    parser.add_argument("--compact", action="store_true", help="Emit compact JSON.")
    args = parser.parse_args()

    try:
        request = _read_request(args.request)
    except (OSError, json.JSONDecodeError) as exc:
        result = {
            "schemaVersion": "1.0.0",
            "requestId": None,
            "status": "blocked",
            "error": {
                "type": exc.__class__.__name__,
                "message": str(exc),
            },
        }
    else:
        result = process_request(request)

    json.dump(
        result,
        sys.stdout,
        ensure_ascii=False,
        indent=None if args.compact else 2,
        separators=(",", ":") if args.compact else None,
    )
    sys.stdout.write("\n")
    raise SystemExit(0 if result.get("status") == "ok" else 2)


if __name__ == "__main__":
    main()
