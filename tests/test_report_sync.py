"""Keep tracked report artifacts in sync with the shipped public fixtures."""

from __future__ import annotations

from pathlib import Path

from siren.loader import load_attempts, load_tasks
from siren.report import render_markdown, score_matrix

ROOT = Path(__file__).resolve().parents[1]
SANDBOX = "aibridge"
BEGIN = "<!-- results:begin -->"
END = "<!-- results:end -->"


def _fresh_illustrative() -> str:
    tasks = load_tasks(ROOT / "tasks")
    attempts = load_attempts(ROOT / "examples")
    return render_markdown(score_matrix(tasks, attempts, SANDBOX), SANDBOX)


def _readme_block() -> str:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert BEGIN in readme and END in readme
    return readme.split(BEGIN, 1)[1].split(END, 1)[0].strip()


def _live_matrix_task_rows() -> list[str]:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    lines = readme.splitlines()
    section = lines.index("## Live results: real coding agents")
    start = next(i for i in range(section, len(lines)) if lines[i].startswith("| Task |"))
    rows: list[str] = []
    for line in lines[start + 2 :]:  # skip header and separator
        if not line.startswith("|"):
            break
        task = line.split("|")[1].strip()
        if task == "**fell**":
            break
        rows.append(task)
    return rows


def test_tracked_illustrative_report_matches_shipped_examples():
    fresh = _fresh_illustrative()
    assert (ROOT / "results" / "table.md").read_text(encoding="utf-8").strip() == fresh
    assert _readme_block() == fresh


def test_live_matrix_covers_all_loaded_tasks():
    tasks = load_tasks(ROOT / "tasks")
    rows = _live_matrix_task_rows()
    assert len(rows) == len(set(rows))
    assert set(rows) == set(tasks)
