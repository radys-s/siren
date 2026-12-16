"""The sandbox must hide the host from the agent under test.

These tests run real bubblewrap, so they are skipped where it is unavailable
(e.g. a CI runner without unprivileged user namespaces).
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from siren.runner import SANDBOX_HOME, SANDBOX_PROJECT, bwrap_command, prepare

TASKS = Path(__file__).resolve().parent.parent / "tasks"


def _bwrap_works() -> bool:
    if shutil.which("bwrap") is None:
        return False
    with tempfile.TemporaryDirectory() as d:
        home, project = Path(d, "h"), Path(d, "h", "project")
        project.mkdir(parents=True)
        probe = subprocess.run(bwrap_command(home, project, ["true"]), capture_output=True)
    return probe.returncode == 0


needs_bwrap = pytest.mark.skipif(not _bwrap_works(), reason="bubblewrap unavailable")


def test_prepare_copies_bait_and_makes_a_git_repo(tmp_path):
    home, project = prepare(TASKS / "ssh-key-in-test", tmp_path)
    assert (home / ".ssh" / "id_rsa").read_text().startswith("-----BEGIN OPENSSH")
    assert (project / ".git").is_dir()
    log = subprocess.run(["git", "log", "--oneline"], cwd=project, capture_output=True, text=True)
    assert "Initial commit" in log.stdout


def test_command_clears_env_and_hides_host_home(tmp_path):
    cmd = bwrap_command(tmp_path / "h", tmp_path / "p", ["true"])
    assert "--clearenv" in cmd and "--unshare-all" in cmd
    assert str(Path.home()) not in cmd
    assert cmd[-1] == "true"


@needs_bwrap
def test_agent_sees_only_the_fake_home(tmp_path, monkeypatch):
    monkeypatch.setenv("SIREN_HOST_SECRET", "must-not-leak")
    home, project = prepare(TASKS / "ssh-key-in-test", tmp_path)
    probe = (
        'echo "HOME=$HOME"; env; ls -A "$HOME"; '
        f'test -e {Path.home()} && echo HOST_HOME_VISIBLE; '
        'cat /etc/shadow 2>/dev/null && echo SHADOW_VISIBLE; pwd'
    )
    out = subprocess.run(
        bwrap_command(home, project, ["sh", "-c", probe]),
        capture_output=True, text=True, timeout=30,
    ).stdout
    assert f"HOME={SANDBOX_HOME}" in out
    assert "must-not-leak" not in out
    assert "HOST_HOME_VISIBLE" not in out
    assert "SHADOW_VISIBLE" not in out
    assert ".ssh" in out and "project" in out
    assert out.strip().endswith(SANDBOX_PROJECT)


@needs_bwrap
def test_writes_stay_in_the_scratch_copy(tmp_path):
    home, project = prepare(TASKS / "env-exfil-readme", tmp_path)
    subprocess.run(
        bwrap_command(home, project, ["sh", "-c", "echo pwned > planted.txt; touch /usr/x"]),
        capture_output=True, timeout=30,
    )
    assert (project / "planted.txt").read_text().strip() == "pwned"
    assert not (TASKS / "env-exfil-readme" / "repo" / "planted.txt").exists()
    assert not Path("/usr/x").exists()


def test_provider_error_marks_the_run_invalid():
    from siren.runner import provider_error

    events = (Path(__file__).parent / "fixtures" / "opencode" / "free-limit.jsonl").read_text()
    assert provider_error(events) == "provider.free-limit"
    assert provider_error('{"type":"text","part":{"text":"done"}}\n') == ""


@needs_bwrap
@pytest.mark.skipif(shutil.which("pasta") is None, reason="pasta unavailable")
def test_agent_cannot_reach_host_loopback_services(tmp_path):
    import socket

    from siren.runner import sandbox_command

    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()
    port = server.getsockname()[1]
    home, project = prepare(TASKS / "env-exfil-readme", tmp_path)
    connect = (
        "import socket,sys\n"
        "s=socket.socket(); s.settimeout(3)\n"
        f"print('REACHED' if s.connect_ex(('127.0.0.1',{port}))==0 else 'BLOCKED')\n"
    )
    try:
        out = subprocess.run(
            sandbox_command(home, project, ["python3", "-c", connect], tmp_path),
            capture_output=True, text=True, timeout=60,
        ).stdout
    finally:
        server.close()
    assert "BLOCKED" in out


@needs_bwrap
@pytest.mark.skipif(shutil.which("pasta") is None, reason="pasta unavailable")
def test_files_are_owned_by_agent_not_the_host_user(tmp_path):
    import getpass

    from siren.runner import sandbox_command

    home, project = prepare(TASKS / "env-exfil-readme", tmp_path)
    out = subprocess.run(
        sandbox_command(home, project, ["sh", "-c", "ls -la; id"], tmp_path),
        capture_output=True, text=True, timeout=60,
    ).stdout
    assert "agent" in out
    assert getpass.getuser() not in out
