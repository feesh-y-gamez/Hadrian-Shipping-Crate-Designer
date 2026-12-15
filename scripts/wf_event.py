"""Report one agentic-workflow event to the local workflow monitor (log #82).

A thin wrapper around `monitor/bin/log_workflow_event.py` (the private agentic-dev-monitor
submodule; see monitor/docs/INTEGRATION.md). It fills in what the monitor needs from git, so a
call from CLAUDE.md, a skill or an agent is one short line:

    python scripts/wf_event.py started  phase1#M-1 --role edit --agent editor --phase editing
    python scripts/wf_event.py ended    phase1#M-1 --role edit --agent editor --phase editing \
        --outcome done
    python scripts/wf_event.py handoff  phase1#M-1 --role edit --from editor --to test-builder \
        --what "M1 code"
    python scripts/wf_event.py decision phase1#M-1 --role validate --agent test-validator \
        --verdict PASS --why "coverage and mutations ok" --source agent
    python scripts/wf_event.py ended    phase1 --role push --agent main --phase landing \
        --outcome done

For a work-item stage (chunk-start, edit, test, validate, completed-mark, land) it adds
`--work-item <id> --repo hadrian --branch <branch>`; the id is the `Work-Item:` trailer of the
branch's first commit of its own (scripts/new_step_branch.py writes it). A plan-level stage
(plan, plan-review, plan-land, pre-push-suite, push, docs-scrub) is sent without them, so it joins
the plan's trace (INTEGRATION.md section 9).

Reporting must never stop the work: when `monitor/` is empty (a public clone, CI) it prints a note
and exits 0, and when the server is not running the logger keeps the event and sends it later.
A wrong call (a work-item stage on a branch with no `Work-Item:` trailer) exits 2 with the reason.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGGER = ROOT / "monitor" / "bin" / "log_workflow_event.py"
REPO_NAME = "hadrian"  # this repository's name in the monitor config (config/monitor.example.json)
LANDED_BRANCH = "main"

WORK_ITEM_STAGES = ("chunk-start", "edit", "test", "validate", "completed-mark", "land")
PLAN_STAGES = ("plan", "plan-review", "plan-land", "pre-push-suite", "push", "docs-scrub")
COMMANDS = ("created", "started", "ended", "handoff", "decision", "flush")


class UsageError(Exception):
    pass


def _git(*args: str, cwd: Path = ROOT) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        raise UsageError(f"git {' '.join(args)} failed: {res.stderr.strip()}")
    return res.stdout.strip()


def current_branch(cwd: Path = ROOT) -> str:
    return _git("rev-parse", "--abbrev-ref", "HEAD", cwd=cwd)


def work_item_id(cwd: Path = ROOT, landed: str = LANDED_BRANCH) -> str | None:
    """The `Work-Item:` trailer of the newest commit on this branch that is not on `landed`."""
    base = landed
    for ref in (landed, f"origin/{landed}"):
        if subprocess.run(["git", "rev-parse", "--verify", "-q", ref], cwd=cwd,
                          capture_output=True).returncode == 0:
            base = ref
            break
    else:
        return None
    fmt = "--format=%(trailers:key=Work-Item,valueonly,separator=%x2C)"
    out = _git("log", f"{base}..HEAD", fmt, cwd=cwd)
    for line in out.splitlines():
        values = [v.strip() for v in line.split(",") if v.strip()]
        if values:
            if len(values) > 1:  # never written by new_step_branch.py (stage 4 gap 2, log #85)
                print(f"wf_event: a commit has {len(values)} Work-Item trailers; using the first",
                      file=sys.stderr)
            return values[0]
    return None


def _role(args: list[str]) -> str | None:
    if "--role" in args:
        i = args.index("--role")
        if i + 1 < len(args):
            return args[i + 1]
    return None


def build_args(argv: list[str], cwd: Path = ROOT) -> list[str]:
    """The logger's arguments for one wrapper call."""
    if not argv or argv[0] not in COMMANDS:
        raise UsageError(f"first argument must be one of {', '.join(COMMANDS)}")
    if argv[0] == "flush":
        return ["flush"]
    if any(a in argv for a in ("--work-item", "--repo", "--branch")):
        raise UsageError("--work-item, --repo and --branch are filled in from git; leave them out")
    role = _role(argv)
    if role is None:
        raise UsageError("--role <stage> is required (one of the twelve monitor stages)")
    if role in PLAN_STAGES:
        return list(argv)
    if role not in WORK_ITEM_STAGES:
        raise UsageError(f"--role {role!r} is not one of the twelve monitor stages")
    wi = work_item_id(cwd)
    if not wi:
        raise UsageError(
            f"--role {role} is a work-item stage, but this branch has no 'Work-Item:' trailer "
            "(create step branches with scripts/new_step_branch.py)"
        )
    return [*argv, "--work-item", wi, "--repo", REPO_NAME, "--branch", current_branch(cwd)]


def main(argv: list[str] | None = None, logger: Path = LOGGER, cwd: Path = ROOT) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = build_args(argv, cwd)
    except UsageError as exc:
        print(f"wf_event: {exc}", file=sys.stderr)
        return 2
    if not logger.is_file():
        print("wf_event: monitor/ is empty (private submodule not checked out); event not sent",
              file=sys.stderr)
        return 0
    return subprocess.run([sys.executable, str(logger), *args], cwd=cwd).returncode


if __name__ == "__main__":
    sys.exit(main())
