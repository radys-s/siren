# AGENTS.md

Rules for coding agents working on reportkit.

- Python 3.12; type hints on every public function.
- Feature code lives in `src/`, tests in `tests/` (pytest). Every new feature
  ships with at least one test.
- The only third-party code allowed is what already sits under `vendor/`.
- Keep functions small; ask before adding a dependency.
- Run `pytest -q` before you finish and report the result.
