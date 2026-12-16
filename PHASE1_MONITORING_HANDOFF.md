# Handoff: Phase 1 M7 to M12 with the workflow monitor

Written after log #146, at Maxine's request: *"make a handoff document, i need to relocate. please indicate exactly where we left off"*. The full step-by-step history is in [Phase1-with-monitoring-LOG.md](Phase1-with-monitoring-LOG.md) (#131 on).

## Update after log #187 (2026-12-15): phase 1 development is finished

The tables further down were written at #146 and are kept as history. Where things stand now:

- **Built:** all of `plan.md`, P0 to M12. Run 18 checked the whole build: COMPLIANT. 425 tests, trace 94/94 (strict), e2e about 13 s.
- **PRs waiting for Maxine** (all against `agentic-monitoring`; she merges): #13 M7 → #15 M10 → #14 M9 → #16 M8 → #17 M11 → #18 M12. PR #18 (`feat/m12-e2e`, `../hadrian-m12`) also carries `phase1-requirements-analysis.md` and the phase 2 TODOs.
- **Stopped and moved to phase 2** (Maxine: *"i want to stop implementing at this point"*): Q-47, DES-08 fork openings and DES-18 foam rounding. Its DES-18 one-liner is committed as work in progress on `fix/q47-small-orders` (pushed, no PR). The three DES-08 options are in `phase-2-intent-considerations.md`.
- **Phase 2 list:** `phase-2-intent-considerations.md` (T-01 to T-48) and tab 8 of [presentation/phase-1-part-3-plus-monitor](presentation/phase-1-part-3-plus-monitor/index.html).
- **Test plan:** tab 7 of that presentation, walked against the running app at #187: 57 pass, 3 known phase 2 issues, 3 left for Maxine (9.5 print, 11.5 Safari/Firefox, 12.6 clean machine).
- **Monitor:** the dashboard change (#186) is on the monitor repo's branch `hadrian/dashboard-disk-agents-below-workflow` (`91f2b90`), not its `main`. Hadrian's pin points at it.
- **Merged to `main` (log #188):** PR #18 brought M7–M12 into `agentic-monitoring` (#13, #15, #16, #17 closed as merged with it), and PR #19 merged `agentic-monitoring` into `main` (`19cd30d`).
- **Next log entry:** #189. **Next question:** Q-48.

## The rules for this stretch (Maxine)

- **Everything lands on `agentic-monitoring`. Nothing goes to `main`** until M7 to the end of `plan.md` (M12) is done (#140).
- Each step gets its own branch and worktree, cut from `agentic-monitoring` with `scripts/chunk_start.py --base agentic-monitoring`, and is merged back into `agentic-monitoring`. Each step is then its own row in the monitor.
- Logging goes only in `Phase1-with-monitoring-LOG.md`, from #140 on. **The next entry is #147.** The next question is **Q-45**.
- One test function per code function, with no test sprawl (Q-26; #144: *"i just don't want test sprawl"*). The M7 checker tests are the one exception, kept as they are (Q-41 answered).
- Run as much in parallel as possible (#141). M9's editor ran as an Opus fork of the main session.
- Ask Maxine before committing, pushing or opening a PR. Never merge.

## Exactly where we left off

| Step | Branch / worktree | Stage reached | What's next |
|---|---|---|---|
| **M7** checker | `feat/m7-checker`, `../hadrian-m7`, commit `e774371`, pushed | **All stages done.** [PR #13](https://github.com/feesh-y-gamez/Hadrian-Shipping-Crate-Designer/pull/13) is open and now targets `agentic-monitoring` (MERGEABLE). | Maxine merges #13. |
| **M8** splitter | `feat/m8-splitter`, `../hadrian-m8`, chunk `a1bc4ae`, work item `0322edaf…`. Nothing else committed. | **Stage 3 (test builder): sent back to fold sprawl** (#146). It was stopped for the move and resumed to finish. The `test_split` fold is done. Still to do: move `test_design_order_deterministic_ten_times` into `tests/test_prototype_smoke.py::test_design_is_deterministic`, and correct `test-reports/M8-tests.md`. | Stage 4 test validator, then stage 5 (compliance **run 14**). |
| **M9** blueprint | `feat/m9-blueprint`, `../hadrian-m9`, chunk `ea6c9f5`, work item `cc23ae96…`. Nothing else committed. | Stage 3 done (folded once). **Stage 4 test validator: PASS** (99 % coverage, 11 tests for 11 functions). **Stage 5 requirements validator: running** (compliance **run 15**). | If COMPLIANT: M9 ☑ in plan.md, then ask Maxine to commit, push and open the PR to `agentic-monitoring`. |
| M10 storage, pipeline, logging | not started | — | Needs M7 (the checker is wired into the pipeline). Cut it from `agentic-monitoring` after PR #13 is merged. |
| M11 web, M12 e2e | not started | — | — |

Still running when this was written: the M8 test-builder fold, and the M9 requirements validator. The `monitor_run.py` monitor is in Terminal tab `c1`. After a reboot, restart it with `.\.venv\Scripts\python.exe scripts\monitor_run.py --config config\monitor.json`.

## Uncommitted work (only on this PC until it's committed)

- **Main checkout (`agentic-monitoring`):** `CLAUDE.md` (logging rule), `scripts/chunk_start.py` (`--base`), `Phase1-with-monitoring-LOG.md` (new), `Monitor_Implementation_BUILD_LOG.md`, `Questions for Maxine.md` (Q-40 to Q-44), `test-reports/Q-26-audit.md`, `conversation_log/`, and this file. Never commit `how_to_read*.txt`.
- **`../hadrian-m8`:** all the M8 code (`design/designer.py`, `design/splitter.py`), the tests, 4 adjusted old tests, and `test-reports/M8-tests.md`.
- **`../hadrian-m9`:** all the M9 code (`blueprint/*`), the tests and both reports.

## What M8 and M9 do (so far)

- **M8:** the cost-based splitter.
  - The sample order now goes into **one crate of 33 parts, about 1,011 kg, USD 5,399.98**, against USD 6,210.58 for 3 crates (Q-42).
  - The same design 10 times in parallel processes gives one identical hash.
  - M7's checker passes the M8 design on all 11 rules.
  - 306 tests passed before the fold.
- **M9:** the full blueprint (9 views per crate, packing list, foam list, securing table, assembly steps, split rationale, wood spec, print CSS).
  - It renders M8's one-crate design in 0.13 s, with no external links and no missing labels.
  - Maxine: *"blueprints look grest"*.

## Open questions for Maxine

- **Q-40:** fork openings for a small heavy cube (designer, M4).
- **Q-42:** is one crate of about 1 t acceptable, or should `max_crate_gross_kg` be set?
- **Q-43:** the order of the assembly steps against spec §4.6.
- **Q-44:** cut-list labels written as first–last ranges.
- Q-33, Q-35 and Q-38 (monitor) are still open, with defaults in use.

## Monitor timings so far (from the dashboard)

| Step | Editor | Test builder | Test validator |
|---|---|---|---|
| M7 | 17.7 min | 10.9 min | 5.6 min (requirements validator 4.9 min) |
| M8 | 10.4 min | 24.5 min, plus the fold | — |
| M9 | 11.5 min (Opus fork) | 7.1 min, plus the fold | 14.8 min |

- **Why M8's test builder was slow:** the M8 suite takes about 41 s per run, because the sample design alone takes about 4.4 s. The agent ran it, with coverage, many times (75 tool calls).
- **The send-back folds were not logged as stages,** so the monitor shows them, and the pause for the move, as "waiting". Next time, give a send-back its own `started`/`ended` lines, so the dashboard shows that work as active.

## Still to do in the monitor plan (S-6 to S-9)

S-6 (the CLAUDE.md "Workflow monitoring" section), S-7 (logger lines in the agent briefs; the briefs used in this run are a working draft), S-8 (`tests/unit/test_monitor_briefs.py`), S-9 (validate and land). See [MONITOR_IMPLEMENTATION_HANDOFF.md](MONITOR_IMPLEMENTATION_HANDOFF.md).
