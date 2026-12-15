"""The walkthrough's step 6 test (monitor/docs/INTEGRATION.md, "Step 6", log #89).

Every `scripts/wf_event.py ...` command written in backticks in CLAUDE.md and `.claude/agents/*.md`
is filled with fixed values and run through `wf_event.main` against a scratch monitor server (own
ports, data folder and client state). The work item's tree is then read back: each command's
`--role` row must hold that agent's step. A brief that logs a wrong flag would show nothing.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import wf_event  # noqa: E402

MONITOR = ROOT / "monitor"
pytestmark = pytest.mark.skipif(
    not (MONITOR / "bin" / "log_workflow_event.py").is_file(),
    reason="monitor/ is empty (private submodule not checked out)")

TWELVE = ["plan", "plan-review", "plan-land", "chunk-start", "edit", "test", "validate",
          "completed-mark", "land", "pre-push-suite", "push", "docs-scrub"]
ITEM = "phase1#M-1"
CMD_RE = re.compile(r"`(?:python|\.venv/bin/python) scripts/wf_event\.py ([^`]+)`")
FILL = {"<item>": ITEM, "<PASS or FAIL>": "PASS", "<one line>": "all checks passed"}


def brief_files() -> list[Path]:
    return [ROOT / "CLAUDE.md", *sorted((ROOT / ".claude" / "agents").glob("*.md"))]


def extract_commands() -> list[tuple[str, list[str]]]:
    """(file name, argv after wf_event.py) for every command in backticks, placeholders filled."""
    out = []
    for f in brief_files():
        for m in CMD_RE.finditer(f.read_text(encoding="utf-8")):
            text = m.group(1)
            for ph, val in FILL.items():
                text = text.replace(ph, val)
            out.append((f.name, shlex.split(text)))
    return out


def opt(argv: list[str], flag: str) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv else None


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout.strip()


def get_json(url: str):
    with urllib.request.urlopen(url, timeout=5) as r:
        return json.load(r)


@pytest.fixture(scope="module")
def scratch(tmp_path_factory):
    """A scratch server, a temp repo with a work-item branch, and the commands already run."""
    tmp = tmp_path_factory.mktemp("briefs")
    otlp, dash = free_port(), free_port()
    data, state = tmp / "data", tmp / "state"
    data.mkdir()
    state.mkdir()
    cfg = tmp / "config.json"
    cfg.write_text(json.dumps({"bind": "127.0.0.1", "dashboard_port": dash, "otlp_port": otlp,
                               "data_dir": str(data), "repos": []}))
    env = {**os.environ, "PYTHONPATH": str(MONITOR / "src")}
    log = (tmp / "server.log").open("wb")
    server = subprocess.Popen([sys.executable, "-m", "agentic_dev_monitor.server",
                               "--config", str(cfg)], env=env, stdout=log, stderr=log,
                              stdin=subprocess.DEVNULL)
    dash_url = f"http://127.0.0.1:{dash}"
    try:
        deadline = time.time() + 15
        while True:
            try:
                get_json(f"{dash_url}/api/v1/health")
                break
            except OSError:
                if server.poll() is not None or time.time() > deadline:
                    pytest.fail("scratch monitor server did not start: "
                                + (tmp / "server.log").read_text())
                time.sleep(0.2)

        repo = tmp / "repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        git(repo, "config", "user.email", "t@example.com")
        git(repo, "config", "user.name", "T")
        git(repo, "commit", "--allow-empty", "-q", "-m", "base")
        git(repo, "switch", "-q", "-c", "feat/m-1-briefs")
        wi = "ab" * 16
        git(repo, "commit", "--allow-empty", "-q", "-m",
            f"Start M1: briefs (phase1#M-1)\n\nWork-Item: {wi}")

        saved = {k: os.environ.get(k) for k in ("OTEL_EXPORTER_OTLP_ENDPOINT",
                                                "AGENTIC_DEV_MONITOR_STATE")}
        os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = f"http://127.0.0.1:{otlp}"
        os.environ["AGENTIC_DEV_MONITOR_STATE"] = str(state)
        try:
            commands = extract_commands()
            rcs = [wf_event.main(list(argv), cwd=repo) for _, argv in commands]
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        # the server ingests asynchronously; give it a moment, then read the tree
        tree = None
        deadline = time.time() + 10
        while time.time() < deadline:
            tree = get_json(f"{dash_url}/api/v1/traces/{wi}/tree")
            rows = {c["role"]: c for c in tree["root"]["children"]
                    if c["kind"] in ("stage", "reference")}
            if rows.get("validate", {}).get("children"):
                break
            time.sleep(0.3)
        yield {"commands": commands, "rcs": rcs, "tree": tree, "repo": repo, "wi": wi,
               "state": state, "otlp": otlp, "dash_url": dash_url, "tmp": tmp}
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()


def stage_rows(tree) -> dict:
    return {c["role"]: c for c in tree["root"]["children"] if c["kind"] in ("stage", "reference")}


def walk(node):
    yield node
    for c in node.get("children", []):
        yield from walk(c)


# --- extraction ---------------------------------------------------------------------------

@pytest.mark.req("NFR-03")
def test_extracts_every_command_in_the_briefs():
    cmds = extract_commands()
    by_file = {}
    for name, _ in cmds:
        by_file[name] = by_file.get(name, 0) + 1
    # CLAUDE.md: 1 example; test-builder: 2; test-validator: 3; requirements-validator: 3
    assert by_file == {"CLAUDE.md": 1, "test-builder.md": 2, "test-validator.md": 3,
                       "requirements-validator.md": 3}
    for _, argv in cmds:
        assert not any("<" in a or ">" in a for a in argv), argv  # every placeholder filled


# --- scratch server -----------------------------------------------------------------------

@pytest.mark.req("NFR-03")
def test_every_command_exits_zero(scratch):
    assert scratch["rcs"] == [0] * len(scratch["commands"])
    # nothing was held back for a later flush: the scratch server took every event
    spool = scratch["state"] / "spool"
    assert not spool.exists() or not list(spool.glob("*"))


@pytest.mark.req("NFR-03")
def test_every_role_is_one_of_the_twelve(scratch):
    for name, argv in scratch["commands"]:
        assert opt(argv, "--role") in TWELVE, (name, argv)


@pytest.mark.req("NFR-03")
def test_work_item_flags_added_on_work_item_stages_only(scratch):
    repo = scratch["repo"]
    for name, argv in scratch["commands"]:
        built = wf_event.build_args(argv, repo)
        role = opt(argv, "--role")
        if role in wf_event.PLAN_STAGES:
            assert "--work-item" not in built, (name, argv)
        else:
            assert role in wf_event.WORK_ITEM_STAGES
            assert opt(built, "--work-item") == scratch["wi"], (name, argv)
            assert opt(built, "--branch") == "feat/m-1-briefs"
    # the briefs themselves never write the three flags (the wrapper adds them)
    for name, argv in scratch["commands"]:
        assert not {"--work-item", "--repo", "--branch"} & set(argv), (name, argv)


@pytest.mark.req("NFR-03")
def test_tree_has_the_agent_step_under_each_named_stage(scratch):
    rows = stage_rows(scratch["tree"])
    assert list(rows) == TWELVE
    for name, argv in scratch["commands"]:
        role = opt(argv, "--role")
        agent = opt(argv, "--agent") or opt(argv, "--from")
        row = rows[role]
        text = [n.get("label", "") for n in walk(row)]
        assert any(agent in t for t in text), (name, role, agent, text)
        if opt(argv, "--agent") and argv[0] in ("started", "ended"):
            steps = [n for n in walk(row) if n.get("kind") == "span"
                     and agent in n.get("label", "")]
            assert steps, (name, role, agent, text)


@pytest.mark.req("NFR-03")
def test_stage_without_a_brief_stays_empty(scratch):
    """chunk-start and land are not in these briefs' commands: no agent step there."""
    rows = stage_rows(scratch["tree"])
    for role in ("land", "completed-mark"):
        assert not any(n.get("kind") == "span" for n in walk(rows[role])), role


# --- who owns each command (stage 4 gap 1, log #90) --------------------------------------------

# Hard-coded, not read from the commands: file name -> (role, agent). A wrong role in a brief
# (say CLAUDE.md's example logging a `land`) must fail here, not be believed.
OWNERS = {
    "test-builder.md": ("test", "test-builder"),
    "test-validator.md": ("validate", "test-validator"),
    "requirements-validator.md": ("validate", "requirements-validator"),
}


def flag_count(argv: list[str], flag: str) -> int:
    return argv.count(flag)


@pytest.mark.req("NFR-03")
def test_each_command_has_its_owners_role_and_agent():
    for name, argv in extract_commands():
        assert flag_count(argv, "--role") == 1, (name, argv)
        if name == "CLAUDE.md":
            assert argv[0] == "handoff"
            assert opt(argv, "--role") == "edit", argv
            assert flag_count(argv, "--from") == 1 and opt(argv, "--from") == "editor"
            assert flag_count(argv, "--agent") == 0
        else:
            role, agent = OWNERS[name]
            assert opt(argv, "--role") == role, (name, argv)
            assert flag_count(argv, "--agent") == 1, (name, argv)
            assert opt(argv, "--agent") == agent, (name, argv)
            assert flag_count(argv, "--from") == 0


@pytest.mark.req("NFR-03")
def test_each_stage_row_holds_its_owners_agent(scratch):
    rows = stage_rows(scratch["tree"])
    for role, agent in {"test": "test-builder", "validate": "test-validator",
                        "edit": "editor"}.items():
        assert any(agent in n.get("label", "") for n in walk(rows[role])), (role, agent)
    assert any("requirements-validator" in n.get("label", "") for n in walk(rows["validate"]))


# --- the command path, and one command run for real (gap 2) ------------------------------------

@pytest.mark.req("NFR-03")
def test_every_command_starts_with_the_real_script_path():
    assert (ROOT / "scripts" / "wf_event.py").is_file()
    cmds = []
    for f in brief_files():
        cmds += [m.group(0) for m in CMD_RE.finditer(f.read_text(encoding="utf-8"))]
    assert len(cmds) == 9
    for c in cmds:
        assert re.match(r"`(python|\.venv/bin/python) scripts/wf_event\.py ", c), c


@pytest.mark.req("NFR-03")
def test_one_command_run_as_a_real_subprocess_reaches_the_tree(scratch):
    """The test-validator's decision command, run as `python scripts/wf_event.py ...`."""
    name, argv = next((n, a) for n, a in scratch["commands"]
                      if n == "test-validator.md" and a[0] == "decision")
    argv = [("FAIL" if a == "PASS" else "subprocess-marker-why" if a == "all checks passed"
             else a) for a in argv]
    repo = scratch["repo"]
    # a copy of the script in the temp repo, with the monitor next to it, so the script's own
    # root (its branch, its Work-Item trailer) is the temp repo
    (repo / "scripts").mkdir(exist_ok=True)
    (repo / "scripts" / "wf_event.py").write_text(
        (ROOT / "scripts" / "wf_event.py").read_text(encoding="utf-8"), encoding="utf-8")
    if not (repo / "monitor").exists():
        (repo / "monitor").symlink_to(MONITOR, target_is_directory=True)
    env = {**os.environ, "OTEL_EXPORTER_OTLP_ENDPOINT": f"http://127.0.0.1:{scratch['otlp']}",
           "AGENTIC_DEV_MONITOR_STATE": str(scratch["state"])}
    r = subprocess.run([sys.executable, "scripts/wf_event.py", *argv], cwd=repo, env=env,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    deadline = time.time() + 10
    text = ""
    url = f"{scratch['dash_url']}/api/v1/logs?event=workflow.decision&limit=50"
    while time.time() < deadline:
        text = json.dumps(get_json(url))
        if "subprocess-marker-why" in text:
            break
        time.sleep(0.3)
    rows = get_json(url)["rows"]
    mine = [r for r in rows if "subprocess-marker-why" in json.dumps(r)]
    assert len(mine) == 1, text
    assert "FAIL" in json.dumps(mine[0])
    assert "test-validator" in json.dumps(mine[0])


# --- the pinned checkout ------------------------------------------------------------------

@pytest.mark.req("NFR-03")
def test_monitor_checkout_is_the_pinned_commit():
    entry = git(ROOT, "ls-files", "-s", "monitor")
    assert entry.startswith("160000 "), entry
    pinned = entry.split()[1]
    assert git(MONITOR, "rev-parse", "HEAD") == pinned
