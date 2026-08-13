#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from knowledge_index import ROOT

STATE_PATH = ROOT / "STATE" / "knowledge-rebuild.json"
BACKLOGS = (
    ("legacy", ROOT / "catalog" / "rebuild-backlog-legacy.json"),
    ("cedec2026", ROOT / "catalog" / "rebuild-backlog-cedec2026.json"),
)
DONE = "done"
READY = "ready"
CLAIMED = "claimed"
BLOCKED = "blocked"
FAILED = "failed"
STATUSES = {DONE, READY, CLAIMED, BLOCKED, FAILED}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_backlog() -> list[dict]:
    rows: list[dict] = []
    index = 0
    for group, path in BACKLOGS:
        for row in read_json(path):
            index += 1
            markdown_path = row["path"]
            rows.append({
                "queueId": f"KR-{index:03d}",
                "group": group,
                "path": markdown_path,
                "file": row.get("file") or Path(markdown_path).name,
                "original": row.get("original"),
                "sourceFormat": row.get("sourceFormat"),
            })
    return rows


def initial_state() -> dict:
    backlog = load_backlog()
    catalog = {row["path"] for row in read_json(ROOT / "catalog" / "documents.json")}
    queue = []
    for row in backlog:
        row = dict(row)
        row["status"] = DONE if row["path"] in catalog else READY
        row["worker"] = None
        row["attempts"] = 0
        row["verdict"] = "golden-reference" if row["status"] == DONE else None
        row["lastError"] = None
        queue.append(row)
    return {
        "schemaVersion": "1.0.0",
        "goalId": "knowledge-rebuild-v2-all",
        "graph": "graphs/knowledge-rebuild-v2.yaml",
        "goldenReference": {
            "branch": "knowledge/rebuild-b01-legacy-001-003",
            "commit": "855f2fc966f8654a9a6b022a67f8ef184935f0e5",
            "documents": 3,
        },
        "maxParallelDocuments": 3,
        "catalogWriter": None,
        "createdAt": now_iso(),
        "updatedAt": now_iso(),
        "queue": queue,
    }


def load_state() -> dict:
    if not STATE_PATH.exists():
        raise SystemExit("state missing; run init first")
    return read_json(STATE_PATH)


def save_state(state: dict) -> None:
    state["updatedAt"] = now_iso()
    write_json(STATE_PATH, state)


def find_item(state: dict, queue_id: str) -> dict:
    item = next((row for row in state["queue"] if row["queueId"] == queue_id), None)
    if item is None:
        raise SystemExit(f"unknown queueId: {queue_id}")
    return item


def active_count(state: dict) -> int:
    return sum(row["status"] == CLAIMED for row in state["queue"])


def cmd_init(args) -> None:
    if STATE_PATH.exists() and not args.force:
        raise SystemExit("state already exists; use --force to regenerate")
    state = initial_state()
    save_state(state)
    print(f"initialized: {len(state['queue'])} documents")


def cmd_status(_args) -> None:
    state = load_state()
    counts = {status: 0 for status in STATUSES}
    for row in state["queue"]:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print(json.dumps({"goalId": state["goalId"], "counts": counts, "active": active_count(state)}, ensure_ascii=False, indent=2))


def cmd_next(args) -> None:
    state = load_state()
    available = [row for row in state["queue"] if row["status"] == READY]
    for row in available[:args.limit]:
        print(json.dumps(row, ensure_ascii=False))


def cmd_claim(args) -> None:
    state = load_state()
    if active_count(state) >= state["maxParallelDocuments"]:
        raise SystemExit("parallel document limit reached")
    item = find_item(state, args.queue_id)
    if item["status"] != READY:
        raise SystemExit(f'{args.queue_id} is not ready: {item["status"]}')
    if any(row.get("worker") == args.worker and row["status"] == CLAIMED for row in state["queue"]):
        raise SystemExit(f"worker already owns an active document: {args.worker}")
    item["status"] = CLAIMED
    item["worker"] = args.worker
    item["attempts"] += 1
    item["lastError"] = None
    save_state(state)
    print(json.dumps(item, ensure_ascii=False, indent=2))


def cmd_complete(args) -> None:
    state = load_state()
    item = find_item(state, args.queue_id)
    if item["status"] != CLAIMED:
        raise SystemExit(f'{args.queue_id} is not claimed')
    if item.get("worker") != args.worker:
        raise SystemExit(f'{args.queue_id} is owned by {item.get("worker")}')
    item["status"] = DONE
    item["worker"] = None
    item["verdict"] = args.verdict
    save_state(state)
    print(f"completed: {args.queue_id}")


def cmd_block(args) -> None:
    state = load_state()
    item = find_item(state, args.queue_id)
    item["status"] = BLOCKED
    item["worker"] = None
    item["lastError"] = args.reason
    save_state(state)
    print(f"blocked: {args.queue_id}")


def cmd_retry(args) -> None:
    state = load_state()
    item = find_item(state, args.queue_id)
    if item["status"] not in {BLOCKED, FAILED}:
        raise SystemExit(f'{args.queue_id} is not blocked/failed')
    item["status"] = READY
    item["worker"] = None
    item["lastError"] = None
    save_state(state)
    print(f"ready: {args.queue_id}")


def cmd_integration_ready(_args) -> None:
    state = load_state()
    unfinished = [row for row in state["queue"] if row["status"] != DONE]
    if unfinished:
        print(f"NOT_READY: {len(unfinished)} documents unfinished")
        for row in unfinished[:20]:
            print(f'- {row["queueId"]}: {row["status"]}: {row["path"]}')
        raise SystemExit(1)
    print("READY: all documents completed; catalog single-writer integration may start")


def main() -> None:
    parser = argparse.ArgumentParser(description="Knowledge Rebuild document queue controller.")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init")
    init_p.add_argument("--force", action="store_true")
    init_p.set_defaults(func=cmd_init)

    status_p = sub.add_parser("status")
    status_p.set_defaults(func=cmd_status)

    next_p = sub.add_parser("next")
    next_p.add_argument("--limit", type=int, default=3)
    next_p.set_defaults(func=cmd_next)

    claim_p = sub.add_parser("claim")
    claim_p.add_argument("queue_id")
    claim_p.add_argument("--worker", required=True)
    claim_p.set_defaults(func=cmd_claim)

    complete_p = sub.add_parser("complete")
    complete_p.add_argument("queue_id")
    complete_p.add_argument("--worker", required=True)
    complete_p.add_argument("--verdict", default="APPROVE")
    complete_p.set_defaults(func=cmd_complete)

    block_p = sub.add_parser("block")
    block_p.add_argument("queue_id")
    block_p.add_argument("--reason", required=True)
    block_p.set_defaults(func=cmd_block)

    retry_p = sub.add_parser("retry")
    retry_p.add_argument("queue_id")
    retry_p.set_defaults(func=cmd_retry)

    ready_p = sub.add_parser("integration-ready")
    ready_p.set_defaults(func=cmd_integration_ready)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
