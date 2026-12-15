---
name: test-validator
description: Stage 4 of the editor workflow (CLAUDE.md). Independently review the tests that the test-builder skill wrote for a plan.md step. Read its test report, the current code changes and the tests, check that the tests really cover and prove the new functionality, and report any gaps to Maxine, who decides whether to re-run the test builder or the validator. Runs automatically after the test builder, without waiting for Maxine.
---

# Test validator

> **Python path:** the commands below use `.venv/Scripts/python` (Windows). On macOS/Linux use `.venv/bin/python` (log #53).

> **Runs in Sonnet** through the subagent `test-validator` (`.claude/agents/test-validator.md`, `model: sonnet`), started by the main session (Opus) with the Agent tool. Only the editor runs in Opus (log #38). If the agent isn't available in a session, start a `general-purpose` agent with `model: sonnet` and point it at this file.

Check, **independently**, that the test builder's tests prove the new code works. The validator is a second opinion, so it must not just trust the builder's report.

## Independence

Run the review in the **`test-validator` subagent (Sonnet)**, a fresh context separate from the test builder, so it is not anchored on the builder's reasoning. Give it the brief below, with the step name filled in. Don't give it your own conclusions. Then check what it returns before reporting it: each finding must point to a file and line.

> Brief: "You are the test validator for plan step `<step>` of the Shipping Crate Designer (repo root: this folder). Read CLAUDE.md, `.claude/skills/test-validator/SKILL.md` (follow its Steps 1–6), `plan.md` (the step's requirement IDs), the test report `test-reports/<step>-tests.md`, the diff (`git diff main...HEAD` plus uncommitted changes), and the tests. Return the findings table and verdict described in Step 5. Don't edit code or tests." Steps 1–5 run in the agent; Step 6 (report to Maxine) is done by the main session.

## Steps

Add each step to the on-screen task list, and log them in the current build log (CLAUDE.md).

1. **Read the inputs.** The test report `test-reports/<step>-tests.md`, the diff for the step, the tests it names, and the requirement rows (with their **Verify** lines) for the step's IDs.
2. **Check coverage of the change.** Every new or changed function, branch, route, template and config key in the diff has at least one test that exercises it. Run `.venv/Scripts/python -m pytest --cov=crate_designer --cov-report=term-missing -q` and look at the **missed lines in the changed files**.
3. **Check that each test proves something.** For each test in the report:
   - Does it assert an outcome, rather than just running the code?
   - Is the expected value worked out independently, not taken from the code under test?
   - Would a plausible bug make it fail? Name one, for example an off-by-one, the wrong unit, `>=` instead of `>`, a missing item, or a swapped axis.
   - Does it do what the requirement's **Verify** line says?
   - Does the report's "why" match what the test actually does?
4. **Optional, time-boxed mutation spot-check** (Maxine, log #109). Step 3 (reading each test against the code and the requirement, and naming the bug it would catch) is the main check. Then, a mutation spot-check is allowed only in a scratch copy (production code is never changed), only if all mutations together take no longer than one run of the step's own tests (Maxine's example: 10 functions → 10 tests; if they run in 5 s, the mutation check gets at most 5 s), and it never adds tests to the suite: no test bloat (Maxine, log #109). Time one run of the step's own tests first; that is the budget for all mutations together. Use `git worktree add ../_tv_scratch_<step> HEAD`, copy the uncommitted changes in, change one line per mutation there, run only that module's tests, and remove the worktree afterwards. `git stash` is not allowed. Report the budget, the time used, and each mutation as caught or missed.
5. **Write the validation report** at `test-reports/<step>-test-validation.md`. If the file exists, **add** a new dated section; never delete earlier ones. Contents:
   - **Verdict:** PASS (the tests cover and prove the new functionality) or GAPS FOUND.
   - **Findings table:** # · severity (gap / weak test / wrong claim in the report) · file:line · what's missing or wrong · suggested test.
   - **Coverage:** % per changed module and the missed lines.
6. **Report to Maxine.**
   - **PASS:** say so in a line and go on to the requirements validator stage (the skill `validate-intent-requirements-spec`).
   - **GAPS FOUND:** stop. List the gaps in a few lines, link the report, and **ask Maxine what to do next**: re-run the test builder to fill the gaps (then re-run this validator), re-run only the validator, or accept the gaps and continue.

## Rules

- Don't edit code or tests in this stage. Report only.
- Don't count a test that can't fail.
- Be specific: every finding gives a file, a line and a suggested test.
