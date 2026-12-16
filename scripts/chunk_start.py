"""Start a work item's chunk: its branch, its id and the chunk commit (monitor guide, step 5).

    python scripts/chunk_start.py <plan> <step>[,<step>...] <branch> "<title>" [--worktree DIR]
        [--base BRANCH]

- Uses <branch> as it is when it exists (it must be the checked-out branch), else creates it from
  the base branch (`--base`, default `main`) and switches to it.
- Refuses a branch that already has a commit with a `Work-Item:` trailer since the base branch:
  one chunk commit per branch. A step branch cut from another work item's branch (e.g.
  `agentic-monitoring`, log #140) passes that branch as `--base`, so its trailer is not taken.
- Mints the work item's id (16 random bytes, 32 lower-case hex characters) and writes the empty
  chunk commit on top of the branch, citing every step as `<plan>#<step>`, with the `Work-Item:`
  trailer. The commit reuses HEAD's tree, so nothing staged or changed in the working tree goes into
  it.
- Logs the chunk-start stage (`created ... --role chunk-start`) with the monitor's logger. A logging
  failure is reported and never stops the chunk start (CLAUDE.md, "Workflow monitoring").
- Prints the dispatch fields, one per line: PLAN, STEP, WORK_ITEM, REPO, BRANCH.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGGER = Path("monitor") / "bin" / "log_workflow_event.py"
LANDED = "main"
TRAILER = "Work-Item"
CO_AUTHOR = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def git(root: Path, *args: str) -> str:
    """Run git in `root` and return its stripped stdout; raise RuntimeError with git's message on
    failure.
    """
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {proc.stderr.strip()}")
    return proc.stdout.strip()


def mint_id() -> str:
    """A new work-item id: 16 random bytes as 32 lower-case hex characters."""
    return os.urandom(16).hex()


def chunk_message(plan: str, steps: list[str], title: str, work_item: str) -> str:
    """The chunk commit's message: the subject cites the first step, the body cites every step, the
    trailers last.
    """
    cites = ", ".join(f"{plan}#{s}" for s in steps)
    return (
        f"chunk start: {plan}#{steps[0]}, {title}\n\n"
        f"Cites {cites}.\n\n"
        f"{TRAILER}: {work_item}\n"
        f"{CO_AUTHOR}\n"
    )


def existing_trailer(root: Path, branch: str, landed: str = LANDED) -> str | None:
    """The oldest `Work-Item:` trailer of the branch's own commits (not on `landed`), or None."""
    out = git(
        root,
        "log",
        "--reverse",
        f"--format=%(trailers:key={TRAILER},valueonly)",
        f"{landed}..{branch}",
    )
    values = [line.strip() for line in out.splitlines() if line.strip()]
    return values[0] if values else None


def prepare_branch(root: Path, branch: str, landed: str = LANDED) -> None:
    """Switch to a new `branch` made from `landed`, or check that an existing `branch` is the one
    checked out.
    """
    exists = (
        subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
            capture_output=True,
        ).returncode
        == 0
    )
    if not exists:
        git(root, "switch", "-c", branch, landed)
        return
    current = git(root, "branch", "--show-current")
    if current != branch:
        raise RuntimeError(
            f"branch {branch} exists but {current or 'a detached HEAD'} is checked out; "
            f"switch to {branch} first"
        )


def make_chunk_commit(root: Path, branch: str, message: str) -> str:
    """Write the empty chunk commit on top of `branch` and return its sha.

    It reuses HEAD's tree, so nothing staged goes in.
    """
    head = git(root, "rev-parse", f"refs/heads/{branch}")
    tree = git(root, "rev-parse", f"{head}^{{tree}}")
    proc = subprocess.run(
        ["git", "-C", str(root), "commit-tree", tree, "-p", head, "-F", "-"],
        input=message,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git commit-tree: {proc.stderr.strip()}")
    sha = proc.stdout.strip()
    git(root, "update-ref", "-m", "chunk start", f"refs/heads/{branch}", sha, head)
    return sha


def log_chunk_start(
    root: Path,
    plan: str,
    step: str,
    title: str,
    work_item: str,
    repo: str,
    branch: str,
    worktree: Path | None = None,
) -> int:
    """Log the chunk-start stage with the monitor's logger in `root`; return its exit code.

    127 when the logger is missing. `worktree` is the folder the branch is checked out in,
    passed to the logger as `--worktree` when it is not `root`.
    """
    logger = root / LOGGER
    if not logger.is_file():
        print(
            f"chunk_start: {LOGGER} is missing (git submodule update --init); nothing logged",
            file=sys.stderr,
        )
        return 127
    cmd = [
        sys.executable,
        str(LOGGER),
        "created",
        f"{plan}#{step}",
        "--type",
        "todo",
        "--source",
        "main-chat",
        "--title",
        title,
        "--role",
        "chunk-start",
        "--work-item",
        work_item,
        "--repo",
        repo,
        "--branch",
        branch,
    ]
    if worktree is not None:
        cmd += ["--worktree", str(worktree)]
    code = subprocess.run(cmd, cwd=root).returncode
    if code != 0:
        print(f"chunk_start: the logger exited {code}; the chunk commit stands", file=sys.stderr)
    return code


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan")
    ap.add_argument("steps", help="comma-separated step ids, e.g. S-1,S-2")
    ap.add_argument("branch")
    ap.add_argument("title")
    ap.add_argument("--repo", default="hadrian")
    ap.add_argument(
        "--worktree",
        type=Path,
        default=None,
        help="the folder the branch is checked out in (default: this checkout)",
    )
    ap.add_argument(
        "--base",
        default=LANDED,
        help=f"the branch to cut a new branch from and count trailers since (default: {LANDED})",
    )
    args = ap.parse_args(argv)
    work_root = args.worktree.resolve() if args.worktree else root
    steps = [s.strip() for s in args.steps.split(",") if s.strip()]
    if not steps:
        ap.error("give at least one step")
    try:
        prepare_branch(work_root, args.branch, args.base)
        found = existing_trailer(work_root, args.branch, args.base)
        if found:
            raise RuntimeError(
                f"branch {args.branch} already has a chunk commit (Work-Item: {found})"
            )
        work_item = mint_id()
        sha = make_chunk_commit(
            work_root, args.branch, chunk_message(args.plan, steps, args.title, work_item)
        )
    except RuntimeError as err:
        print(f"chunk_start: {err}", file=sys.stderr)
        return 1
    log_chunk_start(
        root,
        args.plan,
        steps[0],
        args.title,
        work_item,
        args.repo,
        args.branch,
        work_root if args.worktree else None,
    )
    print(f"CHUNK_COMMIT={sha}")
    for key, value in (
        ("PLAN", args.plan),
        ("STEP", steps[0]),
        ("WORK_ITEM", work_item),
        ("REPO", args.repo),
        ("BRANCH", args.branch),
    ):
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
