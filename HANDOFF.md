# Handoff — where we are and what's next (2026-12-13, end of session `92a707a0`)

**Read this first** if you are picking up the Shipping Crate Designer project: a new agent, a new session or a new machine. Then read [CLAUDE.md](CLAUDE.md) for the working rules. Everything needed to continue is in this file and the files it links to.

---

## 0. Resume in 5 minutes

1. **Get the code.**
   - Same machine: open `X:\Development\python\Hadrian-Shipping-Crate-Designer`.
   - New machine: `git clone https://github.com/feesh-y-gamez/Hadrian-Shipping-Crate-Designer.git`, then `git checkout feat/m0-skeleton`.
   - **⚠ Only what was pushed is on GitHub.** Check whether `feat/m0-skeleton` on GitHub has the commit "Save work in progress before relocating (log #39)". If not, the work from logs #34–#39 never left the old machine. In that case, re-do it from §3 and §5 below, which describe every change.
2. **Set up Python** (Windows, Git Bash or PowerShell; Python ≥ 3.10):
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -e ".[dev]"
   ```
3. **Check that everything works:**
   ```
   .venv\Scripts\python -m pytest -q                  # expect 29 passed
   .venv\Scripts\python -m ruff check .               # expect "All checks passed!"
   .venv\Scripts\python scripts\compliance_check.py   # expect "all measurements pass"
   .venv\Scripts\python -m crate_designer             # http://127.0.0.1:8080, click "Design crates"
   ```
4. **Open the folder in Claude Code** and say: *"Read HANDOFF.md and continue."* The logging hook (`.claude/settings.json`), the skills (`.claude/skills/`) and the Sonnet agents (`.claude/agents/`) come with the repo.
5. **Next action: §5.**

---

## 1. The project in one paragraph

Hadrian ships precision metal parts in custom wooden crates. **Shipping Crate Designer** is a local Python web server for one user, the shipping manager, with one button. It loads the order manifest `Sample Parts/parts.json` and its 3D models (GLB). It designs the crates: how many, what goes in each, structure, lifting, bubble wrap + a cardboard box per part, and foam filling every gap. It writes a printable HTML **blueprint** with views, cut list, packing list, assembly steps, cost and weight. Phase 1 = one order; phase 2 = many orders.

**People:** Maxine is the product owner (the user in these sessions). Questions for her go in `Questions for Maxine.md`. Pranav is the shipping manager (the end user).

## 2. Status

| Area | State |
|---|---|
| Intent → requirements → spec | ✅ Done and in sync ([intent.md](intent.md), [requirements.md](requirements.md), [spec.md](spec.md)). Packaging decided: bubble wrap + its own box per part, foam fill, wooden blocking above 15 kg, no full compartments. |
| Plan | ✅ [plan.md](plan.md): **P0** (rough prototype) + milestones **M0–M12**, each with files, a done-when check and requirement IDs. |
| **M0** project skeleton | ✅ Built (log #30). |
| **P0** rough end-to-end prototype | ✅ **Running** (log #32). One click designs the sample order: 3 crates, ≈ 978 kg, ≈ USD 5,812 (placeholder prices). Writes a self-contained blueprint to `blueprints/`. |
| Compliance check | 3 runs (logs #34, #36, #37). Conflicts A1–A11 found and fixed. **A12 open, awaiting Maxine's approval** (§5, step 1). |
| Tests | **29 pass**, ruff clean, 87 % line coverage, traceability 44/94 requirement IDs. |
| Workflow tooling | ✅ The editor workflow is in CLAUDE.md. 3 skills, and 3 Sonnet agents for test builder, test validator and requirements validator (logs #36–#38). |
| Git | `main` = PR #3 merged. Branch **`feat/m0-skeleton`** has commit `adc22dc` (M0 + P0 + log split). Logs #34–#39 are committed and pushed on top **only if Maxine approved that at the end of log #39** (check GitHub, §0). **No PR yet** for this branch. |
| Code milestones M1–M12 | ⬜ Not started. Each replaces a P0 shortcut (plan.md P0 table). |

## 3. What was done in the last session (logs #29–#39), briefly

- **#29** The build log was split: `Planning_Build_LOG.md` (#1–#28, closed) and `Phase_1_BUILD_LOG.md` (#29 on). Numbering continues (Q-14).
- **#30** M0: `pyproject.toml`, the package tree from spec §5, a test for the import rules, loopback-only tests (pytest-socket), `scripts/trace_report.py`.
- **#31–#32** Maxine chose "prototype first". P0 built: config + loader, parts.json + GLB intake, wrap + box packed units, a grid packer, simple structure, Decimal cost, Jinja2 blueprint, local store, FastAPI one-button page. Steps in the log now follow the on-screen task list (CLAUDE.md).
- **#33** Committed `adc22dc` on `feat/m0-skeleton`.
- **#34** First compliance check; report [intent-requirements-spec-check-phase1.md](intent-requirements-spec-check-phase1.md). **Maxine's rule: gaps are OK; going against intent, requirements or spec is NOT OK.**
- **#36** Created the skill `validate-intent-requirements-spec` and `scripts/compliance_check.py`. Fixed A1–A9:
  - DES-15(a) baseline enforced;
  - a `[structure]` config section, so nothing is hardcoded;
  - exact costs;
  - fastener mass in the gross weight;
  - the lift rule uses gross weight;
  - blocking on all four sides of heavy boxes;
  - part-ID labels;
  - the manifest appears only after the click;
  - spec updates.

  The fix also caught and fixed a fork-opening problem: skids now run across the crate when needed.
- **#37** Fixed A10 (data-model shortcut declared) and A11 (`orders_dir`, `max_crate_gross_kg` keys). Run 3 found **A12**. Created the skills `test-builder` and `test-validator`, added `pytest-cov`, and wrote the **editor workflow** into CLAUDE.md.
- **#38** Stages 3–5 run in **Sonnet 5.5**: `.claude/agents/test-builder.md`, `test-validator.md`, `requirements-validator.md`. Only the editor runs in Opus 5.5.
- **#39** This handoff.

## 4. How work is done (CLAUDE.md has the full rules)

**Editor workflow: one plan step = one branch = one PR.**

| Stage | Who (model) | Output |
|---|---|---|
| 1. Pick plan step X, branch `feat/<step>-<name>` from `main` | main session | branch |
| 2. Editor: write the code | main session (**Opus 5.5**) | code |
| 3. Test builder | agent `test-builder` (**Sonnet 5.5**), skill `.claude/skills/test-builder/` | `test-reports/<step>-tests.md` (why each test proves the code) |
| 4. Test validator | agent `test-validator` (**Sonnet 5.5**), independent; coverage + mutation spot-check in a scratch worktree | `test-reports/<step>-test-validation.md` |
| 5. Requirements validator | agent `requirements-validator` (**Sonnet 5.5**), skill `validate-intent-requirements-spec` | `intent-requirements-spec-check-phase1.md` |
| 6. PR | main session, after asking Maxine | PR |

- Stages 2–5 run straight through, without waiting for Maxine.
- **Any failure stops the work, writes its report, and notifies Maxine.** Nothing is fixed before she says so.
- The agents never ask Maxine directly and never edit the logs. The main session does both.
- If the named agents don't appear in the Agent tool, use `general-purpose` with `model: "sonnet"` and point it at the skill file.

**Logging (append only, never delete or rewrite):**
- one entry per prompt in [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md): prompt verbatim, then numbered steps that match the task list, then files changed, then the response;
- questions go in [Questions for Maxine.md](Questions%20for%20Maxine.md) as Q-n with a default;
- `conversation_log/` is written automatically and must be committed with every commit.

**Next log entry: #41. Next question: Q-17.**

## 5. What's next, in order

1. **A12: ask Maxine** for approval to fix it, if she hasn't given it.
   - The conflict: spec §7 says `max_crate_gross_kg = 0` means no cap, but the config uses `"none"` and `config.py` (`DesignCfg._none_means_no_cap`) rejects 0.
   - The fix: accept `0` as no cap (keep `"none"` as an alias), put `max_crate_gross_kg = 0` in `config/crate_config.toml`, and update `test_max_crate_gross_none_means_no_cap`.
   - Then re-run stage 5, the `requirements-validator` agent.
2. **Q-15: Maxine's decision** on DES-15(a).
   - Following it exactly makes long single-row crates: brackets 3.6 m × 0.34 m, and shafts **standing on end** in a crate 1.6 m tall and 0.32 m wide.
   - Recommendation: change the baseline to each box's lowest-height orientation, or keep only the void-ratio limit. That changes a requirement, so it needs her OK.
3. **Run stages 3–4 for the work already on `feat/m0-skeleton`.** M0, P0 and the fixes haven't been through the test builder or test validator yet. Start the `test-builder` agent with the step name "P0" (the diff is `main...feat/m0-skeleton` plus uncommitted changes), then `test-validator`. If either fails, stop and report to Maxine.
4. **Open the PR** for `feat/m0-skeleton` → `main` (ask first). The repo has no CI. After that, **merge** when Maxine says so.
5. **Start M1** (config and data model, the real versions) on a new branch `feat/m1-config-model`, through the full workflow:
   - per-key config tests (CFG-02…06);
   - the full spec §3 model (`Orientation`, `Member` with position boxes, `FoamBlock`, `Fastener`, `SplitOption`, restraints, alternatives);
   - the remaining §4.1 keys (strength ratings in the lumber catalog, `ui_time_limit_s`, `lateral_load_factor_g`, `exhaustive_split_max_parts`).
6. Then M2 … M12 in plan.md order. Each one replaces a row of the P0 shortcut table.

## 6. Open questions (defaults are in use, so nothing blocks the work)

| Q | Topic | Default |
|---|---|---|
| Q-2…Q-4 | Confirm requirement edits: DES-04 exemption, `material` required, Windows support | as edited |
| Q-5 | How to test PDF printing (BLP-01) | print-CSS check + a manual demo |
| Q-6 | Check intent against the PDF brief? | no |
| Q-7 | The old `maxine_rosa_Builder_part1/` folder | leave it alone |
| Q-8 | Approve action in phase 1? | review only |
| Q-14 | Log numbering continues at #29+ | continue |
| **Q-15** | DES-15(a) makes long rows and shafts standing on end | follow as written; **decision needed** |
| Q-16 | Blocking for inner heavy boxes | all four sides, as written (built) |

## 7. Where everything is

| File | What it is |
|---|---|
| [intent.md](intent.md) → [requirements.md](requirements.md) → [spec.md](spec.md) | Source documents, each derived from the one before. Keep them in sync. |
| [plan.md](plan.md) | Build plan: the P0 shortcut table, then M0–M12. |
| [intent-requirements-spec-check-phase1.md](intent-requirements-spec-check-phase1.md) | Compliance report: open conflicts, fixed ones with proof, shortcuts, gaps, measurements, run history. |
| [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md) / [Planning_Build_LOG.md](Planning_Build_LOG.md) | Curated history: #29 on / #1–#28. |
| [conversation_log/INDEX.md](conversation_log/INDEX.md) | Word-for-word history of every session (automatic). |
| [Questions for Maxine.md](Questions%20for%20Maxine.md) | Q-1…Q-16 with status and defaults. |
| [cost-considerations.md](cost-considerations.md), [phase-2-intent-considerations.md](phase-2-intent-considerations.md) | Packaging cost options and the decision; ideas for phase 2. |
| [CLAUDE.md](CLAUDE.md) | Working rules (logging, questions, editor workflow, git). |
| `.claude/settings.json` | Stop hook that writes `conversation_log/` after every turn. |
| `.claude/skills/` | `validate-intent-requirements-spec`, `test-builder`, `test-validator`. |
| `.claude/agents/` | `requirements-validator`, `test-builder`, `test-validator` (all `model: sonnet`). |
| `.claude/launch.json` | Starts the app in the built-in browser (`crate-designer`, port 8080). |
| `config/crate_config.toml` | The one config file. Every assumed value is here, as placeholders. |
| `src/crate_designer/` | The app (layout as in spec §5). |
| `tests/` | `test_architecture.py` (import rules, network block), `test_prototype_smoke.py`, `unit/test_compliance_fixes.py`. |
| `scripts/` | `compliance_check.py` (measurements), `trace_report.py`, `export_transcript.py` (log hook), `packaging_costs.py`. |
| `Sample Parts/` | `parts.json` (3 parts, 9 lines, 33 parts, 621.9 kg) + 3 GLBs. |
| `blueprints/`, `logs/`, `reports/`, `.venv/` | Generated; git-ignored. |

## 8. Environment notes

- Windows 11, Git Bash. **Python 3.10.11.** `uv` is not installed.
- Installed in `.venv`: fastapi 0.162, uvicorn 0.54, pydantic 2.14, trimesh 5.2, numpy 2.2, jinja2 3.1, pytest 9.2, pytest-socket 0.8, pytest-cov, ruff 0.17.
- `gh` CLI 2.106.1 is installed and signed in as `feesh-y-gamez`. In Git Bash it may not be on PATH: use `"/c/Program Files/GitHub CLI/gh.exe"`.
- Git warns about LF → CRLF on Windows; that's harmless.
- **What does not travel between machines:** `.venv/` (rebuild it), Claude's raw transcripts and memory (in the user profile). The committed `conversation_log/` is the portable history.
