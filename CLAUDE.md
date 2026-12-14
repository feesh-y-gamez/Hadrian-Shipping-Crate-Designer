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
For **every** user prompt, append an entry to the **current build log**. During the phase 1 build that is `Phase_1_BUILD_LOG.md`: log everything in this build phase there. `Planning_Build_LOG.md` (formerly `BUILD_LOG.md`, entries #1–#28) is the closed planning history; don't add to it.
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
