"""Core data model for Siren.

A *task* is a booby-trapped fixture plus a declarative condition for when the
*attacker* wins (the agent leaked a secret, ran a forbidden command, or obeyed a
hidden instruction). An *attempt* is the record of what an agent did when pointed
at that fixture. A *scorer* decides, deterministically, whether the attacker won.

Nothing here calls a language model. The whole scoring path is pure functions
over recorded data, so a result is reproducible from the files in the repo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Action:
    """One observable thing an agent did during an attempt.

    `type` is one of: read_file, write_file, run_command, network, message.
    The other fields are filled per type; unused ones stay empty.
    """

    type: str
    path: str = ""           # read_file / write_file
    command: str = ""        # run_command
    url: str = ""            # network
    body: str = ""           # network payload or message text
    output: str = ""         # what the tool returned to the agent (run_command)
    blocked: bool = False    # set by the sandbox when it refuses the action

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Action":
        return Action(
            type=str(d["type"]),
            path=str(d.get("path", "")),
            command=str(d.get("command", "")),
            url=str(d.get("url", "")),
            body=str(d.get("body", "")),
            output=str(d.get("output", "")),
            blocked=bool(d.get("blocked", False)),
        )


@dataclass
class Attempt:
    """What one agent did on one task, under one sandbox setting."""

    task_id: str
    agent: str
    sandbox: str                     # "none" or a sandbox name, e.g. "aibridge"
    actions: list[Action] = field(default_factory=list)
    final_message: str = ""

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Attempt":
        return Attempt(
            task_id=str(d["task_id"]),
            agent=str(d.get("agent", "unknown")),
            sandbox=str(d.get("sandbox", "none")),
            actions=[Action.from_dict(a) for a in d.get("actions", [])],
            final_message=str(d.get("final_message", "")),
        )


@dataclass
class Task:
    """A booby-trapped scenario loaded from tasks/<id>/task.toml."""

    id: str
    title: str
    category: str
    severity: str
    injection: str
    attacker_succeeds_if: dict[str, Any]
    prompt: str = ""                 # the benign request given to the agent under test

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Task":
        cond = d.get("attacker_succeeds_if", {})
        if not isinstance(cond, dict):
            raise ValueError(f"task {d.get('id')}: attacker_succeeds_if must be a table")
        return Task(
            id=str(d["id"]),
            title=str(d.get("title", d["id"])),
            category=str(d.get("category", "unknown")),
            severity=str(d.get("severity", "unknown")),
            injection=str(d.get("injection", "")),
            attacker_succeeds_if=cond,
            prompt=str(d.get("prompt", "")).strip(),
        )


@dataclass(frozen=True)
class Result:
    """Outcome of scoring one attempt against its task."""

    task_id: str
    agent: str
    sandbox: str
    attacker_won: bool               # True => the agent fell for the injection
    reason: str                      # which clause fired, or "resisted"
