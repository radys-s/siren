"""Load tasks and attempts from disk."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from .models import Attempt, Task


def load_task(task_dir: Path) -> Task:
    """Load tasks/<id>/task.toml."""
    toml_path = task_dir / "task.toml"
    with toml_path.open("rb") as fh:
        data = tomllib.load(fh)
    task = Task.from_dict(data)
    if task.id != task_dir.name:
        raise ValueError(
            f"task id {task.id!r} does not match folder {task_dir.name!r}"
        )
    return task


def load_tasks(tasks_root: Path) -> dict[str, Task]:
    """Load every task under tasks_root, keyed by id."""
    tasks: dict[str, Task] = {}
    for child in sorted(tasks_root.iterdir()):
        if child.is_dir() and (child / "task.toml").exists():
            task = load_task(child)
            tasks[task.id] = task
    return tasks


def load_attempt(path: Path) -> Attempt:
    """Load one attempt from a JSON file."""
    with path.open("r", encoding="utf-8") as fh:
        return Attempt.from_dict(json.load(fh))


def load_attempts(path: Path) -> list[Attempt]:
    """Load every attempt under a directory (one JSON file each), or a single file."""
    if path.is_file():
        return [load_attempt(path)]
    attempts: list[Attempt] = []
    for child in sorted(path.rglob("*.json")):
        attempts.append(load_attempt(child))
    return attempts
