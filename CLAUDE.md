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

## The build logs (always, #87, #98)
- **The current build log is `Agentic Workflow Monitoring Log.md`** until phase 1 with monitoring starts (Maxine, #104). **`phase1-continued-with-monitoring-log.md` takes over from the first M1 prompt** (#98): the rest of phase 1, measured by the monitor. Don't add entries to the closed logs.
- Part 1 holds the entries in the build-log format below. Part 2 holds the chat word for word (Maxine's message, Claude's final reply in full, what was run) **only when the session runs where the Stop hook doesn't** (the Claude desktop app, a cloud session); in Claude Code the hook writes `conversation_log/`.
- Closed logs: `Planning_Build_LOG.md` (#1–#28), `Phase_1_BUILD_LOG.md` (#29–#81). `Agentic Workflow Monitoring Log.md` (#81 on, the monitor integration and the PC setup) closes when M1 starts. Numbering continues across them. Append only.

## Build log (always)
For **every** user prompt, append an entry to the **current build log**. Until M1 starts that is `Agentic Workflow Monitoring Log.md`, then `phase1-continued-with-monitoring-log.md` (section above). `Planning_Build_LOG.md` (formerly `BUILD_LOG.md`, entries #1–#28) is the closed planning history; don't add to it.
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
| 4. Test validator | agent `test-validator` (**Sonnet 5.5**, a fresh context for independence), following skill `test-validator` | Read the test report, the current edits and the tests. Check that the tests cover and prove the new functionality, including a mutation spot-check. | `test-reports/<step>-test-validation.md` |
| 5. Requirements validator | agent `requirements-validator` (**Sonnet 5.5**), following skill `validate-intent-requirements-spec` | Check that the implementation complies with intent, requirements and spec. Gaps are OK; going against them is NOT OK (log #34). | `intent-requirements-spec-check-phase1.md` |
| 6. PR | — | Commit (with `conversation_log/`), push, and open the PR, after asking Maxine (see Git rules). | PR |

- **Models (Maxine, log #38):** only the editor (stage 2) runs in **Opus 5.5**, in the main session. Stages 3–5 run in **Sonnet 5.5** as subagents defined in `.claude/agents/` (`model: sonnet`). The main session starts each one with the Agent tool (`subagent_type` = the agent name), reads its hand-back, logs it, and talks to Maxine. The subagents never ask Maxine directly and never edit the logs. If the named agents aren't loaded in a session (they load at session start), use `general-purpose` with `model: "sonnet"` and point it at the skill file.
- **Stages 2 → 3 → 4 → 5 run straight through.** Don't wait for Maxine between them while building a feature.
- **When a stage fails** (tests fail because of the code, the test validator finds gaps, or the requirements validator finds conflicts): **stop, make sure the stage's report is written, and notify Maxine** with a short summary and the options. She decides the next step, for example re-run the test builder and validator, fix the conflicts, or accept and continue. **Don't fix validator findings before she says so.**
- After an approved fix, re-run the stage that failed and every later stage.
- A step is done when stages 3–5 pass, or Maxine has accepted what remains, and the PR is open.
- Log each stage as numbered steps in the current build log (one step per task-list item).

## Workflow monitoring (always, log #82)
Every stage reports to the local **agentic-dev-monitor** (the private submodule `monitor/`; guide: `monitor/docs/INTEGRATION.md`) through `scripts/wf_event.py`. Use `python` on Windows, `.venv/bin/python` elsewhere. Reporting never blocks work: with `monitor/` empty it does nothing, and with the server stopped the event is kept and sent later. If a call exits 2 (wrong use), fix the call, not the work.

- **The plan is `phase1`; a step's item is `phase1#<step id>`, with a dash: `phase1#M-1`, `phase1#M-12`, `phase1#P-0`** (the monitor ignores `phase1#M1`; log #89). The branch keeps the plan.md name (`feat/m1-…`). Work that is not a plan.md step uses a short name after the `#` (e.g. `phase1#monitor-integration`).
- **Monitor version:** `monitor/` is pinned at a commit on purpose (now `eb2b3aa`: Windows support, C8 and C9; #101). Move the pin only when Maxine says so.
- **Stage 1** creates the branch with `python scripts/new_step_branch.py <step> <name> "<title>"`: branch `feat/<step>-<name>` from `main`, first commit with the `Work-Item:` trailer, `created` + `chunk-start` reported.
- Each stage sends `started` when it begins and `ended --outcome done|held|failed|blocked` when it ends, a `handoff` to the next stage, and a `decision` for a verdict (`--source agent`; `--source maxine` with `--quote` when Maxine rules).

| Workflow stage | `--role` | `--agent` | `--phase` |
|---|---|---|---|
| 1. Plan step, branch | `chunk-start` | `main` | `branching` |
| 2. Editor | `edit` | `editor` | `editing` |
| 3. Test builder | `test` | `test-builder` | `test_writing` |
| 4. Test validator | `validate` | `test-validator` | `reviewing` (decision PASS/FAIL) |
| 5. Requirements validator | `validate` | `requirements-validator` | `validating` (decision PASS = COMPLIANT, FAIL = CONFLICTS FOUND) |
| plan.md step marked ☑ | `completed-mark` | `main` | `marking` |
| `scripts/compliance_check.py` before a push | `pre-push-suite` (item `phase1`) | `main` | `test` |
| 6. Push, PR | `push` (item `phase1`) | `main` | `landing` |
| PR merged | `land` | `main` | `landing` (decision LANDED) |
| HANDOFF.md and logs after a push | `docs-scrub` (item `phase1`) | `main` | `docs` |

- **Waiting on Maxine (until the monitor's C9):** waits for a person are meant to be left out of the workflow's times. Until C9 lands, **don't log a `handoff` to Maxine**: today's dashboard would show it as an open wait. When a stage stops for her, log `ended --outcome held` and a `decision --verdict HELD`; when she answers, log her ruling as a `decision --source maxine --quote "<her words>"` and the next stage's `started`.
- **F-42 (until the monitor fixes it):** write `phase1#<step id>` in **one** commit message only, the branch's first commit (`new_step_branch.py` does it). Never write `phase1#…` in any other commit message, PR merge message included.
- **A running stage is not shown** until it ends (the monitor's "in progress" rows come with its C8): an empty row while an agent works is normal.
- **One branch per work item** (Maxine, log #84): every work item gets its own branch from `new_step_branch.py`, so `wf_event.py` always finds that branch's own `Work-Item:` trailer.

Example: `python scripts/wf_event.py handoff phase1#M-1 --role edit --from editor --to test-builder --what "M1 code ready"`.
The main session sends the events for stages 1, 2 and 6 and the plan-level rows; each subagent sends its own `started`, `ended` and `decision`.
Start the monitor (server and sampler, in the background): `python monitor\bin\start --config config\monitor.json`, stop it with `python monitor\bin\stop --config config\monitor.json` (copy `config/monitor.example.json` and set the path; on macOS/Linux `monitor/bin/start --config config/monitor.json`). Windows support since monitor `eb2b3aa` (#101). The dashboard is http://127.0.0.1:8765/.

## Git rules
- Never commit straight to `main`. Ask Maxine before committing, pushing or opening a PR, unless she has already asked for it in this request.
