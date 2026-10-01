"""List and explicitly approve, reject, reopen, or rebuild Website facets."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from catalog_loader import ROOT
from website_facets import load_json, normalize_author, normalize_site_key, rebuild_candidates


def _write_state(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        temporary = Path(handle.name)
    os.replace(temporary, path)


def _normalize_key(kind: str, key: str) -> str:
    return normalize_site_key(key) if kind == "site" else normalize_author(key)


def _state(root: Path) -> tuple[Path, Path, dict, list]:
    catalog = Path(root) / "catalog"
    approvals_path = catalog / "website-facet-approvals.json"
    candidates_path = catalog / "website-facet-candidates.json"
    approvals = load_json(approvals_path, {"schemaVersion":"1.0.0", "sites":[], "authors":[]})
    candidates = load_json(candidates_path, [])
    if not isinstance(approvals, dict) or not isinstance(candidates, list):
        raise ValueError("Website facet state has an invalid shape")
    return approvals_path, candidates_path, approvals, candidates


def _write_pair(approvals_path: Path, candidates_path: Path, approvals: dict, candidates: list) -> None:
    # Prepare both complete files before replacing either state file.
    prepared = []
    try:
        for path, value in ((approvals_path, approvals), (candidates_path, candidates)):
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
                handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
                prepared.append((Path(handle.name), path))
        for temporary, destination in prepared:
            os.replace(temporary, destination)
    finally:
        for temporary, _ in prepared:
            temporary.unlink(missing_ok=True)


def list_state(root: Path) -> dict:
    _, _, approvals, candidates = _state(root)
    return {"approvals": approvals, "candidates": candidates}


def approve(root: Path, kind: str, key: str, display_name: str | None = None) -> dict:
    normalized = _normalize_key(kind, key)
    # Candidate files may be stale after catalog edits. Recompute eligibility
    # from current public Website registrations before accepting approval.
    rebuild_candidates(root)
    approvals_path, candidates_path, approvals, candidates = _state(root)
    candidate = next((item for item in candidates if item.get("kind") == kind and item.get("key") == normalized), None)
    if not candidate or candidate.get("status") != "pending" or candidate.get("count", 0) <= 3:
        raise ValueError(f"eligible pending {kind} candidate not found: {normalized}")
    field = "sites" if kind == "site" else "authors"
    existing = approvals.setdefault(field, [])
    if any(item.get("key") == normalized for item in existing):
        raise ValueError(f"{kind} facet is already approved: {normalized}")
    resolved_display_name = display_name.strip() if isinstance(display_name, str) and display_name.strip() else candidate.get("displayName") or normalized
    existing.append({"key": normalized, "displayName": resolved_display_name})
    existing.sort(key=lambda item: (str(item.get("displayName", "")).casefold(), item["key"]))
    candidates = [item for item in candidates if not (item.get("kind") == kind and item.get("key") == normalized)]
    _write_pair(approvals_path, candidates_path, approvals, candidates)
    return {"kind":kind, "key":normalized, "status":"approved"}


def reject(root: Path, kind: str, key: str) -> dict:
    normalized = _normalize_key(kind, key)
    approvals_path, candidates_path, approvals, candidates = _state(root)
    candidate = next((item for item in candidates if item.get("kind") == kind and item.get("key") == normalized), None)
    if not candidate or candidate.get("status") != "pending":
        raise ValueError(f"pending {kind} candidate not found: {normalized}")
    candidate["status"] = "rejected"
    _write_pair(approvals_path, candidates_path, approvals, candidates)
    return {"kind":kind, "key":normalized, "status":"rejected"}


def reopen(root: Path, kind: str, key: str) -> dict:
    normalized = _normalize_key(kind, key)
    rebuild_candidates(root)
    approvals_path, candidates_path, approvals, candidates = _state(root)
    candidate = next((item for item in candidates if item.get("kind") == kind and item.get("key") == normalized), None)
    if not candidate or candidate.get("status") != "rejected" or candidate.get("count", 0) <= 3:
        raise ValueError(f"rejected {kind} candidate above the eligibility threshold not found: {normalized}")
    candidate["status"] = "pending"
    _write_pair(approvals_path, candidates_path, approvals, candidates)
    return {"kind":kind, "key":normalized, "status":"pending"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("list", "rebuild"):
        subparsers.add_parser(command)
    for command in ("approve", "reject", "reopen"):
        item = subparsers.add_parser(command)
        item.add_argument("--kind", choices=("site", "author"), required=True)
        item.add_argument("--key", required=True)
        if command == "approve":
            item.add_argument("--display-name")
    args = parser.parse_args()
    try:
        if args.command == "list":
            result = list_state(args.root)
        elif args.command == "rebuild":
            candidates = rebuild_candidates(args.root)
            result = {"candidateCount":len(candidates), "candidates":candidates}
        elif args.command == "approve":
            result = approve(args.root, args.kind, args.key, args.display_name)
        elif args.command == "reject":
            result = reject(args.root, args.kind, args.key)
        else:
            result = reopen(args.root, args.kind, args.key)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
