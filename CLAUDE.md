# Shipping Crate Designer — working rules for Claude

## Start here
- Read `HANDOFF.md` first: current status, open questions, next steps. Update it whenever the status changes.

## Source documents
- `intent.md` → `requirements.md` → `spec.md`. Each one is derived from the previous one. Keep them in sync.
- `maxine_rosa_Builder_part1/` is an old snapshot. Don't edit it unless asked.

## Full conversation log (automatic)
- A Stop hook (`.claude/settings.json`) runs `scripts/export_transcript.py` after every turn. It writes `conversation_log/<date>_<session>.md` with every prompt, every response and every tool call and result. Thinking is not included.
- **Cross-session:** each session writes its own file, and `conversation_log/INDEX.md` lists every session in order. Build-log numbering and Q-n numbering continue across sessions and across log files, never restart. **Commit `conversation_log/` with every commit** so the history reaches GitHub and other machines.
- It runs automatically; don't edit those files by hand. If the hook is missing or broken, fix it, or run `python scripts/export_transcript.py <transcript.jsonl>` by hand.

## Build log (always)
For **every** user prompt, append an entry to the **current build log**. During the phase 1 build that is `Phase_1_BUILD_LOG.md`: log everything in this build phase there. **The monitor build-out** (adding agentic-dev-monitor: plan `plans/agentic-monitoring/plan.md`, branch `agentic-monitoring`) is a separate effort and is logged only in `Monitor_Implementation_BUILD_LOG.md` (from #120; Maxine: "keep this logging out of the phase 1 logs"). **Phase 1 from M7 to the end of `plan.md`, built with the monitor on branch `agentic-monitoring`** (no `main` until all of them are done; Maxine, #140), is logged only in `Phase1-with-monitoring-LOG.md` (from #140; #131–#139 copied in). Numbering continues across all logs. `Planning_Build_LOG.md` (formerly `BUILD_LOG.md`, entries #1–#28) is the closed planning history; don't add to it.
- the heading `## #N — <short title> · <date> · ☐` with an anchor `<a id="entry-N"></a>`;
- the **prompt verbatim** as a blockquote;
- the **steps taken**, numbered and concise. Steps, not chat replies. **The steps follow the task list shown on screen**: one numbered step per task-list item, using the same wording, with what was done under it (Maxine's request, log #32);
- the files changed and anything still to do;
- **Response:** a 1–3 line summary of what Claude told the user. The full text is in `conversation_log/`.

Log only prompts sent to Claude, not slash commands. Update the log before the end of the turn.

**Append only (Maxine's rule, log #19).** Never delete or rewrite anything already in `Planning_Build_LOG.md`, `Phase_1_BUILD_LOG.md`, `conversation_log/` or `Questions for Maxine.md`. Add new entries at the end. To correct an earlier entry, add a new entry that says what was wrong; don't edit the old one. (Q-n status lines may be updated when a question is answered, but the original question text stays.)

## Questions for Maxine (always)
- Whenever a question, ambiguity or assumption comes up, add it to `Questions for Maxine.md` as `Q-n`. Give it an anchor `<a id="q-n"></a>`, a status, the log entry it was raised in, and the default being used.
- In that log entry's steps, write **"Wrote question [Q-n](Questions%20for%20Maxine.md#q-n)"**.
- When Maxine answers, set the status to Answered, record the answer, and log the follow-up changes.

## Editor workflow: one plan step = one branch = one PR (always)
Maxine's workflow (log #37). Each step of `plan.md` (P0, M0 … M12) is one unit of work: **its own branch and its own PR**.

| Stage | Who | What | Output |
|---|---|---|---|
| 1. Plan step | — | Pick step X in `plan.md`. Create branch `feat/<step>-<short-name>` from `main`. | branch |
| 2. Editor | Claude Opus 5.5 (this session) | Write the code that implements step X, following the spec. | code changes |
| 3. Test builder | agent `test-builder` (**Sonnet 5.5**), following skill `test-builder` | Write unit tests for the just-written code, run them, and write the report that proves each test validates that code. | `test-reports/<step>-tests.md` |
| 4. Test validator | agent `test-validator` (**Sonnet 5.5**, a fresh context for independence), following skill `test-validator` | Read the test report, the current edits and the tests. Check that the tests cover and prove the new functionality, by reading each test against the code and the requirement's Verify line, plus coverage. Optionally a mutation spot-check is allowed only in a scratch copy (production code is never changed), only if all mutations together take no longer than one run of the step's own tests (Maxine's example: 10 functions → 10 tests; if they run in 5 s, the mutation check gets at most 5 s), and it never adds tests to the suite: no test bloat (Maxine, log #109). **One test function per code function** in the unit tests, cases inside (Q-26). | `test-reports/<step>-test-validation.md` |
| 5. Requirements validator | agent `requirements-validator` (**Sonnet 5.5**), following skill `validate-intent-requirements-spec` | Check that the implementation complies with intent, requirements and spec. Gaps are OK; going against them is NOT OK (log #34). When it finds the step COMPLIANT it **marks the step ☑ in `plan.md`** (Maxine, log #109); the editor doesn't tick it. | `intent-requirements-spec-check-phase1.md`, `plan.md` mark |
| 6. PR | — | Commit (with `conversation_log/`), push, and open the PR, after asking Maxine (see Git rules). | PR |

- **Models (Maxine, log #38):** only the editor (stage 2) runs in **Opus 5.5**, in the main session. Stages 3–5 run in **Sonnet 5.5** as subagents defined in `.claude/agents/` (`model: sonnet`). The main session starts each one with the Agent tool (`subagent_type` = the agent name), reads its hand-back, logs it, and talks to Maxine. The subagents never ask Maxine directly and never edit the logs. If the named agents aren't loaded in a session (they load at session start), use `general-purpose` with `model: "sonnet"` and point it at the skill file.
- **Stages 2 → 3 → 4 → 5 run straight through.** Don't wait for Maxine between them while building a feature.
- **When a stage fails** (tests fail because of the code, the test validator finds gaps, or the requirements validator finds conflicts): **stop, make sure the stage's report is written, and notify Maxine** with a short summary and the options. She decides the next step, for example re-run the test builder and validator, fix the conflicts, or accept and continue. **Don't fix validator findings before she says so.**
- After an approved fix, re-run the stage that failed and every later stage.
- A step is done when stages 3–5 pass, or Maxine has accepted what remains, and the PR is open.
- Log each stage as numbered steps in the current build log (one step per task-list item).

## Git rules
- Never commit straight to `main`. Ask Maxine before committing, pushing or opening a PR, unless she has already asked for it in this request.
