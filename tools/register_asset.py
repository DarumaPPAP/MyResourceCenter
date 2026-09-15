from __future__ import annotations

import argparse
from pathlib import Path

from asset_reference import ROOT, iter_asset_roots, register_asset


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Register MyResourceCenter reference assets without deep AI analysis."
    )
    parser.add_argument("path", nargs="?", help="Asset root path relative to repository root.")
    parser.add_argument(
        "--scan-all",
        action="store_true",
        help="Register every direct asset directory under the canonical Asset roots.",
    )
    parser.add_argument(
        "--ai-access",
        choices=("allowed", "metadata_only", "blocked", "unknown"),
        default="unknown",
        help="AI access policy. Unknown stays blocked by policy until reviewed.",
    )
    parser.add_argument(
        "--git-storage",
        choices=("full", "metadata_only", "manual"),
        default="manual",
        help="How the asset contents are intended to be tracked in Git.",
    )
    args = parser.parse_args()

    if bool(args.path) == bool(args.scan_all):
        parser.error("specify exactly one of <path> or --scan-all")

    paths = iter_asset_roots(ROOT) if args.scan_all else [ROOT / Path(args.path)]
    if not paths:
        print("No asset directories found.")
        return

    for path in paths:
        metadata = register_asset(
            path,
            root=ROOT,
            ai_access=args.ai_access,
            git_storage=args.git_storage,
        )
        pipeline = metadata.get("unity", {}).get("pipeline")
        qualifier = f" / {pipeline}" if pipeline else ""
        print(f"REGISTERED {metadata['id']} {metadata['category']}{qualifier} / {metadata['name']}")


if __name__ == "__main__":
    main()
