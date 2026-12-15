---
name: test-builder
description: Stage 3 of the editor workflow (CLAUDE.md). After code is written for a plan.md step, write unit tests for the new and changed code, run them, and write a test report that explains, test by test, why each one proves that part of the code works. Runs automatically after the editor stage, without waiting for Maxine. Also use it when Maxine asks to (re)build tests.
---

# Test builder

> **Python path:** the commands below use `.venv/Scripts/python` (Windows). On macOS/Linux use `.venv/bin/python` (log #53).

> **Runs in Sonnet** through the subagent `test-builder` (`.claude/agents/test-builder.md`, `model: sonnet`), started by the main session (Opus) with the Agent tool. Only the editor runs in Opus (log #38). If the agent isn't available in a session, start a `general-purpose` agent with `model: sonnet` and point it at this file.

Build the tests for the code that was just written for a plan step, and **prove** that they test it with a written report.

## Inputs

- The plan step (for example `M3`) and its branch.
- The changes: `git diff --stat main...HEAD` plus the uncommitted changes (`git status`, `git diff`).
- The requirement IDs that the plan step lists in [plan.md](../../../plan.md).

## Steps

Add each step to the on-screen task list, and log them in the current build log (CLAUDE.md).

1. **List what changed.** Every new or changed function, class, route, template and config key in the diff. Note which requirement IDs each one implements (from plan.md, the spec and the code's docstrings).
2. **Design the tests** for each item:
   - the **normal case** (the sample order, or a small order built in code, as in ORD-10);
   - **boundaries** (at, just under and just over each limit: CST-06 style);
   - **failures** (bad input gives the named error and rule);
   - each requirement's **Verify** line in `requirements.md`. The test must do what that line says.
3. **Write the tests** under `tests/unit/` (or `tests/e2e/` for the HTTP flow):
   - one file per module, `test_<module>.py`;
   - **one test function per code function** (Q-26, log #109): the normal, boundary and failure cases of a function go in that one test, parametrized where it helps. No test bloat;
   - tag every test `@pytest.mark.req("ID", ...)`;
   - each test checks **outcomes** (values, errors, files), not that the code merely ran;
   - work out expected values **by hand or independently** (as `_baseline_m3` does), never by calling the code under test;
   - no network, deterministic, fast;
   - new fixtures go in `tests/fixtures/` (made by `scripts/make_fixtures.py` once it exists).
4. **Run them.** `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`, and `.venv/Scripts/python -m pytest --cov=crate_designer --cov-report=term-missing -q` for line coverage of the changed modules. Fix the **tests** until they pass. If a test finds a **bug in the code**, don't hide it: fix the code only if it's clearly a bug in this step's own work, and say so in the report. Otherwise mark it as a failure (below).
5. **Write the test report** at `test-reports/<step>-tests.md` (for example `test-reports/M3-tests.md`). If the file exists, **add** a new dated section; never delete earlier ones. Contents:
   - **Scope:** step, branch, commit, files changed.
   - **Summary:** number of tests, pass/fail, coverage % of each changed module, and the requirement IDs covered.
   - **One row per test:** test name · code under test (`file:function`) · requirement ID · **what it proves and why** (what input, which expected value and how it was worked out, and why a wrong implementation would fail it).
   - **Not covered:** every changed item with no test or only a partial one, and why (for example, needs a later milestone).
   - **Bugs found:** what, where, and whether it was fixed.
6. **Update traceability.** Run `.venv/Scripts/python scripts/trace_report.py`. Write down the count before and after. **It must not drop** (log #109): if a requirement loses its only test, find it and restore the test before handing on.
6b. **Old → new mapping (log #109).** For every existing test you delete, rename or reword, put a table in the report: each old assertion, and the new test and case that now proves it, or "dropped because …". Translate assertions written for removed code to the new code; don't drop them. Don't leave dead tests behind as `pytest.skip`. Delete them and map them. Run the **full** suite, not only your own files: old tests that break are part of your work.
7. **Hand on.** Go straight to the test validator stage (the skill `test-validator`). Don't wait for Maxine. **Stop and notify Maxine** only if a test fails because of the code and it can't be fixed within the step (CLAUDE.md, "When a stage fails").

## Rules

- A test that can't fail is not a test. For each test, the report must say what wrong behaviour would make it fail.
- Don't change requirements, spec or intent to make a test pass.
- Don't weaken or delete an existing test to make the suite pass. If an old test is wrong, say so in the report and ask Maxine.
