"""Stage 1 of the editor workflow: start a plan step's branch as a monitored work item (log #82).

    python scripts/new_step_branch.py M1 config-model "Configuration and data model"

1. creates `feat/<step>-<name>` from `main` (CLAUDE.md, "one plan step = one branch = one PR");
2. makes the branch's first commit (empty) with a new work-item id as the git trailer
   `Work-Item: <32 hex>` (monitor/docs/INTEGRATION.md section 3: the id is made once, here).
   Its message is `Start <step>: <title> (phase1#<step id>)`, e.g. `(phase1#M-1)`: the only
   commit that names the plan step (F-42); the monitor groups the branch under the plan by it.
   If that commit fails, the new branch is removed again;
3. reports `created` and the `chunk-start` stage for `phase1#<step id>` through scripts/wf_event.py.

Step 3 never fails the command: with no monitor checked out, or no server running, the branch is
still made. The commit is local; pushing stays with the workflow's PR stage.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wf_event  # noqa: E402

PLAN = "phase1"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
STEP_RE = re.compile(r"^(P0|M\d{1,2})$")


def new_work_item_id() -> str:
    return os.urandom(16).hex()


def step_id(step: str) -> str:
    """The monitor's id for a plan.md step: `M1` -> `M-1`, `P0` -> `P-0`.

    The monitor only reads `<plan>#<step>` citations whose step has a dash (its STEP_ID,
    `[A-Z][A-Z0-9]*-...`), so `phase1#M1` would be ignored (log #89).
    """
    if not STEP_RE.match(step):
        raise ValueError(f"step must be a plan.md step such as P0 or M1, not {step!r}")
    return f"{step[0]}-{step[1:]}"


def branch_name(step: str, name: str) -> str:
    if not STEP_RE.match(step):
        raise ValueError(f"step must be a plan.md step such as P0 or M1, not {step!r}")
    if not NAME_RE.match(name):
        raise ValueError(f"name must be lower-case letters, digits and dashes, not {name!r}")
    return f"feat/{step.lower()}-{name}"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True)


def create(step: str, name: str, title: str, cwd: Path = wf_event.ROOT,
           base: str = wf_event.LANDED_BRANCH, report=wf_event.main) -> tuple[str, str]:
    """Make the branch and its first commit; return (branch, work-item id)."""
    branch = branch_name(step, name)
    wi = new_work_item_id()
    item = f"{PLAN}#{step_id(step)}"
    previous = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd,
                              capture_output=True, text=True).stdout.strip()
    previous_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd,
                                  capture_output=True, text=True).stdout.strip()
    _git(cwd, "switch", "-c", branch, base)
    try:
        # F-42 (monitor author, log #83): `<plan>#<step>` appears in this commit message only.
        _git(cwd, "commit", "--allow-empty", "-q", "-m",
             f"Start {step}: {title} ({item})\n\nWork-Item: {wi}")
    except subprocess.CalledProcessError:
        # Don't leave a branch without its work-item id (stage 4 gap 4, log #85).
        # Leave the new branch first: git won't delete the branch you stand on. From a branch,
        # go back to it; from a detached HEAD, detach again at the same commit (log #90).
        if previous and previous != "HEAD":
            subprocess.run(["git", "switch", "-q", previous], cwd=cwd, capture_output=True)
        elif previous_sha:
            subprocess.run(["git", "switch", "-q", "--detach", previous_sha], cwd=cwd,
                           capture_output=True)
        subprocess.run(["git", "branch", "-D", branch], cwd=cwd, capture_output=True)
        raise
    report(["created", item, "--role", "chunk-start", "--type", "feature",
            "--source", "plan.md", "--title", title], cwd=cwd)
    report(["ended", item, "--role", "chunk-start", "--agent", "main", "--phase", "branching",
            "--outcome", "done"], cwd=cwd)
    return branch, wi


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", help="the plan.md step, e.g. M1")
    ap.add_argument("name", help="short branch name, e.g. config-model")
    ap.add_argument("title", help="the step's title, e.g. 'Configuration and data model'")
    ap.add_argument("--base", default=wf_event.LANDED_BRANCH)
    a = ap.parse_args(argv)
    try:
        branch, wi = create(a.step, a.name, a.title, base=a.base)
    except (ValueError, subprocess.CalledProcessError) as exc:
        print(f"new_step_branch: {exc}", file=sys.stderr)
        return 2
    print(f"{branch}  Work-Item: {wi}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
