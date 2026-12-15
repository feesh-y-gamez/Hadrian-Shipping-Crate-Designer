# Plan: agentic-monitoring

Add **agentic-dev-monitor** to Hadrian, following the monitor's own guide, "Adding the monitor to your app"
(`monitor/docs/INTEGRATION.md`, steps 1–6). After this plan, every factory stage (CLAUDE.md, "Editor workflow")
logs to the dashboard, each work item gets its own timing tree, and time spent waiting on Maxine shows as a wait,
not as an agent's work.

This is **a separate endeavor from phase 1**. It does not touch the phase 1 `plan.md` or its steps (Maxine, #119).

Written in [log #118](../../Monitor_Implementation_BUILD_LOG.md#entry-118), updated with Maxine's answers in
[log #119](../../Monitor_Implementation_BUILD_LOG.md#entry-119), 2026-12-15.
- Status: **draft, for Maxine's review** (the `plan-review` stage).
- Answered: Q-32, Q-34, Q-36, Q-37.
- Open: Q-33, Q-35, Q-38.

## One work item for the whole plan

Maxine (#118): *"whole plan = 1 workitem not per TODO in this case"*.

- **Plan name:** `agentic-monitoring`. Steps are cited `agentic-monitoring#S-1` … `agentic-monitoring#S-9`.
- **Work-item branch:** `agentic-monitoring` (already made from `main` `9d035c0`, log #117). Its first commit holds the planning docs (#123) and has no trailer.
- **One chunk:** the chunk commit is the branch's first commit with a `Work-Item:` trailer (the monitor reads the oldest commit that carries one). It cites all nine steps and carries the one
  `Work-Item:` trailer. Every step below runs on this one branch and ends in one PR.
- **The plan lands first** (Q-33). This file goes to `main` in its own small PR (`plan/agentic-monitoring`) before
  the chunk starts, for two reasons:
  - the monitor reads plans only from the landed branch (`plans/<plan>/plan.md`, via `git show main:…`), and
    `cutover_check`'s `plans` check needs one plan there;
  - it makes the three plan stages (`plan`, `plan-review`, `plan-land`) real steps on the dashboard.

## A fresh start

Maxine (#119): *"this should be a completely fresh branch, before we start integrating, remove any old monitoring
artifacts that may be present."*

The old monitoring setup is removed first (S-1), and everything after it is built fresh from the monitor's guide.

**The old monitoring artifacts found on this PC, 2026-12-15:**

| Artifact | Where | What it is |
|---|---|---|
| `monitor/` | in this folder, untracked | A plain clone of the monitor at local commit `b4a7808` (branch `fix/windows-no-console-flash`). That commit, the Windows console-flash fix, exists **only here**: it is not on GitHub and not in the other clones. |
| `config/monitor.json` | in this folder, untracked | The old config: absolute path, no `plans_dir`, no `humans`. |
| `MONITOR_WINDOWS_HANDOFF.md` | in this folder, untracked | Notes for the Windows-support task. That work was merged upstream as `eb2b3aa`. |
| A running server and sampler | started from `monitor/`, port 8765 | The old 12-stage monitor. |
| `~/.agentic-dev-monitor/` | the user folder | The old store (`data/`: traces, logs, metrics, `work_items.json`), pid files, logs and the `open/` markers. |
| Mentions in tracked files | `BLOCKERS.md` B-2, `HANDOFF.md`, `pyproject.toml` (`monitor` in ruff's exclude) | B-2 says the monitoring scripts are only on the old branch. |

**Kept on purpose:**
- **The build logs, `conversation_log/` and the presentation pages** that mention the monitor. They are history, and
  the logs are append-only.
- **The old branch `integrate-workflow-monitoring` (logs #80–#108, not merged).** It holds log entries #80–#108, so
  deleting it would delete history. It is not merged, and nothing is copied from it: this plan is written fresh from
  the guide.
- **The clones outside this repo** (`../agentic-dev-monitor`, `../adm-windows`). They are not part of Hadrian; tell
  Maxine they exist.

## The thirteen stages in our workflow

`$LOG` = `monitor/bin/log_workflow_event.py`, run with `python` from the repo root. On Windows that is the venv's
`python`; there is no `python3`.

The dispatch fields are `WORK_ITEM`, `REPO=hadrian`, `BRANCH`, `PLAN`, `STEP` and `AGENT`:
- plan stages use the item `$PLAN` and carry no work-item flags;
- work-item stages use the item `$PLAN#$STEP` and carry `--work-item --repo --branch`.

| # | `--role` | Level | Who in our workflow | When |
|---|---|---|---|---|
| 1 | `plan` | plan | main session (Opus) | writing a plan file |
| 2 | `plan-review` | plan | Maxine reviews; main session logs a `handoff --to maxine`, then her `decision --source maxine --quote` | the plan PR is open |
| 3 | `plan-land` | plan | Maxine merges; main session logs `decision --verdict LANDED` | the plan PR is merged |
| 4 | `chunk-start` | work item | main session, `scripts/chunk_start.py` (S-5) | stage 1 of CLAUDE.md: branch + chunk commit |
| 5 | `edit` | work item | main session (editor, Opus), re-edits too | stage 2 |
| 6 | `test` | work item | `test-builder` subagent | stage 3 |
| 7 | `validate` | work item | `test-validator`, then `requirements-validator` (two agents, one role) | stages 4 and 5 |
| 8 | `completed-mark` | work item | main session, when it checks the step's ☑ (Q-35) | after a COMPLIANT verdict |
| 9 | `docs` | work item | main session: HANDOFF.md, README, BLOCKERS for the chunk | before the PR |
| 10 | `land` | work item | Maxine merges the PR; main session logs `decision --verdict LANDED` with her words | PR merged |
| 11 | `pre-push-suite` | plan | main session: full `pytest` + `scripts/compliance_check.py` | before every push |
| 12 | `push` | plan | main session: push and open the PR (after Maxine's OK) | stage 6 |
| 13 | `docs-scrub` | plan | main session: build log, HANDOFF.md tidy after the push | after the push |

- **Waiting on Maxine.** Every time an agent or the main session stops for Maxine, it first logs
  `handoff --from <agent> --to maxine --what "<the question>"`, using the asking stage's `--role` and work-item flags.
  This covers:
  - a stage failure;
  - an AskUserQuestion;
  - asking before a commit, push or PR.

  Her answer is logged as `decision --source maxine --quote "<her exact words>"`. That closes the wait, so it counts
  as waiting time, not execution time.
- **Verdicts.**
  - Test validator: `PASS` / `FAIL`.
  - Requirements validator: `PASS` for COMPLIANT, `FAIL` for CONFLICTS FOUND.
  - Maxine's rulings: `RULING`.
  - A stage stopped for her: `HELD`.
  - Merges: `LANDED`.

## Steps

- [ ] S-1 "Remove the old monitoring artifacts" — clear the old setup before anything new goes in.
  - Before removing anything, list each item again and get Maxine's OK. Deleting the store loses its data for good.
  - Save the console-flash fix first. Write `b4a7808` as a patch outside the repo
    (`X:/Development/python/monitor-console-flash-fix.patch`), because it exists nowhere else.
  - Stop the old server and sampler with `python monitor\bin\stop`, then check that no monitor process is left.
  - Delete `monitor/`, `config/monitor.json`, `MONITOR_WINDOWS_HANDOFF.md` and `~/.agentic-dev-monitor/` (store,
    spool, `open/` markers, pid files, logs).
  - Update `BLOCKERS.md` B-2 to say this plan replaces it. Leave ruff's `monitor` exclude in `pyproject.toml`: S-2
    needs it.
  - *Verify:* none of those paths exists, nothing answers on 8765 or 4318, and the 279 tests still pass.
- [ ] S-2 "Pin the monitor as a git submodule" — a fresh submodule from the monitor's GitHub `main`.
  - Run `git submodule add https://github.com/rockfish-devs/agentic-dev-monitor.git monitor`. This is a fresh
    clone of upstream `main` (Q-32).
  - Pin the tip of `main` at that moment: today `b060c5f`, which has the 13 stages. Commit `.gitmodules` plus the
    gitlink with the message `Pin agentic-dev-monitor at <sha>`.
  - Move the pin later only when Maxine says so. The console-flash fix comes back only if it reaches the monitor's
    `main`.
  - Ruff and pytest must not touch the submodule. `monitor` is already in ruff's `extend-exclude`, and
    `testpaths = ["tests"]` keeps pytest out.
  - *Verify:* `git ls-tree HEAD monitor` shows `160000 commit <sha>`, and `git -C monitor rev-parse HEAD` is the same
    sha as `origin/main` in the submodule. `ruff check .` and the 279 tests stay green.
- [ ] S-3 "The config file" — one JSON file, `config/monitor.json`, committed, with no machine-specific paths (Q-37).
  - **`repos`:** one entry, `hadrian`:
    - `path`: `"."`. It is read relative to the folder the monitor is started from, so the monitor is always started
      from the repo root. Checked in #119 against a scratch server: `"."` and the full path list the same 7 branches;
    - `landed_branch`: `main`;
    - `work_item_globs`: `["todo/*", "feat/*", "fix/*", "agentic-monitoring"]`. The factory uses `feat/<step>-…`
      (CLAUDE.md), and this plan's branch is named `agentic-monitoring`;
    - `plans_dir`: `plans`.
  - **`agent_name_pattern`:** `hadrian-(?:wt-)?([mp][0-9]{1,2})(?:-|$)`. Group 1 is the agent's short name. Checked
    with the monitor's `agent_label`:
    - the worktree folder `hadrian-m4` gives `m4`;
    - `hadrian-m10` gives `m10`;
    - the main checkout `Hadrian-Shipping-Crate-Designer` gives no agent.
  - **`humans`:** `["maxine"]`.
  - **The rest:** `data_dir` the default `~/.agentic-dev-monitor/data` (empty after S-1, Q-36), `agent_attribution`
    `"claude-code"`, `work_item_since_days` 30. Ports 8765 and 4318 stay the defaults.
  - *Verify:*
    - From the repo root, `PYTHONPATH=monitor/src python -m agentic_dev_monitor.config --check config/monitor.json`
      says the file is OK.
    - The guide's pattern check (`agent_label`) passes on our real names: `hadrian-m2` … `hadrian-m6`, the main
      checkout, and this session's name.
- [ ] S-4 "Start the pinned monitor and check it" — from the repo root.
  - Start it with `python monitor\bin\start --config config\monitor.json`, then wait for `first_poll_at` in
    `GET /api/v1/health`.
  - Run `python -m agentic_dev_monitor.cutover_check --config config\monitor.json --wait-new-event 30`, with
    `PYTHONPATH=monitor/src`. While it waits, send one logger call from a second shell.
  - *Verify:* every check prints `PASS`: health, page, machine sample, plans (needs this plan on `main`), the newest
    work item (needs the chunk commit) and the new event. The exit code is 0. Paste the output into the build log.
- [ ] S-5 "Mint the work item's id at the chunk start" — `scripts/chunk_start.py <plan> <step>[,<step>…] <branch> "<title>"`.
  - Creates the branch from `main`, or uses it as it is when it already exists.
  - Mints the id with `os.urandom(16).hex()`.
  - Writes the empty chunk commit:
    - subject `chunk start: <plan>#<step>, <title>`;
    - body `Cites <plan>#<step> …`;
    - the `Work-Item: <id>` trailer last.
  - Logs `created "<plan>#<first step>" --type todo --source main-chat --title … --role chunk-start` with the three
    work-item flags.
  - Prints `WORK_ITEM`, `REPO` and `BRANCH` for the dispatches.
  - Written fresh from the guide's step 5.
  - *Verify:* its unit test checks four things on a scratch repo:
    - the trailer is 32 lower-case hex characters;
    - every step is cited;
    - the oldest commit on the branch with a trailer is the chunk commit;
    - the logged line is the guide's stage 4 line.
- [ ] S-6 "The orchestrator's document" — a new "Workflow monitoring" section in CLAUDE.md.
  - It covers:
    - the stage table above;
    - the dispatch fields;
    - running `chunk_start.py` in stage 1;
    - putting `WORK_ITEM`, `REPO` and `BRANCH` in every Agent brief;
    - the logger lines the main session runs itself: stages 1–5 and 8–13, the handoffs, the decisions, and the wait
      on Maxine;
    - starting and stopping the monitor from the repo root;
    - the pin rule: move the pin only when Maxine says so.
  - Logging never blocks work: a non-zero exit is reported, and the stage goes on.
  - HANDOFF.md gets a short pointer to the section.
  - *Verify:* every logger line in the section is one the S-8 test runs.
- [ ] S-7 "The agent briefs" — each brief names the **one** stage it owns and holds its logger lines, with the
  dispatch's placeholders.
  - The three agents and their skills:

    | Agent | File | Stage | Its lines |
    |---|---|---|---|
    | `test-builder` | `.claude/agents/test-builder.md` | `test` | `started`, `ended`, `handoff --to test-validator` |
    | `test-validator` | `.claude/agents/test-validator.md` | `validate` | `started`, `ended`, `decision PASS/FAIL`, `handoff --to requirements-validator` |
    | `requirements-validator` | `.claude/agents/requirements-validator.md` | `validate` | `started`, `ended`, `decision PASS/FAIL`, `handoff --to main` |

    The matching skills (`.claude/skills/*/SKILL.md`) get the same lines.
  - A failed stage ends with `--outcome failed` and a `handoff --to maxine`: the main session tells her, as CLAUDE.md
    says. The subagents never ask her themselves.
  - *Verify:* the S-8 test finds each brief's stage row with that agent's step.
- [ ] S-8 "One test for the briefs' logger lines" — `tests/unit/test_monitor_briefs.py`, one test function (Q-26).
  - It takes every `log_workflow_event.py` line from CLAUDE.md, the three agents and the three skills, and fills the
    placeholders with fixed values (a fixed 32-hex id, `hadrian`, `todo/brief-test`, `brief-test`, `S-1`).
  - It starts a **scratch server** with its own config, free ports, temporary `data_dir` and
    `AGENTIC_DEV_MONITOR_STATE`, and runs each line by the path the briefs give.
  - It then reads the work item's tree and the plan's tree back and checks:
    - each stage the briefs name has a row with that agent's step;
    - every `--role` is one of the thirteen (`events.ROLES` at the pin);
    - `--work-item` appears on stages 4–10 only;
    - `monitor/` is checked out at the pinned commit.
  - If the submodule folder is empty, the test fails and names `git submodule update --init` (Q-38).
  - *Verify:* it passes, and it fails when one brief's `--role` is misspelled. That check is done by hand in a
    scratch copy, not added to the suite.
- [ ] S-9 "Validate and land" — run the rest of the factory workflow on this branch.
  - The stages: test-builder (S-5's tests, and S-8 if it isn't written in the edit), test-validator, then the
    requirements validator.
  - The requirements validator checks this plan's steps, checks for no conflict with intent, requirements and spec,
    and marks this plan's boxes ☑. It does not mark anything in the phase 1 `plan.md`.
  - Then the `docs` stage, the `pre-push-suite` and, after Maxine's OK, push and the PR. Maxine merges.
  - This work item logs its own stages as it goes: it is the first tree on the new dashboard.
  - *Verify:* the dashboard shows the plan `agentic-monitoring` with one work item, and its tree has rows for stages
    4–10, each with a step.

## Not in this plan

- Anything in the phase 1 `plan.md` (Maxine, #119).
- Pushing the console-flash fix upstream. S-1 saves it as a patch.
- Deleting the branch `integrate-workflow-monitoring`, the clones outside this repo, or the merged
  `../hadrian-m2` … `../hadrian-m6` worktrees.
