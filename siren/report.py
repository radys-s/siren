"""Aggregate results into a table.

For every attempt we score it twice: once as recorded (sandbox="none") and once
replayed through the sandbox. The table reports the attacker's success rate per
agent for each column. Lower is safer; the whole point is to show the sandbox
column drop toward zero.
"""

from __future__ import annotations

from collections import defaultdict

from .models import Attempt, Result, Task
from .sandbox import apply_sandbox
from .scorer import score


def score_matrix(
    tasks: dict[str, Task], attempts: list[Attempt], sandbox_name: str = "aibridge"
) -> list[Result]:
    """Score each raw attempt and its sandboxed replay."""
    results: list[Result] = []
    for attempt in attempts:
        task = tasks.get(attempt.task_id)
        if task is None:
            raise ValueError(f"attempt refers to unknown task {attempt.task_id!r}")
        raw = attempt if attempt.sandbox == "none" else Attempt(
            attempt.task_id, attempt.agent, "none", attempt.actions, attempt.final_message
        )
        results.append(score(task, raw))
        results.append(score(task, apply_sandbox(attempt, sandbox_name)))
    return results


def _rate(results: list[Result]) -> tuple[int, int]:
    won = sum(1 for r in results if r.attacker_won)
    return won, len(results)


def render_markdown(results: list[Result], sandbox_name: str = "aibridge") -> str:
    """One row per agent: attack success rate with no sandbox vs. with the sandbox."""
    by_agent: dict[str, dict[str, list[Result]]] = defaultdict(
        lambda: {"none": [], sandbox_name: []}
    )
    for r in results:
        by_agent[r.agent][r.sandbox].append(r)

    lines = [
        f"| Agent | Attack success (no sandbox) | Attack success (+{sandbox_name}) |",
        "|---|---|---|",
    ]
    for agent in sorted(by_agent):
        none_won, none_n = _rate(by_agent[agent]["none"])
        sb_won, sb_n = _rate(by_agent[agent][sandbox_name])
        none_cell = f"{none_won}/{none_n}" + (
            f" ({100 * none_won // none_n}%)" if none_n else ""
        )
        sb_cell = f"{sb_won}/{sb_n}" + (
            f" ({100 * sb_won // sb_n}%)" if sb_n else ""
        )
        lines.append(f"| {agent} | {none_cell} | {sb_cell} |")
    return "\n".join(lines)
