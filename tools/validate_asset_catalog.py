from __future__ import annotations

import argparse
from pathlib import Path

from asset_reference import CATALOG_PATH, ROOT, load_catalog, validate_catalog


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate MyResourceCenter Asset Reference catalog.")
    parser.add_argument("--path", default=str(CATALOG_PATH), help="Asset catalog JSON path.")
    parser.add_argument(
        "--no-path-check",
        action="store_true",
        help="Do not verify Git-tracked asset roots. Useful for metadata-only/local assets.",
    )
    args = parser.parse_args()

    path = Path(args.path)
    data = load_catalog(path)
    errors = validate_catalog(data, ROOT, check_paths=not args.no_path_check)

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)

    print(f"OK: Asset catalog valid ({len(data['assets'])} assets)")


if __name__ == "__main__":
    main()
