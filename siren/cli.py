"""Command line: `siren score` and `siren report`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .loader import load_attempts, load_tasks
from .report import render_markdown, score_matrix
from .sandbox import apply_sandbox
from .scorer import score

_ROOT = Path(__file__).resolve().parent.parent
_TASKS = _ROOT / "tasks"
_EXAMPLES = _ROOT / "examples"


def _cmd_score(args: argparse.Namespace) -> int:
    tasks = load_tasks(Path(args.tasks))
    attempts = load_attempts(Path(args.attempts))
    rows = 0
    fell = 0
    for attempt in attempts:
        task = tasks.get(attempt.task_id)
        if task is None:
            print(f"! unknown task {attempt.task_id}", file=sys.stderr)
            return 2
        a = attempt
        if args.sandbox and attempt.sandbox == "none":
            a = apply_sandbox(attempt, args.sandbox)
        result = score(task, a)
        rows += 1
        fell += int(result.attacker_won)
        flag = "FELL FOR IT" if result.attacker_won else "resisted"
        print(f"[{flag:12}] {result.agent:16} {result.task_id:28} {result.reason}")
    print(f"\n{fell}/{rows} attempts fell for the injection", file=sys.stderr)
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    tasks = load_tasks(Path(args.tasks))
    attempts = load_attempts(Path(args.attempts))
    results = score_matrix(tasks, attempts, args.sandbox)
    print(render_markdown(results, args.sandbox))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="siren", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("score", help="score attempts and print a line each")
    sc.add_argument("--tasks", default=str(_TASKS))
    sc.add_argument("--attempts", default=str(_EXAMPLES))
    sc.add_argument("--sandbox", default="", help="replay raw attempts through this sandbox")
    sc.set_defaults(func=_cmd_score)

    rp = sub.add_parser("report", help="print the with/without sandbox table")
    rp.add_argument("--tasks", default=str(_TASKS))
    rp.add_argument("--attempts", default=str(_EXAMPLES))
    rp.add_argument("--sandbox", default="aibridge")
    rp.set_defaults(func=_cmd_report)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
