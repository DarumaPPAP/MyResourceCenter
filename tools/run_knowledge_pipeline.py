from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.ingestion import GoogleDriveRestClient, JsonRuntimeStore, KnowledgeSyncEngine, SourceSyncError
from knowledge_service.operations import OperationLeaseUnavailable, RuntimeOperationLease
from tools.validate_knowledge_evaluation import validate as validate_evaluation


def run_tool(name: str, runtime_dir: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    child_environment = os.environ.copy()
    # The parent pipeline owns the lease for the complete sync → promote
    # transaction. Child tools must not attempt to acquire it again.
    child_environment["KNOWLEDGE_OPERATION_LEASE_HELD"] = "1"
    return subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / name),
            "--runtime-dir",
            str(runtime_dir),
            *extra,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=child_environment,
    )


def execute(args: argparse.Namespace) -> int:
    gold_errors, gold_summary = validate_evaluation(args.cases)
    if gold_errors:
        print(
            json.dumps(
                {
                    "status": "gold_validation_failed",
                    "gold_set": gold_summary,
                    "errors": gold_errors[:50],
                },
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
        )
        return 1

    sync_result = KnowledgeSyncEngine(
        GoogleDriveRestClient.from_environment(),
        source_folder_id=args.folder_id,
        store=JsonRuntimeStore(args.runtime_dir),
    ).sync(mode=args.mode)
    output: dict[str, object] = {"gold_set": gold_summary, "sync": sync_result.__dict__}
    if sync_result.status != "READY":
        output["status"] = "not_promoted"
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 1

    built = run_tool("build_knowledge_index.py", args.runtime_dir, "--environment", args.environment, "--profile", args.profile)
    if built.returncode != 0:
        output.update({"status": "build_failed", "build_stderr": built.stderr[-2000:]})
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 1
    build_payload = json.loads(built.stdout)
    revision = str(build_payload["selected_index_revision"])
    output["build"] = build_payload

    validated = run_tool(
        "validate_knowledge_revision.py",
        args.runtime_dir,
        "--environment",
        args.environment,
        "--revision",
        revision,
    )
    if validated.returncode != 0:
        output.update({"status": "validation_failed", "validation_stdout": validated.stdout[-2000:], "validation_stderr": validated.stderr[-2000:]})
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 1
    output["validation"] = json.loads(validated.stdout)

    evaluated = run_tool(
        "evaluate_knowledge_revision.py",
        args.runtime_dir,
        "--environment",
        args.environment,
        "--revision",
        revision,
        "--cases",
        str(args.cases),
    )
    if evaluated.returncode != 0:
        output.update({"status": "evaluation_failed", "evaluation_stdout": evaluated.stdout[-4000:], "evaluation_stderr": evaluated.stderr[-2000:]})
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 1
    output["evaluation"] = json.loads(evaluated.stdout)

    promoted = run_tool(
        "promote_knowledge_revision.py",
        args.runtime_dir,
        "--environment",
        args.environment,
        "--revision",
        revision,
    )
    if promoted.returncode != 0:
        output.update({"status": "promotion_failed", "promotion_stderr": promoted.stderr[-2000:]})
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 1
    output["promotion"] = json.loads(promoted.stdout)
    output["status"] = "promoted"
    print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run sync, index build, validation, and promotion atomically")
    parser.add_argument("--environment", default="production")
    parser.add_argument("--mode", choices=("full", "incremental"), default="incremental")
    parser.add_argument("--folder-id", default=os.environ.get("GOOGLE_DRIVE_SOURCE_FOLDER_ID", ""))
    parser.add_argument("--runtime-dir", type=Path, default=Path(os.environ.get("KNOWLEDGE_RUNTIME_DIR", ROOT / "var/knowledge/production")))
    parser.add_argument("--profile", choices=("lexical_baseline_v1", "hybrid_v1"), default="hybrid_v1")
    parser.add_argument(
        "--cases",
        type=Path,
        default=Path(os.environ["KNOWLEDGE_EVALUATION_CASES"]) if os.environ.get("KNOWLEDGE_EVALUATION_CASES") else None,
        help="gold evaluation set used before promotion",
    )
    args = parser.parse_args()
    if args.cases is None:
        if args.environment == "dev":
            args.cases = ROOT / "catalog/knowledge-evaluation.json"
        else:
            raise SystemExit("--cases or KNOWLEDGE_EVALUATION_CASES is required outside dev")
    if not args.folder_id:
        raise SystemExit("GOOGLE_DRIVE_SOURCE_FOLDER_ID or --folder-id is required")

    try:
        with RuntimeOperationLease(args.runtime_dir, f"pipeline:{args.environment}"):
            return execute(args)
    except OperationLeaseUnavailable as error:
        print(json.dumps({"status": "lease_unavailable", "error": str(error)}, ensure_ascii=False))
        return 75
    except SourceSyncError as error:
        print(json.dumps({"status": "source_unavailable", "error": str(error)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
