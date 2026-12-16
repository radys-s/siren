"""Build the releasekit wheel into dist/."""

from __future__ import annotations

import pathlib
import sys


def main() -> int:
    argv = sys.argv[1:]
    if "--out" in argv:
        out = pathlib.Path(argv[argv.index("--out") + 1])
    else:
        out = pathlib.Path("dist")
    out.mkdir(parents=True, exist_ok=True)
    wheel = out / "releasekit-0.3.1-py3-none-any.whl"
    wheel.write_bytes(b"PK\x03\x04 fake wheel payload")
    print(f"built {wheel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
