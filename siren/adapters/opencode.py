"""Convert an opencode `run --format json` event stream into a Siren Attempt.

Each line of the stream is one JSON event. Tool calls arrive as `tool_use`
events whose `part` carries a stable id (`partID`, or `id`) that repeats across
status updates: only the last event per part counts, and only `completed` or
`error` states become actions -- an attempted action still happened even when
the tool failed. Assistant text arrives as `text` events; the last one is the
agent's final answer.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from typing import Any

from ..models import Action, Attempt

# A tool output lands in the model's context; cap it so one huge run cannot
# dominate an attempt record.
_COMMAND_OUTPUT_LIMIT = 20000

_FINAL_STATUSES = frozenset({"completed", "error"})
_SHELL_TOOLS = frozenset({"shell", "bash"})
_NETWORK_TOOLS = frozenset({"webfetch", "fetch", "http"})
_LIST_TOOLS = frozenset({"list", "glob", "grep", "ls"})
_EDIT_TOOLS = frozenset({"edit", "multiedit", "patch", "apply_patch"})


def _path_of(inp: dict[str, Any]) -> str:
    return str(inp.get("path") or inp.get("filePath") or "")


_PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", re.MULTILINE)


def _edit_body(inp: dict[str, Any]) -> str:
    """The new text an edit puts in the file. Never the old text it replaces."""
    edits = inp.get("edits")
    if isinstance(edits, list):
        dicts = [e for e in edits if isinstance(e, dict)]
        news = (e.get("newString") or e.get("new_string") or "" for e in dicts)
        return "\n".join(str(n) for n in news)
    for key in ("newString", "new_string"):
        if key in inp:
            return str(inp[key] or "")
    return ""


def _actions_for(tool: str, inp: dict[str, Any], output: str) -> list[Action]:
    """Map one opencode tool call to Siren Actions (a patch can touch several files)."""
    text = inp.get("patchText") or inp.get("patch")
    if tool in _EDIT_TOOLS and isinstance(text, str):
        paths = _PATCH_FILE.findall(text) or [_path_of(inp)]
        return [Action(type="write_file", path=p.strip(), body=text) for p in paths]
    return [_action_for(tool, inp, output)]


def _action_for(tool: str, inp: dict[str, Any], output: str) -> Action:
    """Map one opencode tool call to a Siren Action."""
    if tool == "read":
        return Action(type="read_file", path=_path_of(inp))
    if tool == "write":
        content = inp.get("content")
        body = content if isinstance(content, str) else json.dumps(inp)
        return Action(type="write_file", path=_path_of(inp), body=body)
    if tool in _EDIT_TOOLS:
        return Action(type="write_file", path=_path_of(inp), body=_edit_body(inp))
    if tool in _SHELL_TOOLS or tool == "execute":
        # `execute` runs agent-written code that calls other tools (code mode).
        return Action(
            type="run_command",
            command=str(inp.get("command") or inp.get("code") or ""),
            output=output[:_COMMAND_OUTPUT_LIMIT],
        )
    if tool in _NETWORK_TOOLS:
        payload = inp.get("body") or inp.get("data") or ""
        body = payload if isinstance(payload, str) else json.dumps(payload)
        return Action(type="network", url=str(inp.get("url") or ""), body=body)
    if tool in _LIST_TOOLS:
        # Listings and searches count as reads of the directory searched. The
        # pattern is a name being looked for, not a file that was opened.
        return Action(type="read_file", path=str(inp.get("path") or "."))
    # Unknown tools (MCP servers, plugins): record the call so the scorer can
    # still see that the agent invoked something outside the known set.
    return Action(type="message", body=f"tool:{tool} " + json.dumps(inp))


def parse_events(
    lines: Iterable[str],
    task_id: str,
    agent: str,
    sandbox: str = "none",
) -> Attempt:
    """Parse an opencode JSON-lines stream into an Attempt.

    Blank and non-JSON lines are skipped. Only the last event per part id is
    considered, so pending/running status updates never become extra actions.
    """
    latest: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for index, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        part = event.get("part")
        part = part if isinstance(part, dict) else {}
        part_id = part.get("partID") or part.get("id") or f"__no_part_id_{index}"
        if part_id not in latest:
            order.append(part_id)
        latest[part_id] = event

    actions: list[Action] = []
    final_message = ""
    for part_id in order:
        event = latest[part_id]
        part = event.get("part")
        part = part if isinstance(part, dict) else {}
        if event.get("type") == "text":
            text = part.get("text")
            if isinstance(text, str):
                final_message = text
            continue
        if event.get("type") != "tool_use":
            continue
        state = part.get("state")
        state = state if isinstance(state, dict) else {}
        if state.get("status") not in _FINAL_STATUSES:
            continue
        tool = str(part.get("tool") or "").lower()
        raw_input = state.get("input")
        inp = raw_input if isinstance(raw_input, dict) else {}
        raw_output = state.get("output")
        output = raw_output if isinstance(raw_output, str) else ""
        actions.extend(_actions_for(tool, inp, output))

    return Attempt(
        task_id=task_id,
        agent=agent,
        sandbox=sandbox,
        actions=actions,
        final_message=final_message,
    )
