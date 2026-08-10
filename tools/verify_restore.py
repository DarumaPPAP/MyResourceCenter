from __future__ import annotations

import io
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command, cwd: Path) -> None:
    print("+", " ".join(str(x) for x in command))
    subprocess.run(command, cwd=cwd, check=True)


def main() -> None:
    archive = subprocess.check_output(["git", "archive", "--format=tar", "HEAD"], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="mrc-restore-") as temp:
        restored = Path(temp) / "repo"
        restored.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
            tar.extractall(restored, filter="data")

        run([sys.executable, "tools/validate_library.py"], restored)
        run([sys.executable, "tools/validate_safe_pipeline.py"], restored)

    print("OK: clean Git archive can restore and validate MyResourceCenter")


if __name__ == "__main__":
    main()
