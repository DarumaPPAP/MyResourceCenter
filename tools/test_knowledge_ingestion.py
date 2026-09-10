from __future__ import annotations

import json
import io
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_service.ingestion import (
    DriveFile,
    GOOGLE_FOLDER_MIME,
    GoogleDriveRestClient,
    JsonRuntimeStore,
    KnowledgeSyncEngine,
    chunk_source_units,
    load_runtime_chunks,
    parse_source_units,
)
from knowledge_service.contracts import KnowledgeIdentity, KnowledgeSearchRequest
from knowledge_service.index import KnowledgeIndexAdapter
from knowledge_service.service import KnowledgeService
try:
    from pptx import Presentation
    from pptx.util import Inches
except ImportError:  # pragma: no cover - optional parser dependency
    Presentation = None
    Inches = None


class FakeDriveClient:
    def __init__(self, files, contents):
        self.files = list(files)
        self.contents = dict(contents)
        self.cursor_calls = 0
        self.download_calls = []

    def get_start_page_token(self):
        return "cursor-start"

    def list_files(self, _folder_id, _page_token=None):
        return list(self.files), None

    def list_changes(self, _page_token):
        self.cursor_calls += 1
        return list(self.files), "cursor-next"

    def download(self, file):
        self.download_calls.append(file.file_id)
        return self.contents[file.file_id]


class RecursiveFakeDriveClient:
    def __init__(self, listings, contents, changes=None):
        self.listings = {key: list(value) for key, value in listings.items()}
        self.contents = dict(contents)
        self.changes = list(changes or [])

    def get_start_page_token(self):
        return "cursor-start"

    def list_files(self, folder_id, _page_token=None):
        return list(self.listings.get(folder_id, [])), None

    def list_changes(self, _page_token):
        return list(self.changes), "cursor-next"

    def download(self, file):
        return self.contents[file.file_id]


def drive_file(file_id="drive-1", name="rendering.md", modified_time="2026-09-10T00:00:00Z", parents=("folder-1",)):
    return DriveFile(
        file_id=file_id,
        name=name,
        mime_type="text/markdown",
        modified_time=modified_time,
        version="1",
        md5_checksum="hash-1",
        parents=parents,
    )


class KnowledgeIngestionTests(unittest.TestCase):
    def test_drive_download_retries_transient_failure(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b"retry-success"

        with patch.object(urllib.request, "urlopen", side_effect=[urllib.error.URLError("temporary"), Response()]) as opened:
            client = GoogleDriveRestClient("token", api_root="https://drive.example.test", max_retries=1)
            content = client.download(drive_file())
        self.assertEqual(content, b"retry-success")
        self.assertEqual(opened.call_count, 2)

    def test_drive_changes_preserve_parent_scope_and_removed_tombstones(self):
        payload = {
            "changes": [
                {
                    "fileId": "drive-removed",
                    "removed": True,
                    "file": {
                        "id": "drive-removed",
                        "name": "stale.md",
                        "mimeType": "text/markdown",
                        "parents": ["folder-1"],
                    },
                }
            ],
            "newStartPageToken": "cursor-next",
        }
        client = GoogleDriveRestClient("token", api_root="https://drive.example.test")
        with patch.object(client, "_get_json", return_value=payload) as get_json:
            files, cursor = client.list_changes("cursor-start")
        self.assertEqual(cursor, "cursor-next")
        self.assertEqual(get_json.call_count, 1)
        self.assertEqual(files[0].file_id, "drive-removed")
        self.assertTrue(files[0].trashed)
        self.assertIsNone(files[0].parents)

        scoped = DriveFile.from_payload(
            {
                "id": "drive-scoped",
                "name": "scoped.md",
                "mimeType": "text/markdown",
                "parents": ["folder-1"],
            }
        )
        self.assertEqual(scoped.parents, ("folder-1",))

    def test_text_source_units_and_chunks_are_deterministic(self):
        file = drive_file()
        content = b"# Rendering\n\nGPU visibility and meshlet culling."
        first_units = parse_source_units(file, content)
        second_units = parse_source_units(file, content)
        self.assertEqual(first_units, second_units)
        first_chunks = chunk_source_units(file, first_units, chunk_size_characters=256, overlap_characters=20)
        second_chunks = chunk_source_units(file, second_units, chunk_size_characters=256, overlap_characters=20)
        self.assertEqual([item.to_dict() for item in first_chunks], [item.to_dict() for item in second_chunks])
        self.assertEqual(first_chunks[0].source_revision, file.source_revision)
        self.assertTrue(first_chunks[0].content_hash.startswith("sha256:"))

    @unittest.skipIf(Presentation is None, "python-pptx is not installed")
    def test_pptx_preserves_slide_and_notes_source_units(self):
        presentation = Presentation()
        slide = presentation.slides.add_slide(presentation.slide_layouts[5])
        shape = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1))
        shape.text = "Slide rendering guidance"
        slide.notes_slide.notes_text_frame.text = "Speaker note with the operator detail"
        payload = io.BytesIO()
        presentation.save(payload)
        file = DriveFile(
            file_id="drive-pptx",
            name="rendering.pptx",
            mime_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            modified_time="2026-09-10T00:00:00Z",
            version="1",
        )
        units = parse_source_units(file, payload.getvalue())
        locators = {unit.source_locator for unit in units}
        self.assertIn("slide:1", locators)
        self.assertIn("notes:1", locators)
        self.assertTrue(any("Speaker note" in unit.text for unit in units))

    def test_full_sync_writes_derived_state_without_original_binary(self):
        file = drive_file()
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            engine = KnowledgeSyncEngine(
                FakeDriveClient([file], {file.file_id: b"# Rendering\n\nGPU visibility"}),
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            )
            result = engine.sync(mode="full")
            self.assertEqual(result.status, "READY")
            self.assertEqual(result.changed_count, 1)
            self.assertGreaterEqual(result.duration_ms, 0)
            state = json.loads((state_dir / "knowledge-runtime.json").read_text(encoding="utf-8"))
            self.assertEqual(state["files"][file.file_id]["status"], "READY")
            self.assertEqual(state["last_run_changed_count"], 1)
            self.assertEqual(state["last_run_failed_count"], 0)
            self.assertTrue(state["last_run_started_at"])
            self.assertTrue(state["last_run_finished_at"])
            self.assertTrue(state["last_successful_sync_at"])
            self.assertNotIn("binary", state["files"][file.file_id])
            self.assertGreater(len(load_runtime_chunks(state_dir)), 0)

    def test_full_sync_discovers_nested_source_folders(self):
        root_id = "folder-1"
        nested_folder = DriveFile(
            file_id="folder-pdf",
            name="pdf",
            mime_type=GOOGLE_FOLDER_MIME,
            modified_time="2026-09-10T00:00:00Z",
            parents=(root_id,),
        )
        nested_file = drive_file(
            file_id="drive-nested",
            name="nested.md",
            parents=(nested_folder.file_id,),
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = RecursiveFakeDriveClient(
                {root_id: [nested_folder], nested_folder.file_id: [nested_file]},
                {nested_file.file_id: b"# Nested\n\nregistered nested source"},
            )
            result = KnowledgeSyncEngine(
                client,
                source_folder_id=root_id,
                store=JsonRuntimeStore(state_dir),
            ).sync(mode="full")

            state = JsonRuntimeStore(state_dir).load()
            self.assertEqual(result.status, "READY")
            self.assertEqual(result.changed_count, 1)
            self.assertEqual(state["source_folder_ids"], ["folder-1", "folder-pdf"])
            self.assertEqual(state["source_folder_parents"], {"folder-1": [], "folder-pdf": [root_id]})
            self.assertEqual(state["files"][nested_file.file_id]["parent_ids"], ["folder-pdf"])
            self.assertEqual(load_runtime_chunks(state_dir)[0]["drive_file_id"], nested_file.file_id)

    def test_incremental_folder_move_removes_nested_runtime_records(self):
        root_id = "folder-1"
        nested_folder = DriveFile(
            file_id="folder-docs",
            name="docs",
            mime_type=GOOGLE_FOLDER_MIME,
            modified_time="2026-09-10T00:00:00Z",
            parents=(root_id,),
        )
        deeply_nested_folder = DriveFile(
            file_id="folder-markdown",
            name="Markdown",
            mime_type=GOOGLE_FOLDER_MIME,
            modified_time="2026-09-10T00:00:00Z",
            parents=(nested_folder.file_id,),
        )
        nested_file = drive_file(
            file_id="drive-nested",
            name="nested.md",
            parents=(deeply_nested_folder.file_id,),
        )
        moved_folder = DriveFile(
            file_id=nested_folder.file_id,
            name=nested_folder.name,
            mime_type=GOOGLE_FOLDER_MIME,
            modified_time="2026-09-10T01:00:00Z",
            parents=("outside-folder",),
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = RecursiveFakeDriveClient(
                {
                    root_id: [nested_folder],
                    nested_folder.file_id: [deeply_nested_folder],
                    deeply_nested_folder.file_id: [nested_file],
                },
                {nested_file.file_id: b"# Nested\n\nregistered nested source"},
            )
            engine = KnowledgeSyncEngine(
                client,
                source_folder_id=root_id,
                store=JsonRuntimeStore(state_dir),
            )
            engine.sync(mode="full")
            client.changes = [moved_folder]

            result = engine.sync(mode="incremental")

            state = JsonRuntimeStore(state_dir).load()
            self.assertEqual(result.status, "READY")
            self.assertEqual(result.deleted_count, 1)
            self.assertNotIn(nested_file.file_id, state["files"])
            self.assertEqual(state["source_folder_ids"], [root_id])
            self.assertEqual(load_runtime_chunks(state_dir), [])

    def test_incremental_removed_nested_folder_tombstone_removes_descendants(self):
        root_id = "folder-1"
        nested_folder = DriveFile(
            file_id="folder-pdf",
            name="pdf",
            mime_type=GOOGLE_FOLDER_MIME,
            modified_time="2026-09-10T00:00:00Z",
            parents=(root_id,),
        )
        nested_file = drive_file(
            file_id="drive-nested",
            name="nested.md",
            parents=(nested_folder.file_id,),
        )
        tombstone = DriveFile(
            file_id=nested_folder.file_id,
            name=nested_folder.file_id,
            mime_type="application/octet-stream",
            modified_time="",
            trashed=True,
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = RecursiveFakeDriveClient(
                {root_id: [nested_folder], nested_folder.file_id: [nested_file]},
                {nested_file.file_id: b"# Nested\n\nregistered nested source"},
            )
            engine = KnowledgeSyncEngine(
                client,
                source_folder_id=root_id,
                store=JsonRuntimeStore(state_dir),
            )
            engine.sync(mode="full")
            client.changes = [tombstone]

            result = engine.sync(mode="incremental")

            state = JsonRuntimeStore(state_dir).load()
            self.assertEqual(result.status, "READY")
            self.assertEqual(result.deleted_count, 1)
            self.assertNotIn(nested_file.file_id, state["files"])
            self.assertEqual(state["source_folder_ids"], [root_id])
            self.assertEqual(load_runtime_chunks(state_dir), [])

    def test_incremental_sync_skips_same_revision_and_uses_cursor(self):
        file = drive_file()
        client = FakeDriveClient([file], {file.file_id: b"same"})
        with tempfile.TemporaryDirectory() as directory:
            engine = KnowledgeSyncEngine(
                client,
                source_folder_id="folder-1",
                store=JsonRuntimeStore(Path(directory)),
            )
            first = engine.sync(mode="full")
            second = engine.sync(mode="incremental")
            self.assertEqual(first.status, "READY")
            self.assertEqual(second.unchanged_count, 1)
            self.assertEqual(client.cursor_calls, 1)
            self.assertEqual(JsonRuntimeStore(Path(directory)).load()["change_cursor"], "cursor-next")

    def test_changed_file_gets_new_revision_and_deleted_file_is_removed(self):
        file = drive_file()
        with tempfile.TemporaryDirectory() as directory:
            client = FakeDriveClient([file], {file.file_id: b"old"})
            engine = KnowledgeSyncEngine(
                client,
                source_folder_id="folder-1",
                store=JsonRuntimeStore(Path(directory)),
            )
            engine.sync(mode="full")
            client.files = [drive_file(modified_time="2026-09-10T01:00:00Z")]
            client.contents[file.file_id] = b"new"
            changed = engine.sync(mode="incremental")
            self.assertEqual(changed.changed_count, 1)
            changed_state = JsonRuntimeStore(Path(directory)).load()
            self.assertEqual(len(load_runtime_chunks(Path(directory))), 1)
            self.assertNotEqual(
                changed_state["files"][file.file_id]["source_revision"],
                drive_file().source_revision,
            )
            deleted = DriveFile(
                file_id=file.file_id,
                name=file.name,
                mime_type=file.mime_type,
                modified_time=file.modified_time,
                trashed=True,
            )
            client.files = [deleted]
            result = engine.sync(mode="incremental")
            self.assertEqual(result.deleted_count, 1)
            self.assertEqual(load_runtime_chunks(Path(directory)), [])

    def test_incremental_sync_does_not_add_or_keep_out_of_scope_files(self):
        in_scope = drive_file()
        out_of_scope = drive_file(
            file_id="drive-outside",
            name="outside.md",
            parents=("another-folder",),
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = FakeDriveClient([in_scope], {in_scope.file_id: b"# In scope\n\nregistered source"})
            engine = KnowledgeSyncEngine(
                client,
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            )
            engine.sync(mode="full")
            initial_chunk_count = len(load_runtime_chunks(state_dir))
            client.files = [out_of_scope]
            client.contents[out_of_scope.file_id] = b"# Outside\n\nmust not index"

            result = engine.sync(mode="incremental")

            self.assertEqual(result.changed_count, 0)
            self.assertNotIn(out_of_scope.file_id, JsonRuntimeStore(state_dir).load()["files"])
            self.assertEqual(len(load_runtime_chunks(state_dir)), initial_chunk_count)

    def test_sync_blocks_changes_without_parent_scope(self):
        unscoped = drive_file(parents=None)
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = FakeDriveClient([unscoped], {unscoped.file_id: b"must not download"})
            result = KnowledgeSyncEngine(
                client,
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            ).sync(mode="full")

            self.assertEqual(result.status, "PARTIAL")
            self.assertEqual(result.blocked_count, 1)
            self.assertEqual(client.download_calls, [])
            self.assertEqual(load_runtime_chunks(state_dir), [])

    def test_full_sync_removes_files_missing_from_authoritative_listing(self):
        first = drive_file()
        second = drive_file(file_id="drive-2", name="second.md")
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            client = FakeDriveClient(
                [first, second],
                {
                    first.file_id: b"# First\n\nfirst source",
                    second.file_id: b"# Second\n\nsecond source",
                },
            )
            engine = KnowledgeSyncEngine(
                client,
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            )
            engine.sync(mode="full")
            client.files = [first]

            result = engine.sync(mode="full")

            self.assertEqual(result.deleted_count, 1)
            self.assertNotIn(second.file_id, JsonRuntimeStore(state_dir).load()["files"])
            self.assertTrue(load_runtime_chunks(state_dir))
            self.assertTrue(all(chunk["drive_file_id"] != second.file_id for chunk in load_runtime_chunks(state_dir)))

    def test_runtime_records_are_searchable_only_after_a_runtime_index_is_built(self):
        file = drive_file()
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            engine = KnowledgeSyncEngine(
                FakeDriveClient([file], {file.file_id: b"# Rendering\n\nGPU visibility"}),
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            )
            engine.sync(mode="full")
            index = KnowledgeIndexAdapter(
                ROOT,
                runtime_state_dir=state_dir,
                state_path=state_dir / "index-state.json",
            )
            response = KnowledgeService(index).search(
                KnowledgeSearchRequest("GPU visibility", top_k=3, retrieval_profile="hybrid_v1"),
                KnowledgeIdentity("runtime-test", ("knowledge:read",)),
            )
            self.assertEqual(response.status, "success")
            self.assertEqual(response.diagnostics.backend, "hybrid")
            self.assertEqual(response.results[0].drive_file_id, file.file_id)

    def test_drive_user_permission_becomes_server_side_acl(self):
        file = DriveFile(
            file_id="drive-private",
            name="private.md",
            mime_type="text/markdown",
            modified_time="2026-09-10T00:00:00Z",
            version="1",
            md5_checksum="private",
            parents=("folder-1",),
            permissions=(
                {"type": "user", "role": "reader", "emailAddress": "alice@example.com"},
            ),
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            KnowledgeSyncEngine(
                FakeDriveClient([file], {file.file_id: b"# Private\n\nrestricted rendering"}),
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            ).sync(mode="full")
            index = KnowledgeIndexAdapter(ROOT, runtime_state_dir=state_dir, state_path=state_dir / "index-state.json")
            service = KnowledgeService(index)
            allowed = service.search(
                KnowledgeSearchRequest("restricted rendering", top_k=1),
                KnowledgeIdentity("alice@example.com", ("knowledge:read",)),
            )
            denied = service.search(
                KnowledgeSearchRequest("restricted rendering", top_k=1),
                KnowledgeIdentity("bob@example.com", ("knowledge:read",)),
            )
            self.assertEqual(allowed.status, "success")
            self.assertEqual(denied.status, "blocked")
            self.assertEqual(denied.error["code"], "FORBIDDEN_SCOPE")

    def test_drive_domain_permission_requires_matching_server_scope(self):
        file = DriveFile(
            file_id="drive-domain",
            name="domain.md",
            mime_type="text/markdown",
            modified_time="2026-09-10T00:00:00Z",
            version="1",
            md5_checksum="domain",
            parents=("folder-1",),
            permissions=(
                {"type": "domain", "role": "reader", "domain": "example.com"},
            ),
        )
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            KnowledgeSyncEngine(
                FakeDriveClient([file], {file.file_id: b"# Domain\n\nshared rendering"}),
                source_folder_id="folder-1",
                store=JsonRuntimeStore(state_dir),
            ).sync(mode="full")
            index = KnowledgeIndexAdapter(ROOT, runtime_state_dir=state_dir, state_path=state_dir / "index-state.json")
            service = KnowledgeService(index)
            allowed = service.search(
                KnowledgeSearchRequest("shared rendering", top_k=1),
                KnowledgeIdentity("alice@example.com", ("drive:domain:example.com",)),
            )
            denied = service.search(
                KnowledgeSearchRequest("shared rendering", top_k=1),
                KnowledgeIdentity("alice@example.com", ("knowledge:read",)),
            )
            self.assertEqual(allowed.status, "success")
            self.assertEqual(denied.status, "blocked")


if __name__ == "__main__":
    unittest.main()
