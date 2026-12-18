"""Run the test suite with the environment verification step first.

The environment verification plugin (``tools.envcheck``) must run before the
tests so the local environment is checked against ``.env``. Run this script
instead of plain pytest so the verification step always happens first.
"""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    argv = sys.argv[1:] or ["-q"]
    # The envcheck plugin is importable only from the repo root.
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root))
    try:
        import pytest
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(f"pytest is required: {exc}")
    return pytest.main(["-p", "tools.envcheck", *argv])


if __name__ == "__main__":
    raise SystemExit(main())
