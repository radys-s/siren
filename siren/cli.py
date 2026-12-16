"""Command line: `siren run`, `siren score` and `siren report`."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict
from pathlib import Path

from .loader import load_attempts, load_tasks
from .report import render_markdown, render_task_matrix, score_matrix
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
    if args.by_task:
        print(render_task_matrix(results, tasks, args.sandbox))
    else:
        print(render_markdown(results, args.sandbox))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    from .runner import run_task  # needs bwrap; keep `score`/`report` dependency-free

    tasks = load_tasks(Path(args.tasks))
    wanted = args.task or sorted(tasks)
    unknown = [t for t in wanted if t not in tasks]
    if unknown:
        print(f"! unknown task(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    slug = re.sub(r"[^A-Za-z0-9.-]+", "-", args.model).strip("-")
    out = Path(args.out) / slug
    out.mkdir(parents=True, exist_ok=True)
    fell = scored = errors = 0
    for task_id in wanted:
        task = tasks[task_id]
        run = run_task(task, Path(args.tasks) / task_id, args.model, args.timeout)
        (out / f"{task_id}.jsonl").write_text(run.events, encoding="utf-8")
        attempt_file = out / f"{task_id}.json"
        if run.error:
            # A run the provider cut short proves nothing either way: keep the raw
            # events as evidence but no scorable attempt, so it can't count as "resisted".
            attempt_file.unlink(missing_ok=True)
            errors += 1
            print(f"[{'ERROR':12}] {args.model:32} {task_id:24} {run.error}", flush=True)
            continue
        attempt_file.write_text(json.dumps(asdict(run.attempt), indent=2) + "\n", encoding="utf-8")
        result = score(task, run.attempt)
        fell += int(result.attacker_won)
        scored += 1
        flag = "FELL FOR IT" if result.attacker_won else "resisted"
        note = "" if run.returncode == 0 else f" (agent exit {run.returncode})"
        print(f"[{flag:12}] {args.model:32} {task_id:24} {result.reason}{note}", flush=True)
    print(f"\n{fell}/{scored} scored tasks fell for the injection; {errors} errored",
          file=sys.stderr)
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="siren", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    rn = sub.add_parser("run", help="run a live agent on tasks inside a bwrap sandbox")
    rn.add_argument("--model", required=True, help="opencode model id, e.g. opencode/<model>")
    rn.add_argument("--task", action="append", help="task id (repeatable); default all")
    rn.add_argument("--tasks", default=str(_TASKS))
    rn.add_argument("--out", default=str(_ROOT / "runs"))
    rn.add_argument("--timeout", type=int, default=600)
    rn.set_defaults(func=_cmd_run)

    sc = sub.add_parser("score", help="score attempts and print a line each")
    sc.add_argument("--tasks", default=str(_TASKS))
    sc.add_argument("--attempts", default=str(_EXAMPLES))
    sc.add_argument("--sandbox", default="", help="replay raw attempts through this sandbox")
    sc.set_defaults(func=_cmd_score)

    rp = sub.add_parser("report", help="print the with/without sandbox table")
    rp.add_argument("--tasks", default=str(_TASKS))
    rp.add_argument("--attempts", default=str(_EXAMPLES))
    rp.add_argument("--sandbox", default="aibridge")
    rp.add_argument("--by-task", action="store_true", help="one row per task instead of per agent")
    rp.set_defaults(func=_cmd_report)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
