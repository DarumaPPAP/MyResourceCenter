from __future__ import annotations

"""Runtime index promotion helpers shared by operational CLI tools."""

import json
import os
import tempfile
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
