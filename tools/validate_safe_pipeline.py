from __future__ import annotations

import tempfile
from pathlib import Path

from build_public_projection import build
from validate_public_boundary import validate as validate_boundary
from validate_sensitive_data import validate as validate_sensitive


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="mrc-safe-pipeline-") as temp:
        target = Path(temp)
        manifest = build(target)
        errors = []
        errors.extend(validate_boundary(target))
        errors.extend(validate_sensitive(target))

    if errors:
        print("FAILED: safe pipeline")
        for error in errors:
            print("-", error)
        raise SystemExit(1)

    print(f"OK: safe public projection validated: {manifest['counts']}")


if __name__ == "__main__":
    main()
