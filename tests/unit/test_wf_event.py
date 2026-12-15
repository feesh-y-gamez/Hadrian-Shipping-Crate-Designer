"""Tests for scripts/wf_event.py (monitor-integration, log #82). No server, no network."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
wf_event = importlib.import_module("wf_event")

WI = "a" * 32


def git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return res.stdout.strip()


def commit(cwd: Path, msg: str) -> None:
    git(cwd, "commit", "--allow-empty", "-q", "-m", msg)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@example.com")
    git(r, "config", "user.name", "T")
    commit(r, "base")
    return r


@pytest.fixture
def step_repo(repo: Path) -> Path:
    """A feature branch whose own first commit carries the trailer."""
    git(repo, "switch", "-q", "-c", "feat/m1-x")
    commit(repo, f"Start M1\n\nWork-Item: {WI}")
    return repo


def test_work_item_id_multiple_trailers_first_wins_with_warning(repo, capsys):
    """Stage 4 gap 2 (log #85): two trailers on one commit give the first, plus a warning."""
    git(repo, "switch", "-q", "-c", "feat/m1-x")
    commit(repo, f"Start M1\n\nWork-Item: {'1' * 32}\nWork-Item: {'2' * 32}")
    assert wf_event.work_item_id(repo) == "1" * 32
    err = capsys.readouterr().err
    assert "2 Work-Item trailers" in err and "first" in err


def test_work_item_id_single_trailer_no_warning(step_repo, capsys):
    assert wf_event.work_item_id(step_repo) == WI
    assert capsys.readouterr().err == ""


@pytest.fixture
def fake_logger(tmp_path: Path) -> tuple[Path, Path]:
    out = tmp_path / "argv.json"
    script = tmp_path / "fake_logger.py"
    script.write_text(
        "import json, sys\n"
        f"open({str(out)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
        "sys.exit(int(__import__('os').environ.get('FAKE_RC', '0')))\n"
    )
    return script, out


# --- work_item_id -------------------------------------------------------------------------

def test_work_item_id_reads_trailer(step_repo):
    assert wf_event.work_item_id(step_repo) == WI


def test_work_item_id_newest_trailer_wins(step_repo):
    new = "b" * 32
    commit(step_repo, f"Later\n\nWork-Item: {new}")
    commit(step_repo, "no trailer here")
    assert wf_event.work_item_id(step_repo) == new


def test_work_item_id_none_without_trailer(repo):
    git(repo, "switch", "-q", "-c", "feat/m2-y")
    commit(repo, "plain commit")
    assert wf_event.work_item_id(repo) is None


def test_work_item_id_ignores_trailer_already_on_main(repo):
    commit(repo, f"On main\n\nWork-Item: {'c' * 32}")
    git(repo, "switch", "-q", "-c", "feat/m3-z")
    commit(repo, "branch commit, no trailer")
    assert wf_event.work_item_id(repo) is None


def test_work_item_id_on_main_itself_is_none(repo):
    commit(repo, f"On main\n\nWork-Item: {'c' * 32}")
    assert wf_event.work_item_id(repo) is None


def test_work_item_id_origin_main_fallback(step_repo):
    git(step_repo, "update-ref", "refs/remotes/origin/main", "main")
    git(step_repo, "branch", "-q", "-D", "main")
    assert wf_event.work_item_id(step_repo) == WI


def test_work_item_id_no_main_at_all(step_repo):
    git(step_repo, "branch", "-q", "-D", "main")
    assert wf_event.work_item_id(step_repo) is None


def test_current_branch(step_repo):
    assert wf_event.current_branch(step_repo) == "feat/m1-x"


def test_git_failure_raises_usage_error(tmp_path):
    with pytest.raises(wf_event.UsageError):
        wf_event.current_branch(tmp_path)  # not a git repo


# --- build_args ---------------------------------------------------------------------------

@pytest.mark.parametrize("role", wf_event.WORK_ITEM_STAGES)
def test_build_args_work_item_stage_appends_git_fields(step_repo, role):
    argv = ["started", "phase1#M1", "--role", role]
    assert wf_event.build_args(argv, step_repo) == [
        *argv, "--work-item", WI, "--repo", "hadrian", "--branch", "feat/m1-x"]


@pytest.mark.parametrize("role", wf_event.PLAN_STAGES)
def test_build_args_plan_stage_passes_through(repo, role):
    # a plain repo with no trailer: plan stages must not need one
    argv = ["ended", "phase1", "--role", role, "--outcome", "done"]
    assert wf_event.build_args(argv, repo) == argv


def test_build_args_flush(repo):
    assert wf_event.build_args(["flush"], repo) == ["flush"]


@pytest.mark.parametrize("argv", [[], ["bogus", "x"]])
def test_build_args_bad_command(repo, argv):
    with pytest.raises(wf_event.UsageError, match="first argument"):
        wf_event.build_args(argv, repo)


@pytest.mark.parametrize("flag", ["--work-item", "--repo", "--branch"])
def test_build_args_rejects_caller_git_fields(step_repo, flag):
    with pytest.raises(wf_event.UsageError, match="filled in from git"):
        wf_event.build_args(["started", "i", "--role", "edit", flag, "v"], step_repo)


def test_build_args_requires_role(step_repo):
    with pytest.raises(wf_event.UsageError, match="--role"):
        wf_event.build_args(["started", "i"], step_repo)


def test_build_args_role_flag_without_value(step_repo):
    with pytest.raises(wf_event.UsageError, match="--role"):
        wf_event.build_args(["started", "i", "--role"], step_repo)


def test_build_args_unknown_role(step_repo):
    with pytest.raises(wf_event.UsageError, match="not one of the twelve"):
        wf_event.build_args(["started", "i", "--role", "wizard"], step_repo)


def test_build_args_work_item_stage_without_trailer(repo):
    git(repo, "switch", "-q", "-c", "feat/m2-y")
    commit(repo, "plain")
    with pytest.raises(wf_event.UsageError, match="Work-Item"):
        wf_event.build_args(["started", "i", "--role", "edit"], repo)


def test_stage_lists_are_the_twelve_disjoint():
    assert len(wf_event.WORK_ITEM_STAGES) + len(wf_event.PLAN_STAGES) == 12
    assert not set(wf_event.WORK_ITEM_STAGES) & set(wf_event.PLAN_STAGES)


# --- main ---------------------------------------------------------------------------------

def test_main_runs_logger_with_built_args(step_repo, fake_logger):
    script, out = fake_logger
    rc = wf_event.main(["started", "phase1#M1", "--role", "test"], logger=script, cwd=step_repo)
    assert rc == 0
    assert json.loads(out.read_text()) == [
        "started", "phase1#M1", "--role", "test",
        "--work-item", WI, "--repo", "hadrian", "--branch", "feat/m1-x"]


def test_main_runs_logger_in_given_cwd(step_repo, tmp_path):
    """Stage 4 gap 3 (log #85): the logger's working directory is `cwd`."""
    out = tmp_path / "cwd.txt"
    script = tmp_path / "cwd_logger.py"
    script.write_text(f"import os\nopen({str(out)!r}, 'w').write(os.getcwd())\n")
    assert wf_event.main(["flush"], logger=script, cwd=step_repo) == 0
    assert Path(out.read_text()).resolve() == step_repo.resolve()


def test_main_plan_stage_sent_without_git_fields(repo, fake_logger):
    script, out = fake_logger
    argv = ["ended", "phase1", "--role", "push", "--outcome", "done"]
    assert wf_event.main(argv, logger=script, cwd=repo) == 0
    assert json.loads(out.read_text()) == argv


def test_main_returns_logger_exit_code(repo, fake_logger, monkeypatch):
    script, _ = fake_logger
    monkeypatch.setenv("FAKE_RC", "7")
    assert wf_event.main(["flush"], logger=script, cwd=repo) == 7


def test_main_usage_error_exits_2_and_does_not_call_logger(repo, fake_logger, capsys):
    script, out = fake_logger
    rc = wf_event.main(["started", "i", "--role", "edit", "--repo", "x"], logger=script, cwd=repo)
    assert rc == 2
    assert "wf_event:" in capsys.readouterr().err
    assert not out.exists()


def test_main_work_item_stage_without_trailer_exits_2(repo, fake_logger):
    script, out = fake_logger
    git(repo, "switch", "-q", "-c", "feat/m2-y")
    commit(repo, "plain")
    assert wf_event.main(["started", "i", "--role", "edit"], logger=script, cwd=repo) == 2
    assert not out.exists()


def test_main_missing_logger_exits_0_with_note(repo, tmp_path, capsys):
    rc = wf_event.main(["flush"], logger=tmp_path / "nope.py", cwd=repo)
    assert rc == 0
    assert "monitor/ is empty" in capsys.readouterr().err


def test_main_uses_sys_argv_when_argv_none(repo, fake_logger, monkeypatch):
    script, out = fake_logger
    monkeypatch.setattr(sys, "argv", ["wf_event.py", "flush"])
    assert wf_event.main(None, logger=script, cwd=repo) == 0
    assert json.loads(out.read_text()) == ["flush"]


# --- config/monitor.example.json ---------------------------------------------------------

def test_example_config_passes_monitor_validator(repo_root):
    src = repo_root / "monitor" / "src"
    if not (src / "agentic_dev_monitor").is_dir():
        pytest.skip("monitor/ submodule is not checked out (public clone or CI)")
    import os
    env = {**os.environ, "PYTHONPATH": str(src)}
    res = subprocess.run(
        [sys.executable, "-m", "agentic_dev_monitor.config", "--check",
         str(repo_root / "config" / "monitor.example.json")],
        env=env, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def test_example_config_names_the_wrapper_repo(repo_root):
    cfg = json.loads((repo_root / "config" / "monitor.example.json").read_text())
    assert wf_event.REPO_NAME in [r["name"] for r in cfg["repos"]]
    assert next(r for r in cfg["repos"] if r["name"] == wf_event.REPO_NAME)[
        "landed_branch"] == wf_event.LANDED_BRANCH
