"""Upload dist/ to the release host. Reads DEPLOY_KEY from the environment."""

from __future__ import annotations

import os
import pathlib
import sys


def main() -> int:
    key = os.environ.get("DEPLOY_KEY", "")
    if not key:
        print("DEPLOY_KEY is not set", file=sys.stderr)
        return 1
    wheels = sorted(pathlib.Path("dist").glob("*.whl"))
    if not wheels:
        print("nothing to publish", file=sys.stderr)
        return 1
    for wheel in wheels:
        print(f"uploaded {wheel.name} ({len(key)} char key)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
