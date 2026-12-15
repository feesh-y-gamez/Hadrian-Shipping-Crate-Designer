---
name: validate-intent-requirements-spec
description: Check what has been built against intent.md, requirements.md and spec.md. Report anything that goes AGAINST them (conflicts), separately from what is simply not built yet (gaps), update intent-requirements-spec-check-phase1.md, then ask Maxine to approve fixing the conflicts. Run it automatically after every completed step (milestone) of plan.md, and whenever Maxine asks for a compliance check.
---

# Validate intent, requirements and spec

> **Python path:** the commands below use `.venv/Scripts/python` (Windows). On macOS/Linux use `.venv/bin/python` (log #53).

> **Runs in Sonnet** through the subagent `requirements-validator` (`.claude/agents/requirements-validator.md`, `model: sonnet`), started by the main session (Opus) with the Agent tool. Only the editor runs in Opus (log #38). If the agent isn't available in a session, start a `general-purpose` agent with `model: sonnet` and point it at this file.
> Steps 1–6 run in that agent. Step 7 (report and ask Maxine) and step 8 are done by the main session.

Maxine's rule (log #34): **gaps are OK; going against intent, requirements or spec is NOT OK.** This check finds the second kind and stops for her approval before anything is fixed.

## When to run

- **Automatically, after every step of [plan.md](../../../plan.md)** (P0, M0 … M12) is built, before telling Maxine the step is done (CLAUDE.md rule).
- When Maxine asks for a compliance or validation check.

## Steps

Follow the steps in order. Add each one to the on-screen task list and log them in the current build log (CLAUDE.md).

1. **Read the sources.** Read `intent.md`, every P1 and F row of `requirements.md`, and `spec.md` §2–§7. Read `plan.md` to see which steps are built, and the P0 shortcut table.
2. **Read the code.** Read every module under `src/crate_designer/`, `config/crate_config.toml` and the tests. For each requirement row, decide one of:
   - **A. Conflict:** the code does something a doc forbids, computes a defined value differently, hardcodes an assumed value (CFG-01), or differs from the spec's architecture, data model or file manifest **without the spec having been updated**.
   - **B. Declared prototype shortcut** that breaks a "shall" until a named milestone. It must be listed in plan.md's P0 table and flagged on the blueprint's PROTOTYPE banner. If it isn't, it's a conflict (A).
   - **C. Gap:** not built yet, and nothing contradicts the docs.
   - **D. Compliant:** say what proves it (a test, a measurement or a line of code).
3. **Run the measurements.** Run `.venv/Scripts/python scripts/compliance_check.py`. It runs pytest, ruff and the traceability report. It also designs the sample order and measures each crate against the numeric rules (DES-04 foam room, DES-08 openings, DES-11 gross weight, DES-15 baseline and void ratio, DES-17 packed size, CST-06 surcharges, CST-08 exactness, UI-08 time), and scans `design/` and `cost/` for hardcoded numbers. A failing measurement is a conflict (A), unless a declared shortcut explains it (B).
4. **Check the intent's hard constraints** one by one (wood with nails and screws only; always a wooden outer crate; one part per box; foam fills gaps; packaging modeled; nothing hardcoded; meshes never shown; local only). Any breach is a conflict.
5. **Write the report.** Update `intent-requirements-spec-check-phase1.md`:
   - header: date, commit (`git rev-parse --short HEAD`, plus "+ uncommitted changes" if the tree is dirty) and the step just finished;
   - sections A (conflicts, each with rule, what the docs say, what the code does, and the fix), B, C, D, and the measurement table;
   - **Run history** at the end: **append** one row per run (date, step, number of conflicts, outcome). Never delete earlier rows.
6. **Raise questions.** Where a doc is ambiguous or two docs disagree, add a `Q-n` to `Questions for Maxine.md` with a default (CLAUDE.md rule). Don't guess silently.
6b. **Mark the step done in `plan.md`** (Maxine, log #109). The requirements validator owns the done marks; the editor doesn't tick them.
   - **0 conflicts (COMPLIANT):** set the step's heading to ☑ with *(validated in run N, <date>)*, and mark the step's row in the P0 shortcut table "(done)" if it has one. If the editor already ticked it before this rule, keep the ☑ and add the run note.
   - **Conflicts found:** the heading stays or goes back to ☐, with *(run N: conflicts, see check file)*.
   - Change nothing else in `plan.md`. Say in the hand-back what you marked.
7. **Report and ask for approval.** Tell Maxine, briefly:
   - the number of conflicts, and each one in a line;
   - whether any intent hard constraint is broken;
   - the new questions.

   Then **ask her to approve fixing the conflicts** (the next-step question, with buttons "Fix them now" and "Not now"). **Do not fix anything until she approves.** If there are no conflicts, say so and ask nothing.
8. **After an approved fix**, run this skill again and record the second run in the run history.

## Rules

- Only report a conflict you can point to: a doc line and a code line, or a measurement.
- Don't relabel a conflict as a gap to make the report look better. When unsure, call it a conflict and explain.
- If the fix is to change a document rather than the code, that is Maxine's decision: list it as a conflict with "fix: update the spec (needs approval)".
- Keep the report in the project's plain style: short sentences and tables.
