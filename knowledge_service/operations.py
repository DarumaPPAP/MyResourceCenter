from __future__ import annotations

"""Runtime index promotion helpers shared by operational CLI tools."""

import json
import os
import socket
import tempfile
import time
from pathlib import Path
from typing import Any, Mapping


def write_json_atomic(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain an object")
    return value


def index_state_path(runtime_dir: Path) -> Path:
    return runtime_dir / "index-state.json"


def revision_directory(runtime_dir: Path, revision: str) -> Path:
    return runtime_dir / "index-revisions" / revision


def revision_record_path(runtime_dir: Path, revision: str) -> Path:
    return runtime_dir / "index-revisions" / f"{revision}.json"


class OperationLeaseUnavailable(RuntimeError):
    """Raised when another process owns the runtime operation lease."""


class RuntimeOperationLease:
    """Cross-platform process lease for sync/build/promotion operations.

    The lock is held by an open file descriptor, so the operating system
    releases it when a worker crashes. Metadata is advisory and contains no
    credentials or source content.
    """

    path_name = ".knowledge-operation.lease"

    def __init__(
        self,
        runtime_dir: Path,
        operation: str,
        *,
        wait_seconds: float = 0.0,
        poll_seconds: float = 0.2,
    ) -> None:
        if not operation.strip():
            raise ValueError("operation is required")
        if wait_seconds < 0 or poll_seconds <= 0:
            raise ValueError("invalid operation lease timing")
        self.runtime_dir = runtime_dir
        self.operation = operation.strip()
        self.wait_seconds = wait_seconds
        self.poll_seconds = poll_seconds
        self.path = runtime_dir / self.path_name
        self._stream = None
        self._locked = False

    def _try_lock(self) -> None:
        if self._stream is None:
            raise RuntimeError("operation lease stream is not open")
        if os.name == "nt":
            import msvcrt

            self._stream.seek(0, os.SEEK_END)
            if self._stream.tell() == 0:
                self._stream.write(" ")
                self._stream.flush()
            self._stream.seek(0)
            msvcrt.locking(self._stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(self._stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        self._locked = True

    def _unlock(self) -> None:
        if self._stream is None or not self._locked:
            return
        if os.name == "nt":
            import msvcrt

            self._stream.seek(0)
            msvcrt.locking(self._stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(self._stream.fileno(), fcntl.LOCK_UN)
        self._locked = False

    def _holder_hint(self) -> str:
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "another runtime operation is active"
        if not isinstance(value, Mapping):
            return "another runtime operation is active"
        operation = str(value.get("operation") or "another operation")
        pid = str(value.get("pid") or "unknown")
        host = str(value.get("host") or "unknown")
        return f"lease held by {operation} (pid={pid}, host={host})"

    def acquire(self) -> "RuntimeOperationLease":
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self._stream = self.path.open("a+", encoding="utf-8")
        deadline = time.monotonic() + self.wait_seconds
        while True:
            try:
                self._try_lock()
                break
            except (BlockingIOError, OSError):
                if time.monotonic() >= deadline:
                    hint = self._holder_hint()
                    self._stream.close()
                    self._stream = None
                    raise OperationLeaseUnavailable(hint) from None
                time.sleep(self.poll_seconds)
        metadata = {
            "operation": self.operation,
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "started_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._stream.seek(0)
        self._stream.truncate()
        json.dump(metadata, self._stream, ensure_ascii=False, sort_keys=True)
        self._stream.write("\n")
        self._stream.flush()
        os.fsync(self._stream.fileno())
        return self

    def release(self) -> None:
        if self._stream is None:
            return
        try:
            if self._locked:
                self._stream.seek(0)
                self._stream.truncate()
                self._stream.flush()
                os.fsync(self._stream.fileno())
            self._unlock()
        finally:
            self._stream.close()
            self._stream = None

    def __enter__(self) -> "RuntimeOperationLease":
        return self.acquire()

    def __exit__(self, _exception_type: Any, _exception: Any, _traceback: Any) -> None:
        self.release()


def append_operation_audit(runtime_dir: Path, event: Mapping[str, Any]) -> Path:
    """Append a content-free control-plane event for promotion or rollback."""

    path = runtime_dir / "operation-audit.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **{str(key): value for key, value in event.items()},
    }
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return path
