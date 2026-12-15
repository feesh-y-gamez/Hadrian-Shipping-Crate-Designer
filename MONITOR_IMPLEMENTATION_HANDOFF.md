# Monitor implementation — handoff (2026-12-15, after log #123)

**Read this first when you continue the monitor work.** Then read [CLAUDE.md](CLAUDE.md), the plan at
[plans/agentic-monitoring/plan.md](plans/agentic-monitoring/plan.md), and the log at
[Monitor_Implementation_BUILD_LOG.md](Monitor_Implementation_BUILD_LOG.md) (#117–#123).

This work is **separate from phase 1**. Don't touch the phase 1 `plan.md`, and don't log it in `Phase_1_BUILD_LOG.md`
(Maxine, #119–#121). The next log entry is **#124**, in the monitor log. The next question is **Q-39**.

## Where it stands

| Area | State |
|---|---|
| Branch | `agentic-monitoring`, made from `main` `9d035c0`. **Committed and pushed in #123** (planning docs only, no `Work-Item:` trailer: the chunk commit comes later, in S-5). |
| Plan | `plans/agentic-monitoring/plan.md`: **one work item** for the whole plan (Maxine, #118). Nine steps S-1 … S-9, all ☐. Still a **draft for Maxine's review**. Nothing has been built yet. |
| Decided | Q-32: pin the tip of the monitor's GitHub `main` (today `b060c5f`, 13 stages) in a fresh submodule. Q-34: phase 1 `plan.md` is not touched. Q-36: a fresh start, with old monitoring artifacts removed first (S-1). Q-37: config `"path": "."`, so start the monitor from the repo root; tested in #119. |
| Open | **Q-33:** land the plan file in its own small PR first? Default yes. **Q-35:** the main session logs `completed-mark`, the requirements validator logs only `validate`? Default yes. **Q-38:** the briefs test fails, rather than skips, when `monitor/` is empty? Default fail. Q-35 and Q-38 were explained again in plain words in #119. |
| Logs | Monitor entries #117–#121 are in `Monitor_Implementation_BUILD_LOG.md` only. `Phase_1_BUILD_LOG.md` is back to its last commit (#121). |

## Files

Committed and pushed to `agentic-monitoring` in #123:
- `plans/agentic-monitoring/plan.md`
- `Monitor_Implementation_BUILD_LOG.md`
- `MONITOR_IMPLEMENTATION_HANDOFF.md`
- `CLAUDE.md` (the "Build log" rule for the monitor log) and `HANDOFF.md` (a pointer to this file)
- `Questions for Maxine.md` (Q-32–Q-38)
- `conversation_log/`

**Never commit these.** They are the old monitoring artifacts, removed in S-1:
- `monitor/` (a plain clone at local commit `b4a7808`);
- `config/monitor.json` (the old config);
- `MONITOR_WINDOWS_HANDOFF.md`.

Never commit `how_to_read*.txt` either.

**Careful:** `b4a7808`, the Windows console-flash fix, exists **only** in this folder's `monitor/`. It is not on GitHub and
not in `../agentic-dev-monitor` or `../adm-windows`. S-1 saves it as a patch
(`X:/Development/python/monitor-console-flash-fix.patch`) before anything is deleted.

## Next steps

1. Maxine answers Q-33, Q-35 and Q-38, and approves the plan (`plan-review`).
2. If Q-33 is yes: branch `plan/agentic-monitoring` from `main` with only the plan file. Commit, push and open the PR
   after asking. Maxine merges (`plan-land`).
3. S-1. List the old artifacts again and get Maxine's OK. Save the `b4a7808` patch. Stop the old server and sampler,
   then delete `monitor/`, `config/monitor.json`, `MONITOR_WINDOWS_HANDOFF.md` and `~/.agentic-dev-monitor/`. Update
   B-2 in BLOCKERS.md.
4. S-2 … S-9 as written in the plan: the submodule, the config, starting the monitor with `cutover_check`,
   `chunk_start.py`, CLAUDE.md, the briefs, the briefs test, then validate and land.

**After a restart:** the old monitor server and sampler won't be running, so there's nothing to stop in S-1. Their pid
files in `~/.agentic-dev-monitor/` may be stale. `python monitor\bin\stop` copes, or S-1 deletes the folder anyway.

**To resume, say:** *"continue the monitor implementation from MONITOR_IMPLEMENTATION_HANDOFF.md"*.
