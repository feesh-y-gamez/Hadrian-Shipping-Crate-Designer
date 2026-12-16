# Handoff — where we are and what's next (2026-12-15, after log #110)

**Read this first.** Then read [CLAUDE.md](CLAUDE.md). The section below is the current state. The older sections further down (from log #53) are kept for history.

> **Monitor build-out (separate from phase 1):** continuing the agentic-dev-monitor integration on branch `agentic-monitoring`? Read [MONITOR_IMPLEMENTATION_HANDOFF.md](MONITOR_IMPLEMENTATION_HANDOFF.md) instead.

> **Phase 1 M7 to M12 with the monitor (on `agentic-monitoring`, no `main`):** read [PHASE1_MONITORING_HANDOFF.md](PHASE1_MONITORING_HANDOFF.md) first. **Update (log #187, 2026-12-15): phase 1 development is finished.** M1–M12 are built; PRs #13–#18 wait for Maxine to merge into `agentic-monitoring`; everything still open is phase 2 (`phase-2-intent-considerations.md`, and the tab 8 of `presentation/phase-1-part-3-plus-monitor/`).

## Now: M1–M6 built and validated, nothing merged (logs #109–#110, Windows PC)

| Area | State |
|---|---|
| Plan | **8 of 14 plan items built:** P0, M0, M1–M6. M1–M6 are ☑ in plan.md, each validated by the requirements validator (runs 7–12, 0 conflicts). Next is **M7**, the independent checker. |
| Branches | Six stacked local branches, one per step, each merged forward: `feat/m1-config-model` (main tree), then `feat/m2-order-intake` … `feat/m6-cost` (worktrees `../hadrian-m2` … `../hadrian-m6`). **`feat/m6-cost` holds all of M1–M6.** Nothing is pushed (BLOCKERS B-3, B-9). PR #5 (M0/A14) is still open. |
| Tests on `feat/m6-cost` | **279 passed**, 0 skipped, ruff clean, **98 %** line coverage (strength.py 93 %), traceability **85/94**, 0 hardcoded numbers. |
| Sample order | 9 lines, 33 parts, 621.9 kg → **3 crates, 1,069.8 kg, USD 6,210.58**, about 150 ms. All three crates are forklift crates with positioned members, foam blocks (105, 57, 10), strength checks and a fastener schedule; every cost line is shown per crate and in total. |
| Build time | M1–M6 took **1 h 58 min** (23:30–01:28 PT). Table in [log #110](Phase_1_BUILD_LOG.md#entry-110). |
| Halfway analysis | [Log #110](Phase_1_BUILD_LOG.md#entry-110): on plan; no requirements moved to phase 2; 5 candidates in [Q-31](Questions%20for%20Maxine.md#q-31). It is also in the monitor event timeline (item `phase1-halfway-analysis`). |
| Presentation | `presentation/phase-1-part-2/`, "Phase 1 part 2 (½-way point analysis)": the same pages as `presentation/` updated, plus `6_test_plan.html`, a click-through test plan for M1–M6. |
| Open questions | Q-24, Q-25, Q-27 (hold-down room), Q-28 (skid span), Q-29 (strength rules), Q-30 (cent rounding of shown lines), Q-31 (phase 2 candidates). Defaults in use. |
| Blockers | [BLOCKERS.md](BLOCKERS.md) B-1 … B-9. Needs Maxine: push and PRs (B-3, B-9), PR #5 first (B-1); B-7 (speed risk for M8); B-8 (folding the old blueprint tests). |

**Workflow rules added in this run** (CLAUDE.md, agents and skills):
- one test function per code function (Q-26);
- mutation checks only in a scratch copy, within one run of the step's tests (small overruns accepted), and never adding tests;
- never change production code to make a test fail;
- the requirements validator marks the plan.md step ☑;
- test builders give an old → new mapping table for every deleted or reworded test, and traceability must not drop;
- validators write only inside the worktree named in their brief.

**Resume:** in `../hadrian-m6`, run `PYTHONPATH=src ../Hadrian-Shipping-Crate-Designer/.venv/Scripts/python -m pytest -q` (expect 279 passed). Then ask Maxine about pushing (B-9) and start M7 on a new branch from `feat/m6-cost`.

---

# Earlier handoff (2026-12-13, after log #53)

**Read this first** if you are picking up the Shipping Crate Designer project: a new agent, a new session or a new machine. Then read [CLAUDE.md](CLAUDE.md) for the working rules. Everything needed to continue is in this file and the files it links to.

> **Where this came from.** Logs #29–#44 ran in Claude Code on Windows (session `92a707a0`). Logs **#45–#53 ran on Maxine's Mac in the Claude desktop app**, not Claude Code. There the Stop hook did not run, so **`conversation_log/` has nothing for #45–#53**: the build log entries are the record (prompts verbatim, steps, files, response summaries). Work now moves **back to the Windows PC**.

---

## 0. Resume on the Windows PC in 5 minutes

(The same steps, as Maxine saved them, are in [PC-handoff.txt](PC-handoff.txt).)

1. **Get the code.** The Mac commit on `feat/m0-skeleton` must have been pushed first (§2, Git). Then, in PowerShell:
   ```
   cd X:\Development\python\Hadrian-Shipping-Crate-Designer
   git fetch
   git checkout feat/m0-skeleton
   git status          # if it shows local changes from before the move, they are older than GitHub: discard them with  git checkout -- .  (ask first if unsure)
   git pull
   git log --oneline -3   # the top commit is the log #53 commit
   ```
   The old `uncommitted-changes.patch` in Dropbox is **already included** in this commit; don't apply it again.
2. **Rebuild Python** (the venv may be stale; Python ≥ 3.10):
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -e ".[dev]"
   ```
3. **Check:**
   ```
   .venv\Scripts\python -m pytest -q                  # expect 180 passed
   .venv\Scripts\python -m ruff check .               # expect "All checks passed!"
   .venv\Scripts\python scripts\compliance_check.py   # expect "all measurements pass"
   .venv\Scripts\python -m crate_designer             # http://127.0.0.1:8080, click "Design crates"
   ```
4. **Open Claude Code in the project folder** and say: *"Read HANDOFF.md and continue."* Resuming the old session `92a707a0` also works, but it stops at log #44: tell it to read this file first.
5. **Next action: §5.**

---

## 1. The project in one paragraph

Hadrian ships precision metal parts in custom wooden crates. **Shipping Crate Designer** is a local Python web server for one user, the shipping manager, with one button. It loads the order manifest `Sample Parts/parts.json` and its 3D models (GLB). It designs the crates: how many, what goes in each, structure, lifting, bubble wrap + a cardboard box per part, and foam filling every gap. It writes a printable HTML **blueprint** with views, cut list, packing list, assembly steps, cost and weight. Phase 1 = one order; phase 2 = many orders.

**People:** Maxine is the product owner (the user in these sessions). Questions for her go in `Questions for Maxine.md`. Pranav is the shipping manager (the end user).

## 2. Status

| Area | State |
|---|---|
| Intent → requirements → spec → plan | ✅ In sync, including the decisions of logs #46–#53. |
| **M0** skeleton, **P0** prototype | ✅ Built and running. Sample order: **3 crates, 1,058.9 kg, USD 6,071.22** (placeholder prices). All crates lie flat. |
| Tests | **180 pass**, ruff clean, **97 %** line coverage, traceability **79/94** (the 15 left belong to later milestones). |
| Stage 3 test builder | ✅ READY (runs 1 and 2: `test-reports/P0-tests.md`). Fixed 2 P0 bugs (manifest top level not an object; latest-blueprint sort). |
| Stage 4 test validator | ⚠ **GAPS FOUND, minor** (run 2: `test-reports/P0-test-validation.md`): two `>=` boundary cases untested (designer.py:49 and packer.py:77, "height exactly equal to length"). Not yet decided by Maxine. |
| Stage 5 requirements validator | ⚠ **A14 open** (run 5: `intent-requirements-spec-check-phase1.md`). A12 and A13 fixed. |
| Git | Branch **`feat/m0-skeleton`**: `adc22dc` (M0 + P0), `53c3131` (logs #34–#39), then **one commit for logs #40–#53** made on the Mac. Push it and open the PR from the Mac (I had no GitHub push access there). **No PR merged yet.** |
| Code milestones M1–M12 | ⬜ Not started. Each replaces a P0 shortcut (plan.md P0 table). |

## 3. What was done in logs #40–#53, briefly

- **#40–#44** (Windows): prepared the move — Dropbox copy of the chat, `uncommitted-changes.patch`, resume instructions.
- **#45** Moved to the Mac: checked out `feat/m0-skeleton`, applied the patch, converted paths, made a Mac copy of the Claude Code session and `Hadrian_work/setup-mac.sh`. Work continued in the Claude desktop app.
- **#46 A12 fixed:** `max_crate_gross_kg = 0` means no cap (`"none"` kept as an alias).
- **#47 Q-15:** the DES-15(a) baseline uses each box's **lowest-height** orientation; new **DES-05(b)**: a box never stands with its longest side vertical. Shafts lie flat.
- **#48 Q-17:** *"for any rectangluar crate, NEVER ship it on end"* — applies to every box (cubes exempt) **and every crate** (lower than it is long, inside and outside).
- **#49–#50** Logging here is by hand in the build log; Maxine is happy with that.
- **#51** Stages 3–5: 138 new tests; test-validator gaps; requirements validator found **A13** (crate outer height not checked) and raised Q-18, Q-19.
- **#53** (#52 was a status question) Maxine: **Q-18 = (b)** — a crate that would be on end is **lengthened** with foam at both ends; that extra length is exempt from DES-15(a) (`CrateDesign.lengthened_mm`). **Q-19 = keep default, document it** (plan.md P0 "Weight cap" row, blueprint PROTOTYPE note). Removed dead code in the packer. Stages 3–5 re-run: A13 fixed; **A14** and **Q-20, Q-21** raised; two small test gaps. Paths switched back to Windows (`.venv\Scripts`), with the macOS form noted in README and the skills. This handoff. Commit.

## 4. How work is done (CLAUDE.md has the full rules)

**Editor workflow: one plan step = one branch = one PR.**

| Stage | Who (model) | Output |
|---|---|---|
| 1. Pick plan step X, branch `feat/<step>-<name>` from `main` | main session | branch |
| 2. Editor: write the code | main session (**Opus**) | code |
| 3. Test builder | agent `test-builder` (**Sonnet**), skill `.claude/skills/test-builder/` | `test-reports/<step>-tests.md` |
| 4. Test validator | agent `test-validator` (**Sonnet**), independent; coverage + reading each test against the code (mutation spot-check optional: scratch copy only, within the time of one run of the step's tests, no new tests; log #109) | `test-reports/<step>-test-validation.md` |
| 5. Requirements validator | agent `requirements-validator` (**Sonnet**), skill `validate-intent-requirements-spec` | `intent-requirements-spec-check-phase1.md` |
| 6. PR | main session, after asking Maxine | PR |

- Stages 2–5 run straight through. **Any failure stops the work, writes its report, and notifies Maxine.** Nothing is fixed before she says so. After an approved fix, re-run the failed stage and every later one.
- The agents never ask Maxine directly and never edit the logs.
- If the named agents don't appear in the Agent tool, use `general-purpose` with `model: "sonnet"` and point it at the agent file and skill.

**Logging (append only, never delete or rewrite):** one entry per prompt in [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md) (prompt verbatim, steps matching the task list, files changed, response); questions in [Questions for Maxine.md](Questions%20for%20Maxine.md) as Q-n with a default; `conversation_log/` is written by the Stop hook in Claude Code and committed with every commit.

**Next log entry: #80. Next question: Q-24.** (Mac logs #55–#63 come first; the PC entries that clashed were renumbered #64–#70 in log #71, Q-23.)

## 5. What's next, in order

1. ~~Push and open the PR~~ Done: PR #4 merged into `main` (`67dead2`), pulled on Windows (log #64).
2. **A14 fixed on branch `fix/a14-waste-ratio`** (logs #66–#68, Q-22 (a)): DES-15(b) is now *waste beyond padding* ≤ `max_waste_ratio` 0.15 (replaces `max_void_ratio` 0.60; Q-20, Q-21 superseded). Stages 3–5 passed (197 tests; compliance run 6: 0 conflicts). **Next: commit, push, open the PR (ask Maxine first).**
3. **Ask Maxine about the two test gaps** (stage 4 run 2): add tests where the best-fit height is **exactly** equal to the length (designer and packer). Small and safe; approval needed by the workflow. Optional: drop the unused `part_id` argument of `best_grid`.
4. **Start M1** (config and data model, the real versions) on a new branch `feat/m1-config-model` from `main` after the PR merges, through the full workflow: per-key config tests (CFG-02…06); the full spec §3 model (`Orientation`, `Member` with positions, `FoamBlock`, `Fastener`, `SplitOption`, restraints, alternatives; add `lengthened_mm` to spec §3); the remaining §4.1 keys.
5. Then M2 … M12 in plan.md order. Each one replaces a row of the P0 shortcut table.

## 6. Open questions (defaults are in use, so nothing blocks the work)

| Q | Topic | Default |
|---|---|---|
| Q-2…Q-4 | Confirm requirement edits: DES-04 exemption, `material` required, Windows support | as edited |
| Q-5 | How to test PDF printing (BLP-01) | print-CSS check + a manual demo |
| Q-6 | Check intent against the PDF brief? | no |
| Q-7 | The old `maxine_rosa_Builder_part1/` folder | leave it alone |
| Q-8 | Approve action in phase 1? | review only |
| Q-14 | Log numbering continues at #29+ | continue |
| Q-16 | Blocking for inner heavy boxes | all four sides (built) |
| **Q-20** | Void-ratio limit vs lengthening foam | (b) as written; recommendation (a) exempt |
| **Q-21** | Small parts can't meet the void ratio at all | publish anyway; recommendation accept or raise the limit |
| Answered in #46–#53 | Q-15 lowest-height baseline · Q-17 never on end, boxes and crates · Q-18 (b) lengthen · Q-19 keep default, documented | — |

## 7. Where everything is

| File | What it is |
|---|---|
| [intent.md](intent.md) → [requirements.md](requirements.md) → [spec.md](spec.md) | Source documents, each derived from the one before. Keep them in sync. |
| [plan.md](plan.md) | Build plan: the P0 shortcut table, then M0–M12. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Software architecture of the code as built: layers, import rules, UML class, sequence and activity diagrams (Mermaid), built vs planned. Update it when a milestone changes the structure. |
| [presentation/index.html](presentation/index.html) | Status presentation: current state, what is left, how we got here, architecture, agentic workflow (HTML, works offline). |
| [intent-requirements-spec-check-phase1.md](intent-requirements-spec-check-phase1.md) | Compliance report: open conflicts (A14), fixed ones with proof, shortcuts, gaps, measurements, run history (5 runs). |
| `test-reports/P0-tests.md`, `test-reports/P0-test-validation.md` | Stage 3 and 4 reports (two runs each). |
| [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md) / [Planning_Build_LOG.md](Planning_Build_LOG.md) | Curated history: #29 on / #1–#28. **#45–#53 are the only record of the Mac sessions.** |
| [conversation_log/INDEX.md](conversation_log/INDEX.md) | Word-for-word history of the Claude Code sessions (automatic; nothing for #45–#53). |
| [Questions for Maxine.md](Questions%20for%20Maxine.md) | Q-1…Q-21 with status and defaults. |
| [cost-considerations.md](cost-considerations.md), [phase-2-intent-considerations.md](phase-2-intent-considerations.md) | Packaging cost options and the decision; ideas for phase 2. |
| [CLAUDE.md](CLAUDE.md) | Working rules (logging, questions, editor workflow, git). |
| `.claude/settings.json` | Stop hook that writes `conversation_log/` after every turn. |
| `.claude/skills/`, `.claude/agents/` | The three stage skills and their Sonnet agents. |
| `.claude/launch.json` | Starts the app in the built-in browser (`.venv/Scripts/python.exe`, port 8080). |
| `config/crate_config.toml` | The one config file. Every assumed value is here, as placeholders. |
| `src/crate_designer/` | The app (layout as in spec §5). Never-on-end logic: `design/orient.py`, `design/packer.py`, `design/designer.py::_crate`. |
| `tests/` | `test_architecture.py`, `test_prototype_smoke.py`, `unit/` (one file per module + `test_compliance_fixes.py`, `helpers.py`, `conftest.py`). |
| `scripts/` | `compliance_check.py` (measurements, now with a DES-05b column), `trace_report.py`, `export_transcript.py` (log hook), `packaging_costs.py`. |
| `Sample Parts/` | `parts.json` (3 parts, 9 lines, 33 parts, 621.9 kg) + 3 GLBs. |
| `blueprints/`, `logs/`, `reports/`, `.venv/` | Generated; git-ignored. |

## 8. Environment notes

- **Windows PC (primary):** Windows 11, Git Bash or PowerShell, Python 3.10.11, project at `X:\Development\python\Hadrian-Shipping-Crate-Designer`. Use `.venv\Scripts\python`. `gh` 2.106.1 signed in as `feesh-y-gamez` (in Git Bash maybe not on PATH: `"/c/Program Files/GitHub CLI/gh.exe"`). Git warns about LF → CRLF; harmless.
- **Mac (used for #45–#53):** project at `/Users/maxine/Development/Hadrian/Hadrian Shipping Crate Designer`, Homebrew Python 3.12 (macOS's own `python3` is 3.9.6, too old). Use `.venv/bin/python`. `Hadrian_work/setup-mac.sh` rebuilds the venv and installs the Claude Code session copy. `Hadrian_work/*.tgz` are temporary transfer files; they can be deleted.
- Installed in `.venv`: fastapi, uvicorn, pydantic 2, trimesh, numpy, jinja2, pytest, pytest-socket, pytest-cov, ruff.
- **What does not travel between machines:** `.venv/` (rebuild it), Claude's raw transcripts and memory (in the user profile). The committed `conversation_log/` and the build log are the portable history.
