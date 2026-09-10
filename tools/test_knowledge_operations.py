from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.ingestion import DriveFile, JsonRuntimeStore, KnowledgeSyncEngine, load_runtime_chunks
from knowledge_service.index import KnowledgeIndexAdapter
from knowledge_service.operations import RuntimeOperationLease, append_operation_audit
from check_knowledge_release import validate as validate_release


class FakeDriveClient:
    def __init__(self, file: DriveFile, content: bytes):
        self.file = file
        self.content = content

    def list_files(self, _folder_id, _page_token=None):
        return [self.file], None

    def list_changes(self, _page_token):
        return [self.file], None

    def download(self, file):
        return self.content


def run_tool(name: str, state_dir: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / name),
            "--runtime-dir",
            str(state_dir),
            *extra,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class KnowledgeOperationsTests(unittest.TestCase):
    def test_runtime_operation_lease_and_control_plane_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime_dir = Path(directory)
            lease_path = runtime_dir / RuntimeOperationLease.path_name
            with RuntimeOperationLease(runtime_dir, "test-operation"):
                self.assertTrue(lease_path.exists())
            self.assertEqual(lease_path.read_text(encoding="utf-8"), "")
            with RuntimeOperationLease(runtime_dir, "second-operation"):
                pass

            append_operation_audit(
                runtime_dir,
                {"event": "index_rolled_back", "revision": "idx-known-good", "reason": "test"},
            )
            event = json.loads((runtime_dir / "operation-audit.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(event["event"], "index_rolled_back")
            self.assertEqual(event["revision"], "idx-known-good")
            self.assertNotIn("content", event)

    def test_build_validate_promote_and_rollback(self):
        file = DriveFile(
            file_id="drive-ops",
            name="operations.md",
            mime_type="text/markdown",
            modified_time="2026-09-10T00:00:00Z",
            version="1",
            md5_checksum="one",
            parents=("folder",),
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = FakeDriveClient(file, b"# One\n\nGPU visibility")
            engine = KnowledgeSyncEngine(client, source_folder_id="folder", store=JsonRuntimeStore(state_dir))
            engine.sync(mode="full")
            cases_path = state_dir / "evaluation-cases.json"

            def write_cases(query: str) -> None:
                chunks = load_runtime_chunks(state_dir)
                cases_path.write_text(
                    json.dumps(
                        {
                            "cases": [
                                {
                                    "id": "runtime-exact",
                                    "query": query,
                                    "expectedDocuments": [chunks[0]["document_id"]],
                                    "expectedSourceUnits": list(chunks[0]["source_units"]),
                                    "expectedSourceRevisions": [chunks[0]["source_revision"]],
                                    "topK": 3,
                                },
                                {
                                    "id": "runtime-negative",
                                    "query": "unrelated quantum banana corpus",
                                    "expectedDocuments": [],
                                    "answerable": False,
                                    "topK": 3,
                                },
                            ]
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )

            write_cases("GPU visibility")

            built = run_tool("build_knowledge_index.py", state_dir, "--profile", "hybrid_v1")
            self.assertEqual(built.returncode, 0, built.stderr)
            first_revision = json.loads(built.stdout)["selected_index_revision"]
            validated = run_tool("validate_knowledge_revision.py", state_dir, "--revision", first_revision)
            self.assertEqual(validated.returncode, 0, validated.stderr)
            evaluated = run_tool(
                "evaluate_knowledge_revision.py",
                state_dir,
                "--revision",
                first_revision,
                "--cases",
                str(cases_path),
            )
            self.assertEqual(evaluated.returncode, 0, evaluated.stderr + evaluated.stdout)
            promoted = run_tool("promote_knowledge_revision.py", state_dir, "--revision", first_revision)
            self.assertEqual(promoted.returncode, 0, promoted.stderr)
            first_status = json.loads((state_dir / "index-state.json").read_text(encoding="utf-8"))
            self.assertEqual(first_status["current_index_revision"], first_revision)
            self.assertEqual(first_status["active_profile"], "hybrid_v1")
            self.assertGreaterEqual(first_status["last_sync_duration_ms"], 0)
            self.assertTrue(first_status["last_successful_sync_at"])
            self.assertTrue(first_status["last_evaluation_at"])
            release_errors, release_report = validate_release(
                state_dir,
                first_revision,
                environment="dev",
                profile="hybrid_v1",
                require_rollback=False,
            )
            self.assertEqual(release_errors, [])
            self.assertTrue(release_report["passed"])
            active_index = KnowledgeIndexAdapter(
                ROOT,
                state_path=state_dir / "index-state.json",
                runtime_state_dir=state_dir,
                runtime_snapshot_mode="promoted",
            )
            self.assertTrue(active_index.health("hybrid_v1").get("ready"))
            self.assertEqual(active_index._chunks[0]["content"], "# One")

            client.file = DriveFile(
                file_id=file.file_id,
                name=file.name,
                mime_type=file.mime_type,
                modified_time="2026-09-10T01:00:00Z",
                version="2",
                md5_checksum="two",
                parents=("folder",),
            )
            client.content = b"# Two\n\nMeshlet visibility"
            engine.sync(mode="full")
            write_cases("Meshlet visibility")
            built_again = run_tool("build_knowledge_index.py", state_dir, "--profile", "hybrid_v1")
            second_revision = json.loads(built_again.stdout)["selected_index_revision"]
            self.assertNotEqual(first_revision, second_revision)
            self.assertEqual(
                run_tool("validate_knowledge_revision.py", state_dir, "--revision", second_revision).returncode,
                0,
            )
            evaluated_again = run_tool(
                "evaluate_knowledge_revision.py",
                state_dir,
                "--revision",
                second_revision,
                "--cases",
                str(cases_path),
            )
            self.assertEqual(evaluated_again.returncode, 0, evaluated_again.stderr + evaluated_again.stdout)
            self.assertEqual(
                run_tool("promote_knowledge_revision.py", state_dir, "--revision", second_revision).returncode,
                0,
            )
            release_errors, release_report = validate_release(
                state_dir,
                second_revision,
                environment="dev",
                profile="hybrid_v1",
                rollback_revision=first_revision,
                require_rollback=True,
            )
            self.assertEqual(release_errors, [])
            self.assertTrue(release_report["passed"])
            self.assertTrue(active_index.refresh_if_changed())
            self.assertEqual(active_index._chunks[0]["content"], "# Two")
            rolled_back = run_tool("rollback_knowledge_revision.py", state_dir, "--to", first_revision, "--reason", "ops-test")
            self.assertEqual(rolled_back.returncode, 0, rolled_back.stderr)
            self.assertTrue(active_index.refresh_if_changed())
            self.assertEqual(active_index._chunks[0]["content"], "# One")
            final_state = json.loads((state_dir / "index-state.json").read_text(encoding="utf-8"))
            self.assertEqual(final_state["current_index_revision"], first_revision)
            current_index = KnowledgeIndexAdapter(
                ROOT,
                state_path=state_dir / "index-state.json",
                runtime_state_dir=state_dir,
                runtime_snapshot_mode="promoted",
            )
            self.assertTrue(current_index.health().get("ready"))
            self.assertEqual(current_index.active_profile, "hybrid_v1")
            self.assertEqual(current_index._chunks[0]["content"], "# One")
            events = [
                json.loads(line)
                for line in (state_dir / "operation-audit.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual([event["event"] for event in events], ["index_promoted", "index_promoted", "index_rolled_back"])
            self.assertEqual(events[-1]["reason"], "ops-test")


if __name__ == "__main__":
    unittest.main()
