from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from generate_evidence_index import build_evidence_index  # noqa: E402
from generate_search_index import build_search_index  # noqa: E402
from knowledge_service.index import KnowledgeIndexAdapter  # noqa: E402
from evaluate_knowledge_retrieval import evaluate, load_cases  # noqa: E402
from validate_evidence_index import validate as validate_evidence  # noqa: E402
from validate_search_index import validate as validate_search  # noqa: E402
from knowledge_service.service import KnowledgeService  # noqa: E402


def _atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def publish(*, root: Path = ROOT, revision_dir: Path | None = None, state_path: Path | None = None, cases_path: Path | None = None) -> dict:
    evidence = build_evidence_index()
    search = build_search_index(evidence)
    evidence_errors = validate_evidence(evidence, check_rebuild=True)
    search_errors = validate_search(search, check_rebuild=True)
    if evidence_errors or search_errors:
        raise RuntimeError(
            "index validation failed; Current was not changed: "
            + "; ".join([*evidence_errors, *search_errors])
        )

    adapter = KnowledgeIndexAdapter(
        root,
        evidence_index=evidence,
        search_index=search,
        state_path=root / "catalog/.knowledge-publish-state-does-not-exist.json",
    )
    evaluation = evaluate(load_cases(cases_path or root / "catalog/knowledge-evaluation.json"), KnowledgeService(adapter))
    metrics = evaluation["metrics"]
    if (
        metrics["provenance_completeness"] < 1.0
        or metrics["acl_leakage"] != 0
        or metrics.get("expected_status_accuracy", 0.0) < 1.0
        or metrics.get("expected_document_match_accuracy", 0.0) < 1.0
    ):
        raise RuntimeError("golden retrieval evaluation failed; Current was not changed")

    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    record = adapter.revision_record()
    record.update({"created_at": now, "evaluation": evaluation, "validation_status": "passed"})
    target_revision_dir = revision_dir or root / "catalog/knowledge-revisions"
    target_state_path = state_path or root / "catalog/knowledge-index-state.json"
    _atomic_write(target_revision_dir / f"{adapter.index_revision}.json", record)
    _atomic_write(
        target_state_path,
        {
            "status": "READY",
            "source_sync_state": "synchronized",
            "current_index_revision": adapter.index_revision,
            "updated_at": now,
        },
    )
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and publish a Knowledge index revision")
    parser.add_argument("--revision-dir", type=Path)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--cases", type=Path)
    args = parser.parse_args()
    record = publish(revision_dir=args.revision_dir, state_path=args.state, cases_path=args.cases)
    print(f"Published Knowledge revision {record['index_revision']} ({record['chunk_count']} chunks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
