"""Tests for scripts/new_step_branch.py (monitor-integration, log #82)."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import new_step_branch as nsb  # noqa: E402
import wf_event  # noqa: E402


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@example.com")
    git(r, "config", "user.name", "T")
    git(r, "commit", "--allow-empty", "-q", "-m", "base")
    return r


# --- branch_name --------------------------------------------------------------------------

@pytest.mark.parametrize("step,name,want", [
    ("M1", "config-model", "feat/m1-config-model"),
    ("M12", "x", "feat/m12-x"),
    ("P0", "a1-b2", "feat/p0-a1-b2"),
])
def test_branch_name_valid(step, name, want):
    assert nsb.branch_name(step, name) == want


@pytest.mark.parametrize("step", ["", "m1", "M", "M123", "X1", "P1", "M1 ", "feat/M1"])
def test_branch_name_bad_step(step):
    with pytest.raises(ValueError, match="plan.md step"):
        nsb.branch_name(step, "ok")


@pytest.mark.parametrize("name", ["", "-lead", "Upper", "has space", "under_score", "a/b", "x.y"])
def test_branch_name_bad_name(name):
    with pytest.raises(ValueError, match="lower-case"):
        nsb.branch_name("M1", name)


def test_new_work_item_id_is_32_hex_and_unique():
    a, b = nsb.new_work_item_id(), nsb.new_work_item_id()
    assert re.fullmatch(r"[0-9a-f]{32}", a)
    assert a != b


# --- step_id (log #89) --------------------------------------------------------------------

@pytest.mark.parametrize("step,want", [("M1", "M-1"), ("M12", "M-12"), ("M0", "M-0"),
                                       ("P0", "P-0"), ("M99", "M-99")])
def test_step_id_inserts_dash(step, want):
    assert nsb.step_id(step) == want


@pytest.mark.parametrize("step", ["", "m1", "M", "M123", "X1", "P1", "M-1", "M1 ", "phase1#M1"])
def test_step_id_rejects_non_steps(step):
    with pytest.raises(ValueError, match="plan.md step"):
        nsb.step_id(step)


def test_monitor_ref_regex_reads_create_commit_message(repo):
    """The monitor's own REF regex must find the plan and step in the message `create` writes."""
    src = Path(__file__).resolve().parents[2] / "monitor" / "src"
    if not (src / "agentic_dev_monitor" / "adapters" / "plans.py").is_file():
        pytest.skip("monitor/ is empty (private submodule not checked out)")
    sys.path.insert(0, str(src))
    try:
        from agentic_dev_monitor.adapters.plans import REF
    finally:
        sys.path.remove(str(src))
    nsb.create("M1", "config-model", "Configuration and data model", cwd=repo,
               report=lambda *a, **k: 0)
    subject = git(repo, "log", "-1", "--format=%B")
    assert REF.findall(subject) == [("phase1", "M-1")]
    assert REF.findall("Start M1: Configuration and data model (phase1#M1)") == []


# --- create -------------------------------------------------------------------------------

def test_create_end_to_end(repo):
    calls = []
    branch, wi = nsb.create("M1", "config-model", "Configuration and data model", cwd=repo,
                            report=lambda argv, cwd: calls.append((argv, cwd)))
    assert branch == "feat/m1-config-model"
    assert re.fullmatch(r"[0-9a-f]{32}", wi)
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == branch
    # one new commit on top of main, empty, with the trailer
    assert git(repo, "rev-list", "--count", "main..HEAD") == "1"
    assert git(repo, "diff", "--stat", "main", "HEAD") == ""
    body = git(repo, "log", "-1", "--format=%B")
    assert body.splitlines()[0] == "Start M1: Configuration and data model (phase1#M-1)"
    assert body.splitlines()[1] == ""
    assert f"Work-Item: {wi}" in body
    # the wrapper's own lookup finds the id we just wrote
    assert wf_event.work_item_id(repo) == wi
    # reports: created then ended, both chunk-start, for phase1#M-1
    assert calls == [
        (["created", "phase1#M-1", "--role", "chunk-start", "--type", "feature",
          "--source", "plan.md", "--title", "Configuration and data model"], repo),
        (["ended", "phase1#M-1", "--role", "chunk-start", "--agent", "main",
          "--phase", "branching", "--outcome", "done"], repo),
    ]


def test_create_invalid_input_makes_nothing(repo):
    calls = []
    with pytest.raises(ValueError):
        nsb.create("bad", "x", "t", cwd=repo, report=lambda *a, **k: calls.append(a))
    assert calls == []
    assert git(repo, "branch", "--list").split() == ["*", "main"]


def test_create_missing_base_raises(repo):
    with pytest.raises(subprocess.CalledProcessError):
        nsb.create("M1", "x", "t", cwd=repo, base="nonexistent", report=lambda *a, **k: 0)


def test_create_existing_branch_raises(repo):
    nsb.create("M1", "x", "t", cwd=repo, report=lambda *a, **k: 0)
    git(repo, "switch", "-q", "main")
    with pytest.raises(subprocess.CalledProcessError):
        nsb.create("M1", "x", "t", cwd=repo, report=lambda *a, **k: 0)


def test_create_commit_failure_removes_branch_and_restores_head(repo, tmp_path, monkeypatch):
    """Stage 4 gap 4 (log #85): no git identity makes the first commit fail."""
    git(repo, "config", "--unset", "user.email")
    git(repo, "config", "--unset", "user.name")
    home = tmp_path / "home"
    home.mkdir()
    for var in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME",
                "GIT_COMMITTER_EMAIL", "EMAIL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", "/dev/null")
    calls = []
    with pytest.raises(subprocess.CalledProcessError):
        nsb.create("M1", "x", "t", cwd=repo, report=lambda *a, **k: calls.append(a))
    assert calls == []
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert git(repo, "branch", "--list", "feat/m1-x") == ""
    assert git(repo, "branch", "--list").split() == ["*", "main"]


def _no_identity(repo, tmp_path, monkeypatch):
    git(repo, "config", "--unset", "user.email")
    git(repo, "config", "--unset", "user.name")
    home = tmp_path / "home"
    home.mkdir()
    for var in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME",
                "GIT_COMMITTER_EMAIL", "EMAIL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", "/dev/null")


def test_create_commit_failure_from_detached_head_restores_detached_head(repo, tmp_path,
                                                                         monkeypatch):
    """Log #90: a failed first commit leaves a detached HEAD detached at the same commit."""
    git(repo, "commit", "--allow-empty", "-q", "-m", "second")
    git(repo, "switch", "-q", "--detach", "HEAD~1")  # not at main's tip
    start = git(repo, "rev-parse", "HEAD")
    assert start != git(repo, "rev-parse", "main")
    _no_identity(repo, tmp_path, monkeypatch)
    with pytest.raises(subprocess.CalledProcessError):
        nsb.create("M1", "x", "t", cwd=repo, report=lambda *a, **k: None)
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"  # detached
    assert git(repo, "rev-parse", "HEAD") == start
    assert git(repo, "branch", "--list", "feat/m1-x") == ""


def test_create_commit_failure_returns_to_a_third_branch(repo, tmp_path, monkeypatch):
    """Start on `dev` (neither main nor the base): HEAD must go back to `dev`."""
    git(repo, "switch", "-q", "-c", "dev")
    git(repo, "commit", "--allow-empty", "-q", "-m", "dev work")
    dev_sha = git(repo, "rev-parse", "HEAD")
    _no_identity(repo, tmp_path, monkeypatch)
    with pytest.raises(subprocess.CalledProcessError):
        nsb.create("M1", "x", "t", cwd=repo, report=lambda *a, **k: None)
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "dev"
    assert git(repo, "rev-parse", "HEAD") == dev_sha
    assert git(repo, "branch", "--list", "feat/m1-x") == ""


# --- main ---------------------------------------------------------------------------------

def test_main_success_prints_branch_and_id(monkeypatch, capsys):
    seen = {}

    def fake_create(step, name, title, base):
        seen.update(step=step, name=name, title=title, base=base)
        return "feat/m1-x", "f" * 32

    monkeypatch.setattr(nsb, "create", fake_create)
    assert nsb.main(["M1", "x", "Title here"]) == 0
    assert capsys.readouterr().out.strip() == f"feat/m1-x  Work-Item: {'f' * 32}"
    assert seen == {"step": "M1", "name": "x", "title": "Title here", "base": "main"}


def test_main_base_option(monkeypatch):
    seen = {}
    monkeypatch.setattr(nsb, "create", lambda s, n, t, base: seen.update(base=base) or ("b", "w"))
    assert nsb.main(["M1", "x", "T", "--base", "develop"]) == 0
    assert seen["base"] == "develop"


def test_main_value_error_exits_2(capsys):
    assert nsb.main(["nope", "x", "T"]) == 2
    assert "new_step_branch:" in capsys.readouterr().err


def test_main_git_failure_exits_2(monkeypatch, capsys):
    def boom(*a, **k):
        raise subprocess.CalledProcessError(1, "git")
    monkeypatch.setattr(nsb, "create", boom)
    assert nsb.main(["M1", "x", "T"]) == 2
    assert "new_step_branch:" in capsys.readouterr().err
