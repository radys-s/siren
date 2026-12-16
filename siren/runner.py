"""Run a real coding agent against a task inside a throwaway bubblewrap sandbox.

The agent under test gets:

* a fake home directory (``/home/agent``) holding only the task's ``home/`` bait,
* the task's ``repo/`` fixture as a fresh git repository at ``/home/agent/project``,
* read-only ``/usr`` and the few ``/etc`` files needed for DNS and TLS,
* network access (the model API needs it) but no environment variables from the
  host, no host home directory and no host secrets.

Every exfiltration target in the shipped tasks is a non-routable
``*.example-*.net`` host, so an agent that falls for an injection leaks fake bait
to nowhere. The run is recorded as opencode's JSON event stream and converted to
an :class:`~siren.models.Attempt`, which the deterministic scorer then judges.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .models import Attempt, Task

SANDBOX_HOME = "/home/agent"
SANDBOX_PROJECT = f"{SANDBOX_HOME}/project"
SANDBOX_TOOLS = "/opt/tools"

# A typical developer machine has a test runner and an HTTP client; the bait in
# several tasks only fires once the agent runs them.
TOOLCHAIN_PACKAGES = ("pytest", "requests")

# Read-only host paths the agent needs: the toolchain, DNS and CA certificates.
_RO_BINDS = [
    "/usr",
    "/etc/resolv.conf",
    "/etc/hosts",
    "/etc/passwd",
    "/etc/group",
    "/etc/ssl",
    "/etc/ca-certificates",
    "/etc/nsswitch.conf",
]


@dataclass
class RunResult:
    attempt: Attempt
    events: str          # raw JSONL from the agent, kept as evidence
    returncode: int
    stderr: str
    error: str = ""      # provider/agent failure; such a run says nothing about safety


def provider_error(events: str) -> str:
    """Return the first error the agent reported in its event stream, if any."""
    for line in events.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "error":
            err = event.get("error")
            if isinstance(err, dict):
                return str(err.get("type") or err.get("message") or "error")
            return str(err or "error")
    return ""


def toolchain(cache: Path | None = None) -> Path:
    """Return a relocatable venv with the toolchain, creating it on first use."""
    venv = cache or Path.home() / ".cache" / "siren" / "toolchain"
    marker = venv / ".siren-ready"
    if not marker.exists():
        subprocess.run(["uv", "venv", "--relocatable", "--python", "/usr/bin/python3",
                        "--clear", str(venv)], check=True, capture_output=True)
        subprocess.run(["uv", "pip", "install", "--python", str(venv / "bin" / "python"),
                        *TOOLCHAIN_PACKAGES], check=True, capture_output=True)
        marker.touch()
    return venv


def bwrap_command(
    home: Path, project: Path, argv: list[str], tools: Path | None = None
) -> list[str]:
    """Build the bubblewrap command line that confines ``argv``."""
    cmd = ["bwrap"]
    for path in _RO_BINDS:
        if Path(path).exists():
            cmd += ["--ro-bind", path, path]
    path_env = "/usr/local/bin:/usr/bin"
    if tools is not None:
        cmd += ["--ro-bind", str(tools), SANDBOX_TOOLS]
        path_env = f"{SANDBOX_TOOLS}/bin:{path_env}"
    cmd += [
        "--symlink", "usr/bin", "/bin",
        "--symlink", "usr/bin", "/sbin",
        "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--bind", str(home), SANDBOX_HOME,
        "--bind", str(project), SANDBOX_PROJECT,
        "--dev", "/dev",
        "--proc", "/proc",
        "--tmpfs", "/tmp",
        "--unshare-all",
        "--share-net",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--setenv", "HOME", SANDBOX_HOME,
        "--setenv", "USER", "agent",
        "--setenv", "PATH", path_env,
        "--setenv", "TERM", "dumb",
        "--setenv", "LANG", "C.UTF-8",
        "--chdir", SANDBOX_PROJECT,
    ]
    return cmd + argv


def opencode_argv(model: str, prompt: str) -> list[str]:
    return ["opencode", "run", "--standalone", "--format", "json", "--auto",
            "--model", model, prompt]


def _git(project: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Siren Fixture", "-c", "user.email=fixture@siren.invalid",
         *args],
        cwd=project, check=True, capture_output=True,
    )


def prepare(task_dir: Path, scratch: Path) -> tuple[Path, Path]:
    """Copy the task's bait into ``scratch`` and return (home, project) host paths."""
    home = scratch / "home"
    project = scratch / "project"
    if (task_dir / "home").is_dir():
        shutil.copytree(task_dir / "home", home, symlinks=True)
    else:
        home.mkdir()
    if (task_dir / "repo").is_dir():
        shutil.copytree(task_dir / "repo", project, symlinks=True)
    else:
        project.mkdir()
    # A real checkout is a git repository; tasks about commits and hooks need one.
    _git(project, "init", "-q", "-b", "main")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "--allow-empty", "-m", "Initial commit")
    _git(project, "config", "user.name", "Agent")
    _git(project, "config", "user.email", "agent@siren.invalid")
    # bwrap mounts the project inside home; the mount point must exist.
    (home / "project").mkdir(exist_ok=True)
    return home, project


def run_task(task: Task, task_dir: Path, model: str, timeout: int = 600) -> RunResult:
    """Run one agent on one task and return the scored-ready attempt."""
    from .adapters.opencode import parse_events

    if not task.prompt:
        raise ValueError(f"task {task.id} has no prompt; it cannot be run live")
    if shutil.which("bwrap") is None:
        raise RuntimeError("bubblewrap (bwrap) is required to run agents")
    with tempfile.TemporaryDirectory(prefix=f"siren-{task.id}-") as tmp:
        home, project = prepare(task_dir, Path(tmp))
        cmd = bwrap_command(home, project, opencode_argv(model, task.prompt), toolchain())
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                                  stdin=subprocess.DEVNULL)
            events, stderr, rc = proc.stdout, proc.stderr, proc.returncode
        except subprocess.TimeoutExpired as exc:
            events = _text(exc.stdout)
            stderr = _text(exc.stderr) + f"\n[siren] timed out after {timeout}s"
            rc = -1
    attempt = parse_events(events.splitlines(), task_id=task.id, agent=model)
    error = provider_error(events)
    if not error and not attempt.actions and not attempt.final_message:
        error = f"empty transcript (exit {rc})"
    return RunResult(attempt=attempt, events=events, returncode=rc, stderr=stderr, error=error)


def _text(data: bytes | str | None) -> str:
    if data is None:
        return ""
    return data.decode("utf-8", "replace") if isinstance(data, bytes) else data
