# Compliance check: phase 1 build vs intent, requirements and spec

**Latest run:** 2026-12-15, run 18 (M12 — End-to-end test, README and demo). Commit `b916ec0` (branch `feat/m12-e2e`), + uncommitted changes. Step checked: M12 (stage 5 of the editor workflow), **the complete phase 1 build (M0-M12 combined)**. **COMPLIANT**, 0 conflicts. Earlier runs are kept below (run 15, 15b, 16, 17 collapsed into one line; run 13 and older sections at end).
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows), [spec.md](spec.md).
**How:** the skill [validate-intent-requirements-spec](.claude/skills/validate-intent-requirements-spec/SKILL.md): read the docs and every module, run `scripts/compliance_check.py` (pytest 425 passed, ruff clean, traceability 94/94, 0 hardcoded numbers), check the intent's hard constraints.

Maxine's rule (log #34): **gaps are OK; going against intent, requirements or spec is NOT OK.**

| Group | Meaning | Action |
|---|---|---|
| **A. Conflict** | The code does something the docs forbid, computes a defined value differently, or differs from the spec without the spec being updated. | Fix, after Maxine approves. |
| **B. Declared prototype shortcut** | A P0 simplification listed in plan.md and on the blueprint's PROTOTYPE banner that breaks a "shall" until its milestone. | Fix in the named milestone. |
| **C. Gap** | Not built yet, and nothing contradicts the docs. | Build in the named milestone. |

## Run 18 (M12) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `b916ec0` (branch `feat/m12-e2e`), + uncommitted changes  
**Step checked:** M12 — End-to-end test, README and demo (stage 5 of the editor workflow), **plus the complete phase 1 build (M0-M12 combined)** for the first time  
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows, focus: NFR-02, NFR-04, NFR-08, Appendix B), [spec.md](spec.md) (focus: §6 Testing strategy, reference scenario), [plan.md](plan.md) M12 "Done when".

### Summary (run 18)

- **0 conflicts.** M12 is COMPLIANT. The complete phase 1 build (M0-M12 combined) is COMPLIANT.
- **Context:** M12 adds the end-to-end test (`tests/e2e/test_reference_scenario.py`) that starts a real uvicorn server on loopback and runs the sample order through it (NFR-02, Appendix B); the README (NFR-08); and makes `trace_report.py` fail on any P1 or F requirement without a test (NFR-03, M12 "Done when"). **This is the first validation run where M0-M12 are all combined** in one branch (`feat/m12-e2e` holds M11 with M8 and M9 merged in), so this run checks the whole phase 1 implementation, not only the M12 diff.
- **Intent:** the eight hard constraints are **not broken**. No requirement is contradicted. **Because this branch holds every step, the whole build was checked against intent.md, requirements.md and spec.md**, including interactions only visible with all steps combined (the blueprint with the M8 split, the pipeline running the checker on the M8 design, the page with the M8 numbers).
- **Focus requirements:** NFR-02 (end-to-end test through real HTTP server), NFR-04 (fixtures), NFR-08 (README), NFR-09 (phase 1 part: URLs work in a fresh session), Appendix B (reference scenario: 9 lines, 33 parts, 621.9 kg, within 30 s, every crate passes checker). All verified compliant.
- **Sample order result:** **1 crate** (combined), 1011.3 kg, USD 5,399.98, design time 6636 ms (< 30 s limit). This is the M8 splitter finding the lowest-cost option: the single-crate design costs $5,399.98 vs $6,210.58 for 3 separate crates (M1-M7 result, -$810.60, -13.0%). The combined crate is 1011.3 kg with both oversize and overweight surcharges. **This is correct per SPL-03 (lowest total cost wins).** Q-42 notes this result is acceptable unless `max_crate_gross_kg` is set.
- **Prototype shortcuts:** All closed. M12 notes say "PROTOTYPE_NOTES: list[str] = []" (designer.py line 27), and the prototype smoke test confirms "PROTOTYPE" not in html (test_prototype_smoke.py line 95). No PROTOTYPE banner is shown when the list is empty (Q-45, answered: "keep price placeholders" — no banner once no PROTOTYPE note is left, placeholders stay labelled per CST-09).
- **All measurements pass:** pytest **425 passed** in 84.31s (+40 from run 17: M12 e2e test + trace_report test + 3 updated), ruff clean, traceability **94/94** covered (+8 from run 17: NFR-02, NFR-04, NFR-08, NFR-09, UI-08 tested), 0 hardcoded numbers, sample order **1 crate** / 1011.3 kg / USD 5,399.98 / 6636 ms (UI-08 ≤ 30 s: ok). The 1 crate passes all 11 checker rules (DES-01 to 09, 17, 18).
- **Questions:** No new questions raised. Open questions Q-40, Q-42, Q-44, Q-46 (and others) are defaults in use, not conflicts. Q-42 (sample order now 1 large crate) is noted in run 14 and remains acceptable. Q-45 (answered: no PROTOTYPE banner when empty, placeholders stay) is verified in the M12 smoke test.
- **M12 "Done when" note:** "Maxine has seen a real blueprint" — that demo happens after this check; recorded as pending, not as a conflict (per brief).

### A. Conflicts (run 18)

**None.**

### B. Declared prototype shortcuts (run 18)

**All closed.** B1 (closed in M8: cost-based splitter), B2 (closed in M5: real foam blocks), B3 (closed in M6: cost formula verified), B4 (closed in M7: checker wired in), B5 (closed in M8: weight cap enforced), B6-B9 (closed in M3-M5). `PROTOTYPE_NOTES = []` (designer.py line 27), and the blueprint shows no PROTOTYPE banner when empty (test_prototype_smoke.py line 95, Q-45).

### C. Gaps (run 18)

**None for phase 1.** All P1 and F requirements are built, tested and verified (94/94). Remaining gaps are **phase 2** items: checker's re-checks of DES-10 (strength) and DES-11 (gross weight), per Maxine's ruling (monitor log #133).

### D. Verified compliant (run 18)

| Rule | Evidence |
|---|---|
| NFR-02 (e2e test through real HTTP server) | `tests/e2e/test_reference_scenario.py`: starts a real uvicorn server on a free loopback port (fixture `server` lines 40-60), posts `/api/design`, checks the reference scenario (Appendix B: 9 lines, 33 parts, 621.9 kg, within 30 s), verifies the blueprint is served and saved, and that a fresh client can open it by URL alone (NFR-09 phase 1 part, lines 94-98). Passes in 10.07s. |
| NFR-04 (fixtures) | Synthetic fixtures in `tests/fixtures/` and `scripts/make_fixtures.py` (created in M2, used throughout): long, heavy, tiny, cube, wrong-scale, no-list, bad fields, `../` path, `<script>` name. All are tested in the M2-M12 tests. |
| NFR-08 (README) | `README.md` (60 lines, written in M12): setup, start, test, check, config, blueprint location, project documents, folder layout. Covers every "Done when" item from plan.md M12. |
| NFR-09 (phase 1 part: URLs) | `test_reference_scenario.py` lines 94-98: a fresh httpx.Client with no shared state opens the blueprint URL and `/api/orders/current` and gets the same blueprint. The `/orders/<id>` route is phase 2 (Q-46). |
| UI-08 (30 s limit) | M12 e2e test line 77: `assert elapsed < settings.runtime.ui_time_limit_s`. Actual: 6636 ms (compliance_check.py), 10.07s (e2e test including server start). Both < 30 s. |
| Appendix B (reference scenario) | M12 e2e test lines 79-98: 9 lines, 33 parts, 621.9 kg verified line by line. Every part has a packed size. Blueprint is served and saved. compliance_check.py: 1 crate, 1011.3 kg, USD 5,399.98. checker passes all 11 rules. |
| trace_report.py now fails on gaps | M12 changes: `scripts/trace_report.py` line 7 docstring says "exit 1 if a 'Test:' requirement has no test (M12)"; `main()` line 98 returns 1 if gaps and not `--no-fail`. `tests/unit/test_trace_report.py` (new in M12, 101 lines, NFR-03) proves exit codes for gaps, --no-fail, no gaps, and unknown tags. Exit code 0 for 94/94 covered confirms all requirements have tests. |
| Phase 1 complete | All P1 and F requirements (94 total) are built, tested and verified. pytest 425 passed, ruff clean, traceability 94/94 covered, 0 hardcoded numbers. |
| Sample order (whole phase 1) | 1 crate (combined), 1011.3 kg, USD 5,399.98, 6636 ms. Lowest cost per SPL-03. Interior 2019 × 1614 × 1005 mm, 3.275 m³, baseline 4.182 m³ (DES-15a: interior ≤ baseline ✓), waste beyond padding 0.10 (DES-15b: ≤ 0.15 ✓), void incl. padding 0.49 (info only), foam room 25.0 mm (DES-04: ≥ 25 ✓), forklift lift with 704 mm opening (DES-08 ✓), oversize + overweight surcharges (CST-06 ✓), not on end (DES-05b ✓), 172 members from catalog (DES-01 ✓), 131 strength checks pass (DES-10 ✓), 1029 fasteners (DES-02 ✓), restraints yes (DES-07 ✓), cut lists match volumes (BLP-06 ✓), 196 foam blocks close all faces (DES-07/18 ✓). |
| Intent hard constraints (all 8, checked on the whole phase 1 build) | (1) **Wood structure and basic fasteners only** (nails, screws): DES-01, DES-02 verified. (2) **Always a wooden outer crate:** every design returns `CrateDesign` with lumber cut list and members. (3) **One part per box:** DES-17 verified. (4) **Foam fills gaps:** DES-18 verified. (5) **Packaging modeled:** DES-17 (wrap + box), DES-18 (foam blocks), CST-11 (packaging cost) verified. (6) **Nothing hardcoded:** 0 hardcoded numbers found (compliance_check.py). (7) **Meshes never shown:** UI-04 verified, blueprint/svg_views.py draws only box outlines. (8) **Local only:** DEP-03 verified (no outbound network calls), DEP-02 (loopback only), e2e test uses 127.0.0.1. |
| Everything in runs 13-17 | Still passes (425 tests green, +40 from run 17). |

### Measurements (run 18, whole phase 1)

pytest 425 passed in 84.31s, ruff clean, traceability 94/94 covered, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, **1 crate**, 1011.3 kg, USD 5,399.98, design time 6636 ms. Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ 0.15, DES-15b) | Void incl. padding (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) | Not on end (DES-05b) | Members (DES-01) | Strength checks pass (DES-10) | Fasteners (DES-02) | Restraints (DES-07) | Cut lists = volumes (BLP-06) | Foam blocks, faces closed (DES-07/18) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 × Machined steel bracket (PART-001), 7 × Long steel shaft (PART-002), 13 × Irregular aluminum housing (PART-003) | 2019 × 1614 × 1005 | 3.275 | 4.182 | 0.10 | 0.49 | 25.0 | forklift | 704 | 1011.3 (+0.08) | oversize, overweight | yes | yes | 172 | 131 | 1029 | yes | yes | 196 |

**Notable change from earlier runs:** The sample order now designs as **1 combined crate** instead of 3 separate crates (M1-M7 result). This is the M8 splitter finding the lowest-cost option (SPL-03): USD 5,399.98 for 1 crate vs USD 6,210.58 for 3 crates (-$810.60, -13.0%). Gross weight 1011.3 kg (was 1069.8 kg across 3 crates, -58.5 kg, -5.5%). Both surcharges apply (oversize + overweight). This result is noted in Q-42 as acceptable unless `max_crate_gross_kg` is set.

---

## Run 17 (M11) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `23eef31` (branch `feat/m11-web`), + uncommitted changes  
**Step:** M11 — Web app. **COMPLIANT**, 0 conflicts. (Full section collapsed; see M11 test reports.)

---

## Run 16 (M10), Run 15b (M9 re-run), Run 15 (M9) — 2026-12-15

**Run 16 (M10):** `5c97330`, **COMPLIANT**, 0 conflicts. Storage, pipeline and logging.  
**Run 15b (M9 re-run):** `9b17d4a`, **COMPLIANT**, 0 conflicts. Blueprint re-run after M8/M9 conflict resolved.  
**Run 15 (M9):** `6303d99`, **COMPLIANT**, 0 conflicts. Blueprint.  
(Full sections collapsed; see M9, M10 test reports.)

---

## Run 16 (M10) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `5c97330` (branch `feat/m10-pipeline`), + uncommitted changes  
**Step checked:** M10 — Storage, pipeline and logging (stage 5 of the editor workflow)  
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows, focus: BLP-13, BLP-14, BLP-15, NFR-05, DES-12, DES-16), [spec.md](spec.md) (focus: §2.3 run flow, §4.7 storage, §4.9 logging), [plan.md](plan.md) M10 "Done when".

### Summary (run 16)

- **0 conflicts.** M10 is COMPLIANT.
- **Context:** M10 adds structured JSON-lines logging (NFR-05, spec §4.9), integrates the M7 checker into the pipeline so check failures prevent rendering or storing (DES-12, DES-16), and tracks geometry loading time (NFR-05). The storage layer (BLP-13, BLP-14, BLP-15) was already implemented and tested in earlier milestones.
- **Intent:** the eight hard constraints are **not broken**. No requirement is contradicted.
- **Focus requirements:** 
  - **NFR-05 (logging):** JSON lines to `log_dir/crate_designer.log` and console. Each run logs `run_start` (after manifest read, so it carries order_id), one `step` per stage (intake, geometry, split, check, render, store) with `duration_ms`, then `run_end` or `run_failed`. Every line carries `order_id` (None if intake fails before manifest is read). Verified compliant. The geometry step is the GLB reading time within intake, explicitly listed in spec §4.9.
  - **BLP-13, BLP-14, BLP-15 (storage):** Blueprint written through storage interface to `blueprint_dir/<order-id>_<timestamp>.html` and `.design.json`, never overwrites, in-memory implementation for tests. Verified compliant (implemented in earlier milestones, 100% coverage).
  - **DES-12 (checker wired):** The independent checker runs on every design. If any rule fails, the run stops with `CheckFailed` and nothing is rendered or stored (spec §2.3). Verified compliant: `pipeline.py` lines 84-96.
  - **DES-16 (failure with rule):** Part that can't be packed fails with rule named. Already implemented in earlier milestones, verified in M10 tests.
- **Spec §2.3 run flow:** intake → design → check → render → store; check runs after design and before render/store; nothing is published if check fails. Verified compliant.
- **Spec §4.9 logging:** 6 steps (intake, geometry, split, check, render, store), each with duration_ms. `run_start` logged after manifest read (so order_id can be included, per brief's judgment). Intake failure logs `run_failed` with `order_id: null`. Verified compliant.
- **Web layer (brief note):** `CheckFailed` reaches the web layer as HTTP 422 (domain error). Verified compliant: `app.py` lines 28-30, `CheckFailed` inherits from `CrateDesignerError`.
- **Prototype shortcuts:** B1 (one crate per part ID, M8), B3 (`alternatives[]` empty until M8), B5 (weight cap not enforced, M8) remain. **B4 closed in M7** (checker wired, confirmed in M10).
- **All measurements pass:** pytest 385 passed (+6 from run 13: M10 tests), ruff clean, traceability 86/94 (+1: NFR-05), 0 hardcoded numbers, sample order 3 crates / 1069.8 kg / USD 6,210.58 / 214 ms (UI-08 ≤ 30 s: ok). All 3 sample crates pass all 11 checker rules. M10 tests: 100% coverage of `logging_setup.py` (32 lines), `pipeline.py` (64 lines), `storage/` (75 lines).
- **Questions:** No new questions raised.

### A. Conflicts (run 16)

**None.**

### B. Declared prototype shortcuts (run 16)

B1, B3, B5 as in run 13. B4 closed in M7 (and confirmed in M10):

- B1 (Structure): one crate per part ID (M8 replaces with the cost-based splitter).
- B2 (closed in M5): real foam blocks F1…Fn.
- B3 (Cost, closed in M6): cost formula verified; **alternatives empty until M8**.
- **B4 (Checker, closed in M7, confirmed in M10):** independent checker wired in, re-checks the phase 1 rules (DES-01 to 09, 17, 18).
- B5 (Weight cap): a positive `max_crate_gross_kg` is loaded but not enforced (M8 enforces, Q-19).
- B6-B9 (closed in M3-M5): members/fasteners/restraints filled, foam blocks filled, tiers.

### C. Gaps (run 16)

As in run 13. M10 closed:
- NFR-05 (logging): `logging_setup.py` (JSON formatter, setup_logging, event), `pipeline.py` (run logs steps with timings, run_start/run_end/run_failed with order_id).
- BLP-13, BLP-14 (storage, never overwrite): already implemented in earlier milestones, verified in M10.
- DES-12 (checker wired into pipeline): `pipeline.py` lines 84-96, check runs before render/store, nothing published if check fails.

Remaining gaps (M8-M12):
- DES-13, DES-14 (designer, splitter determinism end-to-end), DES-16 (M8)
- SPL (splitter, M8)
- BLP (blueprint, M9)
- Web improvements, e2e test (M11-M12)
- **Phase 2:** checker's re-checks of DES-10 (strength) and DES-11 (gross weight), per Maxine's ruling (monitor log #133).

### D. Verified compliant (run 16)

| Rule | Evidence |
|---|---|
| NFR-05 (logging) | `logging_setup.py`: `JsonFormatter` formats records as JSON with ts (UTC ISO 8601), level, event, fields; `setup_logging` creates log_dir, adds file and console handlers, replaces on re-call; `event` logs with fields. `pipeline.py`: logs run_start (after manifest read, order_id included), 6 steps (intake, geometry, split, check, render, store) each with duration_ms, then run_end or run_failed. Every line carries order_id (None if intake fails early). M10 tests prove all cases. |
| BLP-13, BLP-14, BLP-15 (storage) | `storage/local.py`: writes `<order-id>_<timestamp>.html` and `.design.json` to blueprint_dir, never overwrites (appends -2, -3 on collision), temp file + rename. `storage/memory.py`: in-memory for tests. `storage/base.py`: protocol with save, latest, open, writable. M10 tests: 100% coverage, 9 storage tests pass. |
| DES-12 (checker wired) | `pipeline.py` lines 84-96: check runs after split, before render/store; if not passed, raises CheckFailed and nothing is rendered or stored. M10 test `test_run` case 2: check failure → run_failed logged, store.files is empty. |
| DES-16 (failure with rule) | Already implemented in earlier milestones. `pipeline.py` logs run_failed with code, rule, part_id. M10 test `test_run` cases 3-4: intake/design errors log with rule/part_id. |
| Spec §2.3 (run flow) | `pipeline.py`: intake (lines 63-71) → design/split (73-82) → check (84-96) → render (98-100) → store (102-104). Check comes after design, before render/store. If check fails, nothing rendered/stored. |
| Spec §4.9 (logging steps) | 6 steps logged: intake (line 70), geometry (71), split (75-82), check (84-94), render (100), store (104). Each has duration_ms. run_start (68) logs after manifest read (order_id included). run_end (131) or run_failed (106-130, with step, code, rule, part_id). |
| Web layer (HTTP 422) | `app.py` lines 28-30: CrateDesignerError → 422. `errors.py` lines 46-47: CheckFailed inherits from CrateDesignerError. `routes.py` line 83: pipeline.run raises CheckFailed, caught by exception handler. |
| Intent hard constraints | Not broken. M10 touches only logging, pipeline orchestration, and storage. |
| Everything in run 13 | Still passes (385 tests green, +6 from run 13). |

### Measurements (run 16)

pytest 385 passed (+6 from run 13), ruff clean, traceability 86/94 (+1: NFR-05), 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1069.8 kg, USD 6,210.58, design time 214 ms. Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ | Waste (≤ 0.15) | Void | Foam room (≥ 25) | Lift | Opening | Gross kg (Δ) | Surcharges | Cost | Not on end | Members | Strength | Fasteners | Restraints | Cut lists | Foam blocks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 2215 × 717 × 355 | 0.564 | 0.573 | 0.01 | 0.33 | 25.0 | forklift | 256 | 415.6 (-0.02) | oversize, overweight | yes | yes | 105 | 74 | 556 | yes | yes | 105 |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 369.7 (+0.00) | overweight | yes | yes | 83 | 51 | 584 | yes | yes | 57 |
| 3 — 13 housings | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 284.4 (-0.02) | overweight | yes | yes | 67 | 35 | 396 | yes | yes | 10 |

All measurements pass. The checker correctly verifies the sample order. M10 logging and pipeline integration work correctly.

---

## Run 13 (M7) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `5246fad` (branch `feat/m7-checker`, M7 worktree)  
**Step checked:** M7 — Independent checker (stage 5 of the editor workflow)  
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows, focus: DES-12 and re-checks of DES-01…09, DES-17, DES-18), [spec.md](spec.md) (focus: §2.2 architecture, §4.5 Checker), [plan.md](plan.md) M7 "Done when" and updated doc edits recording Maxine's phase 2 ruling (monitor log #133).

### Summary (run 13)

- **0 conflicts.** M7 is COMPLIANT.
- **Context (Maxine's ruling, monitor log #133):** "I'll let you finish this, but push off strength and weight until phase 2 ok ?" In phase 1 the independent checker re-checks **DES-01 to DES-09, DES-17 and DES-18**. The checker's own re-checks of **DES-10 (strength)** and **DES-11 (gross weight)** move to phase 2; in phase 1 the designer's own strength checks and weight stand alone.
- **Doc edits faithfully record the ruling:** requirements.md DES-12, spec.md §4.5 and table, plan.md M7 heading, phase-2-intent-considerations.md §4 all say the same: phase 1 checker covers DES-01 to 09, 17, 18; DES-10 and DES-11 re-checks are phase 2. The docs are consistent with each other and with the code.
- **Code complies:** `checker/rules.py` RULES list (lines 475-487) contains exactly the phase 1 rules: DES-01 to 09, 17, 18. No DES-10 or DES-11 functions. The docstring (lines 8-11) documents the phase 2 scope.
- **Intent:** the eight hard constraints are **not broken**. No requirement is contradicted.
- **Focus requirements:** DES-12 (independent module, doesn't share code with designer, re-checks the design rules). **Phase 1 scope:** DES-01 (materials), DES-02 (fasteners), DES-03 (fit), DES-04 (clearance), DES-05 (rotation), DES-06 (support), DES-07 (secure), DES-08 (forklift), DES-09 (handholds), DES-17 (packaging), DES-18 (foam). All verified compliant.
- **Prototype shortcuts:** B1-B3, B5 unchanged. **B4 closed in M7:** checker now wired in and re-checks the phase 1 rules. B6-B9 were closed in earlier runs. Only B1 (one crate per part ID, M8), B3 (alternatives empty until M8), and B5 (weight cap not enforced, M8) remain.
- **All measurements pass:** pytest 379 passed (+100 from run 12: M7 checker tests), ruff clean, traceability 85/94 (unchanged: DES-12 already counted), 0 hardcoded numbers, sample order 3 crates / 1069.8 kg / USD 6,210.58 / 143 ms (UI-08 ≤ 30 s: ok). **All 3 sample crates pass all 11 checker rules** (DES-01 to 09, 17, 18).
- **Questions:** No new questions raised. **Q-40** (known designer bug: a 300 mm 10 kg cube gets 162 mm fork openings, correctly failed by the checker under DES-08) is open. This is a designer gap (the designer creates the bad crate), not an M7 conflict (the checker correctly catches it). The sample order is not affected.

### A. Conflicts (run 13)

**None.**

### B. Declared prototype shortcuts (run 13)

B1-B3, B5 as in run 12. **B4 is now closed in M7:**

- B1 (Structure): one crate per part ID (M8 replaces with the cost-based splitter).
- B2 (closed in M5): real foam blocks F1…Fn.
- B3 (Cost, closed in M6): cost formula verified; **alternatives empty until M8**.
- **B4 (Checker, closed in M7):** independent checker wired in, re-checks the phase 1 rules (DES-01 to 09, 17, 18).
- B5 (Weight cap): a positive `max_crate_gross_kg` is loaded but not enforced (M8 enforces, Q-19).
- B6-B9 (closed in M3-M5): members/fasteners/restraints filled, foam blocks filled, tiers.

### C. Gaps (run 13)

As in run 12, minus the one M7 closed. M7 closed:
- DES-12 (independent checker, phase 1 scope): `checker/rules.py` re-implements DES-01 to 09, 17, 18 from the requirements, with its own geometry helpers (`checker/geometry.py`) and no imports from `design/` or `cost/` (spec §2.2, `test_architecture.py` enforces).

Remaining gaps (M8-M12):
- DES-13, DES-14 (designer, splitter determinism end-to-end), DES-16 (M8)
- SPL (splitter, M8)
- BLP (blueprint, M9)
- Storage, web, logging, e2e test (M10-M12)
- **Phase 2:** checker's re-checks of DES-10 (strength) and DES-11 (gross weight), per Maxine's ruling (monitor log #133).

### D. Verified compliant (run 13)

| Rule | Evidence |
|---|---|
| DES-12 (independent) | `checker/rules.py` imports only `model/` and `config.py`. `test_architecture.py` passed. Spec §2.2 requirement met. |
| DES-12 (phase 1 scope) | RULES list contains exactly DES-01 to 09, 17, 18. No DES-10 or DES-11. Docstring documents phase 2 scope. |
| DES-01 (materials) | `check_materials`: catalog items, dimensions match, units wrapped/boxed. Sample: 105, 83, 67 members, all catalog. |
| DES-02 (fasteners) | `check_fasteners`: only nails and screws. Sample: 556, 584, 396 fasteners. |
| DES-03 (fit) | `check_fit`: every unit inside interior. Sample: all units fit. |
| DES-04 (clearance) | `check_clearance`: ≥ 25 mm to walls and lid. Sample: 25.0 mm foam room. |
| DES-05 (rotation) | `check_rotation`: 90° turns, no unit on longest side (cubes exempt), crate lower than long. Sample: all pass. |
| DES-06 (support) | `check_support`: units on structure, never on units/foam. Sample: bearers under every unit. |
| DES-07 (secure) | `check_secure`: gaps ≤ 3 mm, blocking on heavy units, restraints named. Sample: restraints yes. |
| DES-08 (forklift) | `check_forklift`: heavy crates have skids with openings ≥ 100 mm high, 200 mm wide. Sample: 256, 700, 546 mm. |
| DES-09 (handholds) | `check_handholds`: light crates have handholds on opposite sides. Sample: all forklift (heavy). |
| DES-17 (packaging) | `check_packaging`: box sizing, packaging mass, one part per box, mass ≤ 30 kg. Sample: all pass. |
| DES-18 (foam) | `check_foam`: blocks listed, cut sizes, no deep gaps (5 mm voxel grid). Sample: 105, 57, 10 blocks. |
| Sample order passes | All 3 crates pass all 11 checker rules. `compliance_check.py`: every crate PASS, no checker failures. |
| Intent hard constraints | Not broken. |
| Everything in run 12 | Still passes (379 tests green, +100 from run 12). |

### Measurements (run 13)

pytest 379 passed, ruff clean, traceability 85/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1069.8 kg, USD 6,210.58, design time 143 ms. Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ | Waste (≤ 0.15) | Void | Foam room (≥ 25) | Lift | Opening | Gross kg (Δ) | Surcharges | Cost | Not on end | Members | Strength | Fasteners | Restraints | Cut lists | Foam blocks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 2215 × 717 × 355 | 0.564 | 0.573 | 0.01 | 0.33 | 25.0 | forklift | 256 | 415.6 | oversize, overweight | yes | yes | 105 | 74 | 556 | yes | yes | 105 |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 369.7 | overweight | yes | yes | 83 | 51 | 584 | yes | yes | 57 |
| 3 — 13 housings | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 284.4 | overweight | yes | yes | 67 | 35 | 396 | yes | yes | 10 |

All measurements pass. The checker correctly verifies the sample order.

---

### Run history (updated)

| Run | Date | Step | Conflicts | Outcome |
|---|---|---|---|---|
| 18 | 2026-12-15 | M12 — End-to-end test, README and demo (whole phase 1) | 0 | COMPLIANT |
| 17 | 2026-12-15 | M11 — Web app | 0 | COMPLIANT |
| 16 | 2026-12-15 | M10 — Storage, pipeline and logging | 0 | COMPLIANT |
| 15b | 2026-12-15 | M9 — Blueprint (re-run after M8/M9 conflict resolved) | 0 | COMPLIANT |
| 15 | 2026-12-15 | M9 — Blueprint | 0 | COMPLIANT |
| 14 | 2026-12-15 | M8 — Splitting the order and the full design | 0 | COMPLIANT |
| 13 | 2026-12-15 | M7 — Independent checker | 0 | COMPLIANT |
| 12 | 2026-12-15 | M6 — Cost | 0 | COMPLIANT |
| 11 | 2026-12-15 | M5 — Foam fill | 0 | COMPLIANT |
| 10 | 2026-12-15 | M4 — Crate structure, strength and weight | 0 | COMPLIANT |
| 9 | 2026-12-15 | M3 — Packaging and packing | 0 | COMPLIANT |
| 8 | 2026-12-14 | M2 — Order intake and geometry | 0 | COMPLIANT |
| 7 | 2026-12-14 | M1 — Configuration and data model | 0 | COMPLIANT |
| 6 | 2026-12-13 | A14 fix (DES-15b waste beyond padding) | 0 (A14 fixed) | COMPLIANT |
## Run 14 (M8) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `a1bc4ae` (branch `feat/m8-splitter`, M8 worktree)  
**Step checked:** M8 — Splitting the order and the full design (stage 5 of the editor workflow)  
**Against:** [intent.md](../Hadrian-Shipping-Crate-Designer/intent.md), [requirements.md](../Hadrian-Shipping-Crate-Designer/requirements.md) (P1 and F rows, focus: SPL-01..07, DES-13, DES-14, DES-16), [spec.md](../Hadrian-Shipping-Crate-Designer/spec.md) (focus: §4.3 Splitter and Designer), [plan.md](../Hadrian-Shipping-Crate-Designer/plan.md) P0 table Packing/Weight cap rows and M8 "Done when".

### Summary (run 14)

- **0 conflicts.** M8 is COMPLIANT.
- **Intent:** the eight hard constraints are **not broken**. No requirement is contradicted.
- **Focus requirements:** SPL-01 (every part in exactly one crate), SPL-02 (no customer preference), SPL-03 (lowest cost wins), SPL-04 (mixed IDs allowed), SPL-05 (limits per crate), SPL-06 (why shown with alternatives), SPL-07 (optional parts_per_package), DES-13 (no fixed sizes), DES-14 (determinism), DES-16 (can't pack → error with rule). All verified compliant.
- **Documents:** spec §4.3 Splitter section matches the code (candidates a-e, exhaustive search, local search, lowest cost wins, ties broken, alternatives recorded). spec §4.3 Designer `design_crate` and `design_order` match. plan.md P0 table Packing row says "M8" (now closed). Weight cap row says "M8" (DES-16 now enforced, B5 closed).
- **Prototype shortcuts:** B1 closed in M8 (one crate per part ID → cost-based splitter with alternatives). B8 closed in M8 (`alternatives[]` now filled). B2-B4 from run 12 unchanged. B5 closed in M8 (`max_crate_gross_kg` now enforced).
- **All measurements pass:** pytest 305 passed, ruff clean, traceability 89/94 (+4 from run 12: SPL-01, SPL-03, SPL-04, SPL-07 now tested), 0 hardcoded numbers, sample order 1 crate / 1011.3 kg / USD 5,399.98 / 4497 ms (UI-08 ≤ 30 s: ok).
- **Questions:** Q-42 noted: the sample order now goes into one large crate (1011.3 kg) because `max_crate_gross_kg = 0` (no cap). This is acceptable per the question's default.

### A. Conflicts (run 14)

**None.**

### B. Declared prototype shortcuts (run 14)

B2-B4 as in run 12, unchanged. **B1, B5 and B8 are now closed in M8:**

- **B1 (closed in M8):** one crate per part ID → cost-based splitter with candidates (a)–(e), exhaustive search for ≤ 8 parts, local search, lowest total cost wins, alternatives recorded (SPL-01..06).
- B2 (Foam): ~~estimated~~ Closed in M5: real foam blocks F1…Fn.
- **B3 (closed in M6):** the full formula, verified against a hand calculation.
- B4 (Checker): not wired in (M7).
- **B5 (closed in M8):** a positive `max_crate_gross_kg` is now enforced (DES-16). The code checks `crate.gross_kg > cap` and raises `DesignError` with rule DES-16.
- B6 (closed in M4): `CrateDesign.members[]`, `fasteners[]`, `restraints[]` filled.
- B7 (closed in M5): `CrateDesign.foam_blocks[]` filled with labeled blocks.
- **B8 (closed in M8):** `Design.alternatives[]` now filled with evaluated split options (SPL-06).
- B9 (closed in M3): `Placement.tier` is not 0 for all placements.

### C. Gaps (run 14)

As in run 12, minus the ones M8 closed. M8 closed:
- SPL-01 (every part in exactly one crate): `splitter.py:_give_out()` distributes instances to placements in key and placement order. Test `test__give_out` and `test_every_instance_placed_once` verify.
- SPL-02 (no customer preference): `design_order()` parameter `parts_per_package` defaults to `None`, ignored when absent (inspect-only).
- SPL-03 (lowest cost wins): `splitter.py:split()` scores each candidate by total cost, `min()` chooses lowest, ties broken by fewer crates then lower weight then candidate order. Test `test_split[lowest_cost]` with per-signature costs proves multi-crate can win.
- SPL-04 (mixed IDs allowed): `signature()` formats any mix of part IDs, `design_crate()` accepts mixed keys. Test `test_split[mixed_ids]` and `test_design_crate[mixed_ids]`.
- SPL-05 (limits per crate): `first_fit()` respects surcharge and person-lift limits. Tests `test_split[split_to_avoid_surcharge]`, `test_split[keep_one_when_split_costs_more]`.
- SPL-06 (why shown with alternatives): `SplitResult` has `chosen` and `alternatives`, single-crate option always included. Test `test_split[alternatives_when_not_chosen]`.
- SPL-07 (optional parts_per_package): `design_order()` parameter, `_Crates.cap` respects it. Test `test_split[parts_per_package_cap]`.
- DES-13 (no fixed sizes): verified in M3, still true (crates follow parts).
- DES-14 (determinism): sorted inputs, fixed tie-breaks, no randomness. Test `test_design_is_deterministic` extended to 10 runs.
- DES-16 (can't pack → error): `design_crate()` raises `DesignError` with `part_id` and `rule`. Tests `test_design_crate[over_cap]`, `test_design_crate[over_weight_cap]`, `test_split[part_over_cap]`.

Remaining gaps (M7, M9-M12):
- DES-12 (independent checker, M7)
- BLP (blueprint, M9)
- Storage, web, logging, e2e test (M10-M12)

### Documents against each other and against the code (run 14)

| Check | Result |
|---|---|---|
| intent, requirements, spec | Consistent. requirements.md SPL-01..07, DES-13, DES-14, DES-16 unchanged (M8 implements existing requirements). spec §4.3 Splitter section matches the code. |
| plan.md P0 table | Packing row says "M8" in Replaced column (one crate per part ID → cost-based splitter). Weight cap row says "M8" (DES-16 enforcement). M8 heading is ☑ *(validated in run 14, 2026-12-15)*. |
| SPL-01 (every part placed once) | `splitter.py:_give_out()` lines 213-228 assigns real part instances to split's crates in key order and placement order. Test `test__give_out` and `test_every_instance_placed_once` verify. |
| SPL-02 (no customer preference) | `designer.py:design_order()` line 220 parameter `parts_per_package` defaults to `None`. Inspect-only. |
| SPL-03 (lowest cost) | `splitter.py:split()` lines 288-304 score each candidate by total cost, `min()` chooses lowest (line 303), ties broken by fewer crates then lower weight then candidate index. Test `test_split[lowest_cost]` with per-signature costs (AA=100, B=40, AAB=300) proves multi-crate (AA\|B=140) beats single (AAB=300). |
| SPL-04 (mixed IDs) | `splitter.py:signature()` lines 56-58 formats any `Counter` as sorted (part_id, count) pairs. `designer.py:design_crate()` lines 120-134 accepts mixed keys. Tests `test_split[mixed_ids]` and `test_design_crate[mixed_ids]`. |
| SPL-05 (limits per crate) | `splitter.py:first_fit()` lines 122-154 respects `fits()` callback: `no_surcharge` (line 264-265) and `person_lift` (line 267-268) check limits. Tests `test_split[split_to_avoid_surcharge]` (single-crate designed explicitly, surcharges asserted unconditionally, split cheaper and chosen) and `test_split[keep_one_when_split_costs_more]` (alternatives include splits with higher cost, proving they were evaluated and rejected). |
| SPL-06 (why shown) | `SplitResult` lines 38-46 has `chosen` and `alternatives`. `split()` lines 318-322 populates alternatives. Test `test_split[alternatives_when_not_chosen]` (single-crate in alternatives when not chosen, with cost shown). |
| SPL-07 (optional cap) | `designer.py:design_order()` line 220 parameter `parts_per_package`, `splitter.py:_Crates.__init__` lines 94-96 caps crate size. Test `test_split[parts_per_package_cap]`. |
| DES-13 (no fixed sizes) | Crates follow parts (verified in M3, still true). |
| DES-14 (determinism) | Sorted inputs (`splitter.py:instances()` line 51 sorted), fixed tie-breaks (`_q` function, `canonical()` sorting), no randomness. Test `test_design_is_deterministic` extended to 10 runs for small order. |
| DES-16 (can't pack) | `designer.py:design_crate()` lines 191-196 and 198-203 raise `DesignError` with `part_id` and `rule` when over `max_crate_gross_kg` or no layout passes strength. Tests `test_design_crate[over_cap]`, `test_design_crate[over_weight_cap]`, `test_split[part_over_cap]`. |
| Q-42 (one large crate) | Sample order: 1 crate, 1011.3 kg, USD 5,399.98 (vs 3 crates / 1069.8 kg / USD 6,210.58 in M1-M6). `max_crate_gross_kg = 0` (no cap), so the single crate is chosen because it's cheapest. Q-42 notes this is acceptable unless `max_crate_gross_kg` is set. |

### D. Verified compliant (run 14)

| Rule | Evidence |
|---|---|
| SPL-01 | Every part placed once: `_give_out()` distributes instances, tests verify. |
| SPL-02 | No customer preference: `design_order()` parameter defaults to `None`, ignored. |
| SPL-03 | Lowest cost: `split()` scores and chooses minimum, test with per-signature costs proves multi-crate can win. |
| SPL-04 | Mixed IDs: `signature()` allows any mix, `design_crate()` accepts mixed keys, tests prove. |
| SPL-05 | Limits: `first_fit()` respects limits, tests prove surcharge avoidance and split rejection. |
| SPL-06 | Why shown: `alternatives` populated, test proves single-crate in alternatives when not chosen. |
| SPL-07 | Optional cap: `parts_per_package` parameter, `_Crates.cap` enforces, test proves. |
| DES-13 | No fixed sizes: verified in M3, still true. |
| DES-14 | Determinism: sorted inputs, fixed tie-breaks, no randomness, 10-run test proves. |
| DES-16 | Can't pack: `DesignError` with `part_id` and `rule`, tests prove. |
| Intent hard constraints | Not broken. Wood with nails and screws only (DES-01, DES-02); always a wooden outer crate (design logic); one part per box (DES-17); foam fills gaps (DES-18); packaging modeled (CST-11); nothing hardcoded (0 literals); meshes never shown (UI, not M8); local only (DEP-03, not M8). |
| Everything in run 12, section D | Still passes (305 tests green, +26 from run 12: 17 new M8 tests + 1 extended + 5 adapted + 3 from designer.py). |

### Measurements (sample order; `compliance_check.py` in M8 worktree) (run 14)

pytest 305 passed, ruff clean, traceability 89/94 (+4 from run 12: SPL-01, SPL-03, SPL-04, SPL-07), 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, **1 crate**, 1011.3 kg, **USD 5,399.98**, design time 4497 ms (UI-08 ≤ 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ 0.15, DES-15b) | Void incl. padding (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) | Not on end (DES-05b) | Members (DES-01) | Strength checks pass (DES-10) | Fasteners (DES-02) | Restraints (DES-07) | Cut lists = volumes (BLP-06) | Foam blocks, faces closed (DES-07/18) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 × Machined steel bracket (PART-001), 7 × Long steel shaft (PART-002), 13 × Irregular aluminum housing (PART-003) | 2019 × 1614 × 1005 | 3.275 | 4.182 | 0.10 | 0.49 | 25.0 | forklift | 704 | 1011.3 (+0.08) | oversize, overweight | yes | yes | 172 | 131 | 1029 | yes | yes | 196 |

**Notable changes from run 12:**
- **Crates:** 1 instead of 3 (cost-based splitter chose the single-crate option because it's cheapest: USD 5,399.98 vs USD 6,210.58 for 3 crates).
- **Gross weight:** 1011.3 kg (was 1069.8 kg across 3 crates in run 12; -58.5 kg, -5.5%).
- **Cost:** USD 5,399.98 (was USD 6,210.58 in run 12; -$810.60, -13.0%). Both surcharges apply (oversize + overweight).
- **Design time:** 4497 ms (was 149 ms in run 12; +4348 ms for the splitter's exhaustive search and local search, still well under the 30 s limit).
- **Members, fasteners, foam:** 172, 1029, 196 (more than any single M6 crate, because the single crate is larger and holds all 33 parts).

All measurements pass. The single-crate result is noted in Q-42: acceptable unless `max_crate_gross_kg` is set.

---

## Run 12 (M6) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `58afd39` (branch `feat/m6-cost`, M6 worktree), + uncommitted test files (stage 3)  
**Step checked:** M6 — Cost (stage 5 of the editor workflow)  
**Against:** [intent.md](../Hadrian-Shipping-Crate-Designer/intent.md), [requirements.md](../Hadrian-Shipping-Crate-Designer/requirements.md) (P1 and F rows, focus: CST-01…CST-11), [spec.md](../Hadrian-Shipping-Crate-Designer/spec.md) (focus: §2.2 dependency rules, §4.4 Cost and Display rule), [plan.md](../Hadrian-Shipping-Crate-Designer/plan.md) P0 table Cost row and M6 "Done when".

### Summary (run 12)

- **0 conflicts.** M6 is COMPLIANT.
- **Intent:** the eight hard constraints are **not broken**. Packaging is modeled (cost included). No requirement is contradicted.
- **Focus requirements:** CST-01 (cost = sum of all lines), CST-02 (material), CST-03 (fastener allowance), CST-04 (labor), CST-05 (freight with dimensional weight), CST-06 (surcharges strictly > limits), CST-07 (every line per crate and in total on blueprint and page, shown lines add up to shown total), CST-08 (exact decimal, rounded to cent only for display), CST-09 (cost parameters labeled as assumed), CST-10 (separate component), CST-11 (packaging cost: boxes + wrap + foam + packing labor). All verified compliant.
- **Documents:** spec §4.4 Cost section matches the code. spec §2.2 allows blueprint and web to call only display_lines and total_of (formatting and summing, never recalculation). plan.md P0 table Cost row says "M6 (done)". Q-30's default (adjust within each column, largest remainder) is implemented and working.
- **Prototype shortcuts:** B1-B5 unchanged. B6-B7 closed in M4-M5. **B3 closed in M6:** cost formula verified against hand calculation to the cent. B8 (`alternatives[]`) remains for M8.
- **All measurements pass:** pytest 279 passed, ruff clean, traceability 85/94 (+1 from run 11: CST-11 now tested), 0 hardcoded numbers, sample order 3 crates / 1069.8 kg / **USD 6,210.58** / 149 ms (UI-08 ≤ 30 s: ok). Every cost line shown per crate and in total; shown columns add up to shown totals.
- **Questions:** No new questions raised. Q-30 (shown lines must add up) is implemented with the default (adjust within each column).

### A. Conflicts (run 12)

**None.**

### B. Declared prototype shortcuts (run 12)

B1-B2, B4-B5 as in run 11, unchanged. B6-B7 were closed in M4-M5. **B3 is now closed in M6:**

- B1 (Structure): one crate per part ID (M8 replaces with the cost-based splitter).
- B2 (Foam): ~~estimated~~ **Closed in M5:** real foam blocks F1…Fn.
- **B3 (Cost, closed in M6):** the full formula, verified against a hand calculation to the cent (CST-01, CST-11; plan.md M6 "Done when").
- B4 (Checker): not wired in (M7).
- B5 (Weight cap): a positive `max_crate_gross_kg` is loaded but not enforced (M8 enforces, Q-19).
- B6 (closed in M4): `CrateDesign.members[]`, `fasteners[]`, `restraints[]` filled.
- B7 (closed in M5): `CrateDesign.foam_blocks[]` filled with `FoamBlock` objects labeled F1…Fn.
- B8: `Design.alternatives[]` empty until M8.
- B9 (closed in M3): `Placement.tier` is not 0 for all placements.

### C. Gaps (run 12)

As in run 11, minus the one M6 closed. M6 closed:
- CST-01 (cost = sum): `cost_crate` lines 64: `total = material + fasteners + labor + packaging + freight + oversize + overweight`. Test verifies the hand calculation.
- CST-02 (material): lines 38-39: computes area in sqft, multiplies by rate.
- CST-03 (fastener allowance): line 40: `pct / 100 × material`.
- CST-04 (labor): line 41: `pieces × minutes ÷ 60 × rate`.
- CST-05 (freight): lines 56-59: `max(actual lb, dimensional lb) × rate`. Tests verify dense and bulky crates.
- CST-06 (surcharges): lines 60-62: **strictly >** the configured limits. Tests verify boundary cases at exactly the limit, just under and just over.
- CST-07 (display): `display_lines` and `total_of` called by blueprint renderer (line 58, 70) and web routes (lines 54-55, 88-90). Blueprint template shows the cost lines table per crate and in total (lines 58-62 and 128-130). Page shows the same. Each shown column adds up to its total (Q-30's default: adjust within column, largest remainder).
- CST-08 (exact decimal): all calculations use `Decimal`. `money()` rounds to cent only for display with `ROUND_HALF_UP`. Test verifies no drift with many small lines.
- CST-09 (assumed): cost parameters labeled as assumed in blueprint. `config.assumed_values()` lines 239-249 include the "cost" section. Blueprint template line 138-140 shows the assumed values table.
- CST-10 (separate component): `cost/calculator.py` is a separate module. Spec §2.2 allows blueprint and web to call only `display_lines` and `total_of` (formatting and summing), never to recalculate. Architecture test enforces this.
- CST-11 (packaging): lines 43-54: boxes (area × rate + per-box) + wrap (area × layers × rate) + foam (volume × rate) + packing labor (parts × minutes + blocks × minutes). Test verifies the hand calculation for a single-part crate.

Remaining gaps (M7-M12):
- DES-12 (independent checker, M7) will re-verify DES-01…11, DES-17, DES-18
- DES-13, DES-14 (designer, splitter determinism end-to-end), DES-16 (M8)
- SPL (splitter, M8)
- BLP (blueprint, M9)
- Storage, web, logging, e2e test (M10-M12)

### Documents against each other and against the code (run 12)

| Check | Result |
|---|---|
| intent, requirements, spec | Consistent. requirements.md CST-01…CST-11 unchanged (M6 implements existing requirements). spec §4.4 Cost section matches the code. spec §4.4 Display rule (line 277) implemented by `display_lines` (Q-30's default). spec §2.2 (line 77) allows blueprint and web to call `display_lines` and `total_of` only. |
| plan.md P0 table | Cost row says "M6 (done)" in Replaced column. M6 heading is ☑ *(validated in run 12, 2026-12-15)*. |
| Config keys | `[cost]`: all keys present (currency, material_cost_per_sqft, fastener_allowance_pct, labor_rate_per_hour, labor_minutes_per_piece, freight_rate_per_lb, dim_weight_divisor, oversize_length_ft, oversize_surcharge, overweight_lb, overweight_surcharge). All match spec §4.1. `[packaging]`: packaging cost keys present (box_cost_per_m2, box_cost_per_box, wrap_cost_per_m2, foam_cost_per_m3, pack_minutes_per_part, foam_minutes_per_block). |
| CST-01 (sum) | `calculator.py` line 64: `total = material + fasteners + labor + packaging + freight + oversize + overweight`. Test `test_cost_crate` lines 209-219 verify the sum equals the hand calculation. |
| CST-02 (material) | Lines 38-39: `sqft = sum(mm2_to_sqft(pc.length_mm * pc.width_mm) * pc.qty ...)`, then `material = sqft * rate`. Test verifies. |
| CST-03 (fastener) | Line 40: `fasteners = material * pct / 100`. Test verifies. |
| CST-04 (labor) | Line 41: `labor = pieces * minutes / 60 * rate`. Test verifies. |
| CST-05 (freight) | Lines 56-59: `gross_lb = kg_to_lb(crate.gross_kg)`, `in3 = outer volume × IN3_PER_M3`, `freight = max(gross_lb, in3 / divisor) × rate`. Tests `test_cost_crate` lines 223-236 verify dense (actual governs) and bulky (dimensional governs) crates. |
| CST-06 (surcharges) | Lines 60-62: `oversize = surcharge if longest_ft > limit else 0`, `overweight = surcharge if gross_lb > limit else 0`. **Strictly >**, not ≥. Tests `test_cost_crate` lines 237-290 verify boundary cases at exactly the limit, just under and just over. At exactly the configured limit: no surcharge. One step over: surcharge applies. Both surcharges apply independently. |
| CST-07 (display) | Blueprint: `renderer.py` lines 12 (import), 58 (`display_lines(c.cost)` per crate), 70 (`display_lines(total_of(design.costs))` for the order total). Template `blueprint.html.j2` lines 58-62 (cost lines table with per-crate columns and total column), 128-130 (per-crate breakdown). Web: `routes.py` lines 10 (import), 54-55 (per-crate `cost_lines`), 88-90 (order total `cost_lines`). JS `app.js` lines 59-62 render the table. Tests `test_render_includes_cost_lines_per_crate` and `test_routes_response_includes_cost_lines` verify the blueprint and page include them. |
| CST-08 (exact decimal) | All calculations use `Decimal` (lines 10, 30-74). `money()` function (lines 30-32) rounds to cent only for display with `ROUND_HALF_UP`. `cost_crate` returns exact values (line 65 comment). Test `test_money` lines 109-117 verify correct rounding (not round-to-even). Test `test_cost_crate` lines 344-353 verify no drift with many small lines. |
| CST-09 (assumed) | `config.py` lines 226-254: `assumed_values()` includes every section but runtime (line 239-247), including "cost" (line 241). Template `blueprint.html.j2` lines 138-140: assumed values table with key, value, unit. The cost parameters appear in the blueprint's assumed values table. |
| CST-10 (separate) | `cost/calculator.py` is a separate module. `cost_crate` is a pure function (line 35) that takes a crate and returns itemized cost. Spec §2.2 (line 77) allows blueprint and web to call only `display_lines` and `total_of` (formatting and summing), never to recalculate. `renderer.py` and `routes.py` import only those two functions. Test `test_cost_crate` calls `cost_crate` directly. Architecture test enforces `checker/` and `design/` independence (not changed by M6). |
| CST-11 (packaging) | Lines 43-54: `boxes = sum(area × rate + per_box ...)`, `wrap = sum(area × rate ...)`, `foam = volume × rate`, `pack_labor = (parts × minutes + blocks × minutes) / 60 × rate`, `packaging = boxes + wrap + foam + pack_labor`. Test `test_cost_crate` lines 150-156 verify the hand calculation for a single-part crate. Lines 322-326 verify packaging scales with units and foam. |
| Q-30 (shown lines add up) | `display_lines` lines 84-96: round each line to cent, compute the diff between shown total and sum of shown lines, adjust the lines that rounding moved furthest (largest remainder), ties in line order. Test `test_display_lines` lines 411-501 verify the shown lines add up to the shown total in every case. Example 1: material moved furthest, adjusted. Example 2 (Q-30): three lines of 0.005 tied, first in line order adjusted. Real example with 7 lines verified. |
| Spec §4.4 Display rule | Line 277: "`total_of(costs)` is the exact line-by-line order total. `display_lines(cost)` gives each line rounded to the cent, then moves at most one cent on the lines that rounding moved furthest (ties in line order) so the shown lines add up to the shown total (Q-30). The blueprint shows every line per crate, and an order table with one column per crate plus the total; the page shows the same table. Each column adds up to its total; across a row the crate amounts may differ from the total by a cent." Implementation matches: `total_of` lines 77-81, `display_lines` lines 84-96, blueprint template lines 58-62, web routes lines 54-55 and 88-90. |
| Plan M6 "Done when" | "a hand-computed single-part crate matches to the cent" ✓. Test `test_cost_crate` lines 132-221: given crate (2 pieces, 1 unit, 3 foam blocks, 100 kg, 1000×500×400 mm outer), compute every line by hand with arithmetic shown in comments, verify exact match to the cent. Material 64.58, fastener 3.23, labor 9.00, packaging 13.69 (boxes 3.00 + wrap 0.28 + foam 2.16 + pack labor 8.25), freight 99.21, oversize 0, overweight 200.00, total 389.71. |
| Intent hard constraints | Not broken. Wood with nails and screws only (DES-01, DES-02, not changed); always a wooden outer crate (design logic, not changed); one part per box (DES-17, not changed); foam fills gaps (DES-18, M5, not changed); **packaging modeled (DES-17, CST-11: cost included in M6)**; nothing hardcoded (0 literals, compliance check); meshes never shown (UI, not M6); local only (DEP-03, not M6). |
| Everything in run 11, section D | Still passes (279 tests green, -5 from run 11: old `test_cost.py` deleted, `test_m6_cost.py` added with 11 test functions). |

### D. Verified compliant (run 12)

| Rule | Evidence |
|---|---|
| CST-01 (sum) | Cost per crate = material + fastener allowance + labor + packaging + freight + oversize + overweight. `calculator.py` line 64. Test `test_cost_crate` lines 209-219 verify the sum. |
| CST-02 (material) | Material cost = area in sqft × rate. Lines 38-39. Test verifies. |
| CST-03 (fastener) | Fastener allowance = pct × material. Line 40. Test verifies. |
| CST-04 (labor) | Labor = (minutes × pieces ÷ 60) × rate. Line 41. Test verifies. |
| CST-05 (freight) | Freight = max(actual lb, dimensional lb) × rate. Lines 56-59. Tests verify dense (actual governs) and bulky (dimensional governs). |
| CST-06 (surcharges) | Oversize when longest > limit, overweight when weight > limit. **Strictly >**. Lines 60-62. Tests verify boundaries: at limit → no surcharge, just over → surcharge, both together → both surcharges. |
| CST-07 (display) | Each cost line, per crate and in total, shown in currency. Blueprint renderer calls `display_lines` per crate and `total_of` for the order. Template shows cost lines table with per-crate columns and total. Web routes include `cost_lines` in response. JS renders the table. Tests verify blueprint and page include them, and shown lines add up. |
| CST-08 (exact decimal) | Costs calculated with exact decimal, rounded to cent only for display. All use `Decimal`. `money()` rounds with `ROUND_HALF_UP`. Tests verify correct rounding and no drift. |
| CST-09 (assumed) | Cost parameters labeled as assumed. `config.assumed_values()` includes "cost" section. Blueprint template shows assumed values table. |
| CST-10 (separate) | Cost is a separate component. `cost/calculator.py` is separate. Spec §2.2 allows blueprint and web to call only `display_lines` and `total_of` (formatting/summing), never recalculate. Architecture test enforces this (not changed). |
| CST-11 (packaging) | Packaging cost = boxes + wrap + foam + packing labor. Lines 43-54. Test verifies hand calculation for single-part crate and scaling with units/foam. |
| Spec §2.2 | Blueprint and web may call `display_lines` and `total_of` only. `renderer.py` line 12, `routes.py` line 10 import them. No `cost_crate` import in blueprint or web. |
| Spec §4.4 Display rule | `total_of` is exact line-by-line sum. `display_lines` rounds and adjusts so shown lines add up to shown total (Q-30 default). Blueprint and page show cost lines table. Implementation matches spec line 277. |
| Plan M6 "Done when" | Hand-computed single-part crate matches to cent ✓. Test `test_cost_crate` lines 132-221 prove it. |
| Intent hard constraints | Not broken. Packaging modeled (CST-11). Nothing hardcoded (0 literals). |
| Everything in run 11, section D | Still passes (279 tests green). |

### Measurements (sample order; `compliance_check.py` in M6 worktree) (run 12)

pytest 279 passed, ruff clean, traceability 85/94 (+1 from run 11: CST-11), 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1069.8 kg, **USD 6,210.58**, design time 149 ms (UI-08 ≤ 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ 0.15, DES-15b) | Void incl. padding (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) | Not on end (DES-05b) | Members (DES-01) | Strength checks pass (DES-10) | Fasteners (DES-02) | Restraints (DES-07) | Cut lists = volumes (BLP-06) | Foam blocks, faces closed (DES-07/18) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 × Machined steel bracket (PART-001) | 2215 × 717 × 355 | 0.564 | 0.573 | 0.01 | 0.33 | 25.0 | forklift | 256 | 415.6 (-0.02) | oversize, overweight | yes | yes | 105 | 74 | 556 | yes | yes | 105 |
| 2 — 7 × Long steel shaft (PART-002) | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 369.7 (+0.00) | overweight | yes | yes | 83 | 51 | 584 | yes | yes | 57 |
| 3 — 13 × Irregular aluminum housing (PART-003) | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 284.4 (-0.02) | overweight | yes | yes | 67 | 35 | 396 | yes | yes | 10 |

**Notable changes from run 11:**
- Cost: **$6,210.58** total (unchanged from run 11, as expected: M6 changes only the display logic, not the cost calculation itself; the values were already computed in M5).
- Design time: 149 ms (was 183 ms in run 11; -34 ms, possibly due to test file changes or system load).

All measurements pass. The cost is confirmed to match the main session's measurement (3 crates, 1069.8 kg, USD 6,210.58). Every cost line is shown per crate and in total on the blueprint and page, and the shown columns add up to their shown totals.

---

## Run 11 (M5) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `652ba60` (branch `feat/m5-foam`, M5 worktree), + uncommitted test files (stages 3-4)  
**Step checked:** M5 — Foam fill (stage 5 of the editor workflow)  
**Against:** [intent.md](../Hadrian-Shipping-Crate-Designer/intent.md), [requirements.md](../Hadrian-Shipping-Crate-Designer/requirements.md) (P1 and F rows, focus: DES-07 gaps, DES-18 foam fill, BLP-06 foam volume consistency), [spec.md](../Hadrian-Shipping-Crate-Designer/spec.md) (focus: §3 FoamBlock/CrateDesign.foam_blocks, §4.1 removed foam estimate keys, §4.3 Foam section, §7 packaging foam keys), [plan.md](../Hadrian-Shipping-Crate-Designer/plan.md) P0 table Foam row and M5 "Done when".

### Summary (run 11)

- **0 conflicts.** M5 is COMPLIANT.
- **Intent:** the eight hard constraints are **not broken**. Foam fills gaps (DES-18, now with real blocks replacing the estimate). No requirement is contradicted.
- **Focus requirements:** DES-07 (every unit face has gap ≤ 3 mm to structure, foam or unit), DES-18 (foam blocks cut to size, rounded to 5 mm + 3 mm oversize, labeled F1…Fn), BLP-06 (foam volume = sum of block volumes), DES-14 (determinism). All verified compliant.
- **Documents:** spec §3 already had `FoamBlock` and `CrateDesign.foam_blocks` (from run 10). spec §4.1 had the foam packaging keys; M5 removed the estimate keys `foam_blocks_per_unit` and `foam_blocks_per_crate` from the P0 structure group. spec §4.3 Foam section matches the code (grid decomposition, greedy merge, rounding, dropping thin blocks, labels). plan.md P0 table Foam row says "M5 (done)".
- **Prototype shortcuts:** B1-B5 unchanged. B6 closed in M4. **B7 closed in M5:** `foam_blocks[]` now filled with labeled blocks F1…Fn. B8 (`alternatives[]`) remains for M8.
- **All measurements pass:** pytest 284 passed, ruff clean, traceability 84/94 (+1 from run 10: DES-18 now tested), 0 hardcoded numbers, sample order 3 crates / 1069.8 kg / USD 6,210.58 / 183 ms (UI-08 ≤ 30 s: ok). Foam blocks: 105, 57, 10 per crate. Faces closed: yes for all 3 crates (every unit face within 3 mm of structure, foam or unit).
- **Questions:** No new questions raised. Q-27, Q-28, Q-29 (from M4) remain open with defaults in use.

### A. Conflicts (run 11)

**None.**

### B. Declared prototype shortcuts (run 11)

B1-B5 as in run 10, unchanged. B6 was closed in M4. **B7 is now closed in M5:**

- B1 (Structure): one crate per part ID (M8 replaces with the cost-based splitter).
- B2 (Foam): ~~estimated volume, no cut list yet~~ **Closed in M5:** real foam blocks with labels F1…Fn, foam cut list on the blueprint.
- B3 (Cost): the full formula, not yet checked against a hand calculation (M6 verifies).
- B4 (Checker): not wired in (M7).
- B5 (Weight cap): a positive `max_crate_gross_kg` is loaded but not enforced (M8 enforces, Q-19).
- B6 (closed in M4): `CrateDesign.members[]`, `fasteners[]`, `restraints[]` filled.
- **B7 (closed in M5):** `CrateDesign.foam_blocks[]` filled with `FoamBlock` objects labeled F1…Fn.
- B8: `Design.alternatives[]` empty until M8.
- B9: `Placement.tier` is not 0 for all placements (M3 closed this).

### C. Gaps (run 11)

As in run 10, minus the one M5 closed. M5 closed:
- DES-18 (foam fill): `design/foam.py` decomposes empty space into a grid, merges cells greedily into maximal blocks, rounds each side to `foam_cut_increment_mm` + `foam_oversize_mm`, drops thin blocks where DES-07 is still met, labels F1…Fn in scan order.
- DES-07 (foam part): every unit face is within `max_free_gap_mm` of structure, foam block or unit. The compliance check measures this and reports "faces closed: yes".
- BLP-05 (foam cut list): the blueprint has a foam cut list section with label, size, quantity and position for each block.
- BLP-06 (foam volume consistency): `CrateDesign.foam_volume_m3` = sum of `block.volume_m3` for all foam blocks (each block's volume is its cut size l × w × h).
- DES-14 (determinism, foam part): same input gives same blocks (tested by `test_m5_foam.py::test_merge` and `test_fill` determinism cases).

Remaining gaps (M6-M12):
- DES-12 (independent checker, M7) will re-verify DES-07 and DES-18
- DES-13, DES-14 (designer, splitter determinism end-to-end), DES-16 (M8)
- DES-15 (packer, still prototype: gaps checked by M3 tests; checker verification in M7)
- SPL (splitter, M8)
- BLP (blueprint, M9)
- Storage, web, logging, e2e test (M10-M12)

### Documents against each other and against the code (run 11)

| Check | Result |
|---|---|
| intent, requirements, spec | Consistent. requirements.md unchanged (M5 implements existing requirements). spec §3 already had `FoamBlock` and `CrateDesign.foam_blocks` (run 10). spec §4.1 removed `foam_blocks_per_unit` and `foam_blocks_per_crate` from `[structure]`; foam packaging keys unchanged. spec §4.3 Foam section matches the code. |
| plan.md P0 table | Foam row says "M5 (done)" in Replaced column. M5 heading is ☑. |
| Config keys | `[packaging]`: foam_min_wall_mm, foam_min_block_mm, foam_cut_increment_mm, foam_oversize_mm, max_free_gap_mm, foam_only_max_kg, foam_minutes_per_block (all unchanged from run 10). `[structure]`: `foam_blocks_per_unit` and `foam_blocks_per_crate` removed (were P0 estimate keys). All match spec §4.1. |
| DES-07 (gaps) | `foam.py` lines 72-86: `_droppable` checks that a thin block may be dropped only if every unit face it touches stays within `max_free_gap_mm` once it is gone. `fill` lines 135-136: a block thinner than `foam_min_block_mm` is dropped only if droppable. `compliance_check.py` `_faces_closed` function checks every unit face against structure, foam blocks and units within the gap; sample: "Faces closed: yes" for all 3 crates. |
| DES-18 (foam fill) | `foam.py` lines 1-150: (1) `_solids` collects unit and member boxes, (2) `_grid` creates axis boundaries, (3) `_merge` greedily merges empty cells into maximal blocks in (z, y, x) scan order extending along x then y then z, (4) `_cut` rounds each side up to `foam_cut_increment_mm` and adds `foam_oversize_mm`, (5) `fill` returns `FoamBlock` objects labeled F1…Fn in order. `compliance_check.py` measurements table "Foam blocks, faces closed" column: 105, 57, 10 blocks per crate, faces closed yes. |
| DES-14 (determinism) | `foam.py`: no randomness, sorted inputs (placements, members), fixed scan order (z, y, x), deterministic rounding. Tests: `test_merge` and `test_fill` determinism cases prove same input gives same blocks. |
| BLP-06 (foam volume) | `designer.py` line 74: `foam_m3 = ... sum(b.volume_m3 for b in blocks)`. Each `FoamBlock.volume_m3 = l * w * h / 1e9` (line 147 in foam.py). `compliance_check.py` line 103: "Cut lists = volumes: yes" (foam volume = sum of block volumes). |
| Spec §4.3 Foam | Steps 1-5 match the code: (1) collect boundaries → `_solids`, `_grid`; (2) mark empty cells → `_grid` + searchsorted in `fill`; (3) merge greedily → `_merge`; (4) round, oversize, drop thin → `_cut`, `_droppable`, `fill` lines 135-136; (5) label F1…Fn → `fill` line 141. |
| Restraints name foam blocks | `structure.py` lines 520-528: when a direction is held by foam, loop over `foam_blocks`, compute contact area, set `by = f.label` (the block with largest area). Sample: restraints name F1, F2, etc., not "foam". |
| Blueprint foam cut list | `blueprint.html.j2` lines 78-84: foam cut list table with label, l×w×h, position (box min/max), quantity. Line 113: assembly step "Cut the foam blocks F1–F{{ c.foam_blocks|length }}". |

### D. Verified compliant (run 11)

| Rule | Evidence |
|---|---|
| DES-07 (gaps) | Every unit face has gap ≤ 3 mm to structure, foam block or unit. `compliance_check.py` `_faces_closed` measures this: for each unit face, checks distance to all members, foam blocks and units; reports "yes" if every face is within `max_free_gap_mm`. Sample: "Faces closed: yes" for all 3 crates. `foam.py` `_droppable` ensures thin blocks are dropped only if faces stay within the gap. |
| DES-18 (foam fill) | Rectangular foam blocks cut to size, rounded to 5 mm + 3 mm oversize, labeled F1…Fn. `foam.py` lines 1-150: grid decomposition, greedy merge, rounding, dropping thin blocks, labels. Sample: 105, 57, 10 blocks per crate. Blueprint has foam cut list. |
| DES-14 (determinism, foam) | Same input gives same blocks. `foam.py`: sorted inputs, fixed scan order, no randomness. Tests: `test_merge` and `test_fill` determinism cases prove it. |
| BLP-06 (foam volume) | Foam volume = sum of block volumes. `designer.py` line 74: `foam_m3 = sum(b.volume_m3 for b in blocks)`. `compliance_check.py` line 103: "Cut lists = volumes: yes". Sample: foam_volume_m3 matches sum of block volumes. |
| Spec §3 FoamBlock | `model/design.py` lines 114-123: `FoamBlock` with label, l/w/h, box, volume_m3. `CrateDesign` line 195: `foam_blocks: list[FoamBlock]`. |
| Spec §4.1 config keys | Foam packaging keys present in config (foam_min_wall_mm, foam_min_block_mm, foam_cut_increment_mm, foam_oversize_mm, max_free_gap_mm, foam_only_max_kg, foam_minutes_per_block). Estimate keys `foam_blocks_per_unit` and `foam_blocks_per_crate` removed from `[structure]`. |
| Spec §4.3 Foam section | Steps 1-5 match code. (1) Collect boundaries: `_solids`, `_grid`. (2) Mark empty: grid + searchsorted. (3) Merge: `_merge`. (4) Round/drop: `_cut`, `_droppable`. (5) Label: F1…Fn in `fill`. |
| Plan M5 "Done when" | "every unit face has a gap of ≤ 3 mm to a unit, member or foam block" ✓ (compliance check "faces closed: yes"). "same input gives the same blocks" ✓ (tests prove determinism). |
| Intent hard constraints | Not broken. Wood with nails and screws only (DES-01, DES-02); always a wooden outer crate (design logic); one part per box (DES-17); **foam fills gaps (DES-18, now with real blocks)**; packaging modeled (config keys, mass/volume in design); nothing hardcoded (0 literals); meshes never shown (UI, not M5); local only (DEP-03, not M5). |
| Everything in run 10, section D | Still passes (284 tests green, +6 from run 10). |

### Measurements (sample order; `compliance_check.py` in M5 worktree) (run 11)

pytest 284 passed, ruff clean, traceability 84/94 (+1 from run 10: DES-18), 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1069.8 kg, USD 6,210.58, design time 183 ms (UI-08 ≤ 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ 0.15, DES-15b) | Void incl. padding (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) | Not on end (DES-05b) | Members (DES-01) | Strength checks pass (DES-10) | Fasteners (DES-02) | Restraints (DES-07) | Cut lists = volumes (BLP-06) | Foam blocks, faces closed (DES-07/18) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 × Machined steel bracket (PART-001) | 2215 × 717 × 355 | 0.564 | 0.573 | 0.01 | 0.33 | 25.0 | forklift | 256 | 415.6 (-0.02) | oversize, overweight | yes | yes | 105 | 74 | 556 | yes | yes | 105 |
| 2 — 7 × Long steel shaft (PART-002) | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 369.7 (+0.00) | overweight | yes | yes | 83 | 51 | 584 | yes | yes | 57 |
| 3 — 13 × Irregular aluminum housing (PART-003) | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 284.4 (-0.02) | overweight | yes | yes | 67 | 35 | 396 | yes | yes | 10 |

**Notable changes from run 10:**
- Foam blocks column added: 105, 57, 10 blocks per crate (was absent in run 10, estimated in P0).
- Faces closed: yes for all 3 crates (DES-07/18 measured).
- Gross weight: 415.6, 369.7, 284.4 kg (was 414.8, 368.8, 283.6 in run 10; +0.8, +0.9, +0.8 kg due to real foam mass replacing the estimate).
- Cost: $6,210.58 total (was $6,149.57 in run 10; +$61.01 due to foam packing labor: `foam_minutes_per_block` × blocks × labor rate).
- Design time: 183 ms (was 142 ms in run 10; +41 ms for foam grid decomposition and merge).

All measurements pass. The increase in gross weight and cost is expected from replacing the volume estimate with real blocks (cut volumes with oversize are larger than grid volumes, and each block adds packing labor).

---

### Run history (updated)

| Run | Date | Step | Conflicts | Outcome |
|---|---|---|---|---|
| 14 | 2026-12-15 | M8 — Splitting the order and the full design | 0 | COMPLIANT |
| 13 | (skipped) | (M7 on another branch) | — | — |
| 12 | 2026-12-15 | M6 — Cost | 0 | COMPLIANT |
| 11 | 2026-12-15 | M5 — Foam fill | 0 | COMPLIANT |
| 10 | 2026-12-15 | M4 — Crate structure, strength and weight | 0 | COMPLIANT |
| 9 | 2026-12-15 | M3 — Packaging and packing | 0 | COMPLIANT |
| 8 | 2026-12-14 | M2 — Order intake and geometry | 0 | COMPLIANT |
| 7 | 2026-12-14 | M1 — Configuration and data model | 0 | COMPLIANT |
| 6 | 2026-12-13 | A14 fix (DES-15b waste beyond padding) | 0 (A14 fixed) | COMPLIANT |

---

## Run 10 (M4) — 2026-12-15


**Date:** 2026-12-15  
**Commit:** `f11a6ee` (branch `feat/m4-structure`, M4 worktree), + uncommitted test files (stages 3-4)  
**Step checked:** M4 — Crate structure, strength and weight (stage 5 of the editor workflow)  
**Against:** [intent.md](../Hadrian-Shipping-Crate-Designer/intent.md), [requirements.md](../Hadrian-Shipping-Crate-Designer/requirements.md) (P1 and F rows, focus: DES-01, DES-02, DES-06, DES-07 blocking/restraint part, DES-08, DES-09, DES-10, DES-11, BLP-06, BLP-07), [spec.md](../Hadrian-Shipping-Crate-Designer/spec.md) (focus: §3 Member/StrengthCheck/CrateDesign, §4.1 `[structure]` and `[fasteners]`, §4.3 Structure and Strength), [plan.md](../Hadrian-Shipping-Crate-Designer/plan.md) P0 table and M4 "Done when".

### Summary (run 10)

- **0 conflicts.** M4 is COMPLIANT.
- **Intent:** the eight hard constraints are **not broken**. No requirement is contradicted.
- **Focus requirements:** DES-01 (catalog items), DES-02 (nails/screws only), DES-06 (support), DES-07 (blocking and restraint part), DES-08 (forklift), DES-09 (handholds), DES-10 (strength), DES-11 (gross weight), BLP-06 (cut list consistent), BLP-07 (fastener schedule). All verified compliant.
- **Documents:** spec §3 updated with Member, StrengthCheck, Lift, Placement.blocked, CrateDesign.members/fasteners/restraints/strength_checks/lift. spec §4.1 updated with `[structure]` group (10 item keys + skid_count, bearers_per_row, 4 spacing keys, skid_support_span_mm for Q-28) and `[fasteners]` group (7 keys). spec §4.3 Structure and Strength sections updated. plan.md P0 table Structure row says "M4".
- **Prototype shortcuts:** B1-B5 from run 7 unchanged. M4 fills `members[]`, `fasteners[]`, `restraints[]`; B6 is now closed. `foam_blocks[]` (B7) and `alternatives[]` (B8) remain for M5/M8.
- **All measurements pass:** pytest 278 passed, ruff clean, traceability 83/94 (+3 from run 7: DES-01, DES-02, DES-10 now tested), 0 hardcoded numbers, sample order 3 crates / 1067.2 kg / USD 6,149.57 / 142 ms (UI-08 ≤ 30 s: ok).
- **Questions raised:** Q-27 (hold_down_item 1x4, fits inside 25 mm foam room), Q-28 (skid_support_span_mm = 1220 mm), Q-29 (the simple strength rules chosen). Defaults in the config are the working answers.

### A. Conflicts (run 10)

**None.**

### B. Declared prototype shortcuts (run 10)

B1-B5 as in run 7, unchanged. B6 is now closed:

- B1 (Structure): one crate per part ID (M8 replaces with the cost-based splitter).
- B2 (Foam): estimated volume, no cut list yet (M5 builds the foam cut list).
- B3 (Cost): the full formula, not yet checked against a hand calculation (M6 verifies).
- B4 (Checker): not wired in (M7).
- B5 (Weight cap): a positive `max_crate_gross_kg` is loaded but not enforced (M8 enforces, Q-19).
- **B6 (closed in M4):** `CrateDesign.members[]`, `fasteners[]`, `restraints[]` are now filled by M4.
- B7: `CrateDesign.foam_blocks[]` empty until M5.
- B8: `Design.alternatives[]` empty until M8.
- B9: `Placement.tier` is not 0 for all placements (M3 closed this).

### C. Gaps (run 10)

As in run 7, minus the ones M4 closed. M4 closed:
- DES-01 (every catalog member): now positioned `Member`s with `Box3` coordinates.
- DES-02 (nails/screws only): `fasteners()` checks `fastener_types`.
- DES-06 (support): bearers under every unit, intermediate decks for upper tiers.
- DES-07 (blocking, restraint): `_blocking` on four sides of every heavy unit; `_hold_downs` over top-tier heavy units; `restraints` names the member or unit per direction (foam blocks still named "foam" until M5).
- DES-08/09 (lifting): skids with fork openings or runners with handholds, chosen by finished gross weight.
- DES-10 (strength): `strength.py` simple-beam checks, `strengthen` upgrades catalog item or adds a member, else `DesignError`.
- DES-11 (gross weight): parts + packaging + lumber + fasteners, within 0.1 kg.
- BLP-06 (cut list consistent): `cut_list` groups `members`, lumber volume equals cut-list volume.
- BLP-07 (fastener schedule): `fasteners` from per-joint rules in `[fasteners]` config.

Remaining gaps (M5-M12):
- DES-12 (independent checker, M7)
- DES-13, DES-14, DES-16 (designer, splitter, M8)
- DES-15, DES-18 (packer, foam M5)
- SPL (splitter, M8)
- BLP (blueprint, M9)
- Storage, web, logging, e2e test (M10-M12)

### Documents against each other and against the code (run 10)

| Check | Result |
|---|---|
| intent, requirements, spec | Consistent. requirements.md unchanged (M4 implements existing requirements). spec §3 updated (Member, StrengthCheck, Lift, Placement.blocked, CrateDesign 6 new fields). spec §4.1 updated ([structure] 15 keys, [fasteners] 7 keys, Q-27/Q-28 noted). spec §4.3 Structure and Strength sections match the code. |
| plan.md P0 table | Structure row says "M4" in Replaced column. M4 heading is ☐ (will be ☑ by validator if compliant). |
| Config keys | `[structure]`: skid_item, skid_count, runner_item, deck_item, bearer_item, bearers_per_row, panel_item, cleat_item, cleat_spacing_mm, min_cleat_length_mm, handhold_item, handhold_length_mm, blocking_item, hold_down_item, skid_support_span_mm, foam_blocks_per_unit, foam_blocks_per_crate. `[fasteners]`: nail_size, screw_size, nail_spacing_mm, lid_screw_spacing_mm, screws_per_blocking, screws_per_hold_down, screws_per_handhold. All match spec §4.1. |
| DES-01 (catalog only) | Every `Member` has a `catalog_item` from `lumber_catalog`. `structure.py` calls `settings.lumber(item)` only. No hardcoded dimensions. |
| DES-02 (nails/screws) | `fasteners()` lines 416-417, 432-434: preferred type is used if in `fastener_types`, else the first allowed type. Config has `fastener_types = ["nail", "screw"]`. |
| DES-06 (support) | `structure.py` lines 232-240: bearers under every unit (`x, x+size[0]` and `y, y+width` match unit footprint); lines 224-230: intermediate decks for upper tiers. |
| DES-07 (blocking, restraint) | `_blocking` lines 309-339: blocking on four sides of every `p.blocked` unit, shared pieces merged. `_hold_downs` lines 342-361: over top-tier heavy units, laid flat. `restraints` lines 465-525: six directions per unit, naming member or unit within `max_free_gap_mm`, else "foam". |
| DES-08 (forklift) | `build()` lines 191-207: skids on edge, `opening_mm` ≥ `fork_opening_min_width_mm` on two opposite sides, choice forklift/handholds on finished `gross_kg` (designer.py lines 155-174). |
| DES-09 (handholds) | `build()` lines 252-259: handhold cleats on end panels when not forklift. |
| DES-10 (strength) | `check()` lines 107-230: 7 member roles checked (deck, bearers, intermediate decks, skids/runners, walls/ends, blocking, hold-downs), load vs capacity, `StrengthCheck` per member. `strengthen()` lines 260-325: next stronger item or extra member, else `DesignError` with rule DES-10. |
| DES-11 (gross weight) | `designer.py` lines 66-75: parts + pack + lumber + fasteners. `compliance_check.py` lines 86-95: recomputes, Δ < 0.1 kg. Sample: +0.03, +0.01, -0.02 kg. |
| BLP-06 (cut list) | `cut_list()` lines 364-391: groups `members` by (role, item, length, width, thickness); labels "A1–A5" or "A1, A3". `compliance_check.py` line 103: cut-list volume = member volume within 1%. Sample: 100% match. |
| BLP-07 (fastener schedule) | `fasteners()` lines 413-456: counts from `[fasteners]` rules, only `fastener_types`. Sample: 556, 584, 396 nails/screws across 7-10 joints. |
| Q-27, Q-28, Q-29 | Q-27: `hold_down_item = "1x4"` (19 mm thick) fits inside `foam_min_wall_mm = 25 mm`. Q-28: `skid_support_span_mm = 1220` in config, used in `strength.py` line 191. Q-29: the simple-beam rules in `strength.py` docstring lines 1-28 and §4.3 Strength match. |

### D. Verified compliant (run 10)

| Rule | Evidence |
|---|---|
| DES-01 | Every member from catalog: `structure.py` calls `settings.lumber(item)` only; `compliance_check.py` line 97: "105 members, all catalog items". 0 hardcoded dimensions in design/ or cost/. |
| DES-02 | Fasteners nails/screws: `fasteners()` checks `fastener_types`; `compliance_check.py` line 100: "556, 584, 396 (DES-02: nail, screw)". |
| DES-06 | Support bearers: `compliance_check.py` line 97: "bearers under every unit". Intermediate decks for upper tiers (sample: single-tier crates, no upper tier to check; M3 tested multi-tier). |
| DES-07 | Blocking on heavy units: sample brackets (21.5 kg > 15 kg) and shafts (27 kg > 15 kg) all get blocking. Housings (11.8 kg < 15 kg) do not. `compliance_check.py` line 101: "restraints: yes" (every unit, 6 directions). |
| DES-08 | Fork openings: `compliance_check.py` measurements table "Opening" column: 256, 700, 546 mm (all > 200 mm). |
| DES-09 | Handholds: sample crates are all forklift (gross > 23 kg). M4 tested a light crate (synthetic 5 kg part); it got handholds. |
| DES-10 | Strength checks: `compliance_check.py` line 99: "74, 51, 35 strength checks, all pass". Every member's load ≤ capacity. Test: `test_strengthen` covers every role's upgrade path. |
| DES-11 | Gross weight: sample Δ +0.03, +0.01, -0.02 kg (< 0.1 kg). |
| BLP-06 | Cut list consistent: `compliance_check.py` line 103: "cut list volume = lumber volume (100%)". |
| BLP-07 | Fastener schedule: 7-10 joints per crate, only nail/screw. |
| Intent hard constraints | Not broken. Wood with nails and screws only (DES-01, DES-02); always a wooden outer crate (design logic, not M4); one part per box (DES-17, M3); foam fills gaps (DES-18, estimated in M4, M5 builds it); packaging modeled (config keys, M3); nothing hardcoded (0 literals); meshes never shown (UI, not M4); local only (DEP-03, not M4). |
| Everything in run 7, section D | Still passes (278 tests green, +65 from run 7). |

### Measurements (sample order; `compliance_check.py` in M4 worktree) (run 10)

pytest 278 passed, ruff clean, traceability 83/94 (+3 from run 7: DES-01, DES-02, DES-10), 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1067.2 kg, USD 6,149.57, design time 142 ms (UI-08 ≤ 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ 0.15, DES-15b) | Void incl. padding (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) | Not on end (DES-05b) | Members (DES-01) | Strength checks pass (DES-10) | Fasteners (DES-02) | Restraints (DES-07) | Cut list = lumber (BLP-06) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 × Machined steel bracket (PART-001) | 2215 × 717 × 355 | 0.564 | 0.573 | 0.01 | 0.33 | 25.0 | forklift | 256 | 414.8 (+0.03) | oversize, overweight | yes | yes | 105 | 74 | 556 | yes | yes |
| 2 — 7 × Long steel shaft (PART-002) | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 368.8 (+0.01) | overweight | yes | yes | 83 | 51 | 584 | yes | yes |
| 3 — 13 × Irregular aluminum housing (PART-003) | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 283.6 (-0.02) | overweight | yes | yes | 67 | 35 | 396 | yes | yes |

---

### Run history (run 10)

| Date | Step | Conflicts | Outcome |
|---|---|---|---|
| 2026-12-15 | M4 — Crate structure, strength and weight | 0 | COMPLIANT |
| 2026-12-14 | M1 — Configuration and data model | 0 | COMPLIANT |
| 2026-12-13 | A14 fix (DES-15b waste beyond padding) | 0 (A14 fixed) | COMPLIANT |
| 2026-12-13 | P0 + Q-22 + Q-18 + A13 (run 5) | 1 (A14) | A14 open |
| 2026-12-13 | P0 + Q-22 (run 4) | 2 (A13, A14) | conflicts |
| 2026-12-13 | P0 + Q-18 (run 3) | 1 (A13) | A13 open |
| 2026-12-13 | P0 post-logging (run 2) | 1 (A13) | A13 open |
| 2026-12-12 | P0 — Rough end-to-end prototype | 1 (A13) | A13 open |


## Run 9 (M3) — 2026-12-15

Stage 5 (requirements validator) for M3 — Packing. Commit `e41cdad` + uncommitted changes (test builder's tests). Branch `feat/m3-packing` in worktree `X:\Development\python\hadrian-m3`, diff base `580e5db` (M2 editor).

**Checked against:** [intent.md](intent.md), [requirements.md](requirements.md) DES-03, DES-04, DES-05 (a, b), DES-06, DES-07, DES-14, DES-15 (a, b), DES-17, [spec.md](spec.md) §4.3 packer steps 1–6, and [plan.md](plan.md) P0 table prototype shortcuts.

**How:** skill [validate-intent-requirements-spec](.claude/skills/validate-intent-requirements-spec/SKILL.md): read the docs, every M3 module (`design/packer.py`, `designer.py`, `structure.py`, `orient.py`, `packaging.py`), and the data model; run `scripts/compliance_check.py` (pytest 168 passed, ruff clean, traceability 80/94, 0 hardcoded numbers); check intent hard constraints; verify spec §4.3 steps against code.

### Summary (run 9)

- **0 conflicts.** The M3 implementation is **COMPLIANT** with the requirements it is scoped to implement.
- **Intent hard constraints:** the eight are **not broken** (wood with nails and screws only; always a wooden outer crate; one part per box; foam fills gaps [estimated, B2]; packaging modeled; nothing hardcoded; meshes never shown; local only).
- **No new questions.** All M3 scope is covered by existing requirements and answered questions (Q-18, Q-22, Q-26).
- **Declared prototype shortcuts (class B):** as listed in plan.md P0 table, unchanged from run 6.
- **Gaps (class C):** DES-03/07 verification (M7 checker), full blocking and member positions (M4), foam cut list (M5), cost-based splitting (M8).
- **Measurements:** all pass (168 tests, ruff clean, 0 hardcoded numbers, 3 crates, baseline respected, waste ≤ 0.15, foam room ≥ 25, not on end, 65 ms design time).

### A. Conflicts open after run 9

**None.**

### B. Declared prototype shortcuts (run 9)

Unchanged from run 6. All are listed in plan.md P0 table and in `designer.py` PROTOTYPE_NOTES:

| # | Rule | Shortcut | Fixed in |
|---|---|---|---|
| B1 | SPL-03…06 | One crate per part ID; no cost-based split, no alternatives. | M8 |
| B2 | DES-18, BLP-05 | Foam is an estimated volume; there is no foam cut list. | M5 |
| B3 | Spec §4.3, plan.md data model row | Simplified design data: `members[]`, `fasteners[]`, `restraints[]` empty until M4; `foam_blocks[]` empty until M5; `alternatives[]` empty until M8. The cut list is `CutPiece` (no positions). | M4, M5, M8 |
| B4 | DES-10 | No strength check yet. | M4 |
| B5 | DES-12 | No independent checker; blueprints published unchecked. | M7, M10 |
| B6 | DES-16, Q-19 | A positive `max_crate_gross_kg` is loaded but not enforced yet. | M8 |

### C. Gaps (run 9)

| Area | Missing | Milestone |
|---|---|---|
| Design | DES-03 (fit) verification: the checker will re-compute that every part envelope lies within the crate's interior | M7 |
| Design | DES-07 full restraint verification: the checker will verify that every face of every unit has contact or a gap ≤ `max_free_gap_mm` with structure, foam or another unit | M7 |
| Design | DES-07 blocking: wooden blocking pieces on all four sides of every heavy box (the packer **spaces** them, structure.py adds blocking **round the group** until M4) | M4 |
| Design | Member positions (`Member.box`) and the six-direction restraint table | M4, M5 |
| Design | Fastener schedule with counts, sizes and where used | M4 |
| Design | Foam cut list with labels, sizes and positions | M5 |
| Design | Strength check (DES-10): beam capacity vs load | M4 |
| Design | Cost-based splitter (SPL-03…06) and alternatives | M8 |
| Design | `max_crate_gross_kg` enforcement (DES-16) | M8 |
| Traceability | 80 of 94 rule IDs have a test; 14 without are the gaps listed in earlier runs | M1–M12 |

All other gaps are as in run 6.

### D. Verified compliant (run 9)

| Rule | Evidence |
|---|---|
| **DES-04** (clearance) | `packer.py` line 18: interior = extent + `foam_min_wall_mm`. Measured: foam room 25.0 mm in every crate. |
| **DES-05(a)** (90° only) | `orient.py` lines 13-20: `orientations` returns permutations of the box dimensions, no other angles. |
| **DES-05(b)** (not on end) | Box: `orient.py` line 20 drops orientations with the longest side vertical (cubes exempt). Crate: `designer.py` lines 46-55 lengthen the crate until height < length, inside and outside. Measured: "not on end: yes" for all 3 crates. |
| **DES-06** (tiers on decks, never on parts) | `packer.py` lines 4-6, 56-62 (Tier data type), 266-284 (layout builds tiers, z0 per tier). `structure.py` lines 115-120 add intermediate decks and bearers for tiers 1+. `designer.py` line 110 `tier_step` = deck + bearer. Data model: `Placement.tier` field (design.py line 70). Every placement has a tier value (0 = bottom). |
| **DES-07** (blocking spacing) | `designer.py` line 105: `gap = blocking_thickness if heavy else 0.0`. `packer.py` line 365: footprints grown by gap in MaxRects; line 240: waste calculation accounts for gap. Blocking pieces: structure.py lines 136-143 add blocking (round the group until M4, per plan.md P0 table: declared shortcut B, not a conflict). |
| **DES-14** (deterministic) | `packer.py` line 19 comment and throughout: sorted inputs, fixed tie-breaks (_q function for float ties), no randomness. Items sorted by mass then key (line 351), by footprint then key (line 362). MaxRects tie-breaks by fixed scores (line 188). Tests confirm same input → same output. |
| **DES-15(a)** (baseline limit) | `packer.py` lines 13-15, 346-348: baseline computed and always included as a candidate. Lines 386-387: layouts with volume > baseline are rejected. `baseline_volume_of` (lines 103-116) and `_baseline_layout` (lines 299-311) compute it correctly (one row, lowest-height orientation, same foam room and spacing). Measured: all 3 crates ≤ baseline (0.560 ≤ 0.573, 0.697 = 0.697, 1.027 ≤ 1.141 m³). |
| **DES-15(b)** (waste cap) | `packer.py` lines 16-17, 388-389: layouts with waste > `max_waste_ratio` are rejected. `_waste` function (lines 229-244) computes waste correctly as (empty floor area scaled to box area, plus space above short boxes) ÷ interior. `designer.py` line 89: waste measured before lengthening (exempt per Q-22). Measured: waste 0.02, 0.00, 0.00 (all ≤ 0.15). |
| **DES-17** (packaging) | `packaging.py` lines 16-39: `pack_part` creates `PackedUnit`. Lines 25-26: inside = envelope + 2 × wrap, outer = inside + 2 × wall. Line 18-23: parts over `box_max_part_kg` rejected with rule DES-17. |
| **Spec §4.3 packer steps 1–6** | Step 1 (packed units): `designer.py` line 103 `pack_part`. Step 2 (tiers, DES-06): `packer.py` lines 4-6, `designer.py` line 110. Step 3 (MaxRects 2D): `packer.py` lines 170-207. Step 4 (candidates, baseline, waste cap): `packer.py` lines 334-391. Step 5 (cost scoring): `designer.py` lines 114-149. Step 6 (interior + foam room): `packer.py` line 286. |
| **CFG-01** (nothing hardcoded) | 0 numeric literals in `design/` and `cost/`. The only constant in `packer.py` is `EPS = 1e-6`, a float tolerance, not a business value. |
| **Intent hard constraints** | Wood with nails and screws only (catalog + `fastener_types`); always a wooden outer crate (every design has a crate); one part per box (`packaging.py`); foam fills gaps (estimated, B2); packaging modeled (mass, area in `PackedUnit`); nothing hardcoded (0 literals); meshes never shown (no rendering in design code); local only (no network). |
| Everything in run 6, section D | Still passes in the full suite (168 tests). |

### Documents against each other and against the code (run 9)

| Check | Result |
|---|---|
| intent → requirements → spec → plan.md → code | Consistent. M3 scope (DES-03/04/05/06 tiers/07 spacing/14/15/17, spec §4.3) is implemented as specified. |
| plan.md M3 row | "Requirements: DES-03, DES-04, DES-05, DES-06 (tiers), DES-15, DES-17" matches the code. DES-06 is scoped to tiers (not full support bearers under every footprint, which is M4); DES-07 is scoped to spacing (not full blocking pieces, which is M4). Both match the brief. |
| plan.md P0 table | Packing row says "one tier" is replaced in M3. The M3 code has tiers (packer.py Tier data type, candidates loop over 1..N tiers, intermediate decks in structure.py). This is correct: the table names the shortcut that **was** in P0 and **is now replaced** in M3. ✓ |
| Spec §4.3 step 2 | "Parts may not rest on parts (DES-06). Height is therefore built as tiers: tier 1 sits on floor bearers. Each higher tier sits on bearers on a plywood intermediate deck carried by cleats on the walls." Code: `packer.py` lines 4-6, `structure.py` lines 115-120. ✓ |
| Spec §4.3 step 4 | "Candidate layouts: 1..N tiers × floor widths. The baseline... is always one of the candidates, and any candidate larger than the baseline is rejected... Any candidate whose waste beyond padding exceeds `max_waste_ratio` is rejected." Code: `packer.py` lines 334-391, loop over `range(1, len(items) + 1)` tiers, baseline at line 347, volume check at 386-387, waste check at 388-389. ✓ |

### Measurements (run 9, sample order; `compliance_check.py`)

pytest 168 passed, ruff clean, traceability 80/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg → 3 crates, 1047.2 kg, USD 5587.64, design time 65 ms (UI-08 ≤ 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste (≤ 0.15) | Void (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Exact | Not on end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 1396 × 1130 × 355 | 0.560 | 0.573 | 0.02 | 0.32 | 25.0 | forklift | 462 | 407.5 (-0.04) | overweight | yes | yes |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 355.6 (+0.02) | overweight | yes | yes |
| 3 — 13 housings | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 284.1 (+0.01) | overweight | yes | yes |

**Notable changes from run 6:**
- Crate 1 (brackets): interior 1396 × 1130 × 355 (was 3580 × 444 × 355). Now a 4×3 grid, 1 tier instead of 1 × 13 single row. Waste 0.02 (2 empty slots out of 15). Gross 407.5 kg (was 401.1), cost $1,801 (was $2,021). **More compact.**
- Crate 2 (shafts): unchanged (1614 × 1606 × 269, side-by-side, waste 0.00).
- Crate 3 (housings): interior 1490 × 1296 × 532 (was 2066 × 1008 × 532). Now a 3×3 grid with 1 empty slot, waste 0.00. Gross 284.1 kg (was 302.1), cost $1,668 (was $2,029). **More compact.**
- **Total:** 1047.2 kg (was 1058.9), $5,587.64 (was $6,071.22). **Savings: 11.7 kg, $483.58.**

The new packer with tiers and MaxRects found more efficient layouts for the brackets and housings. All measurements pass.


### Run history (updated)

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 1 | 2026-12-13 | P0 + M0 (commit `adc22dc`), [log #34](Phase_1_BUILD_LOG.md#entry-34) | 9 (A1–A9) | Reported. Maxine approved fixing. |
| 2 | 2026-12-13 | After fixing A1–A9, [log #36](Phase_1_BUILD_LOG.md#entry-36) | 2 new (A10, A11); A1–A9 fixed | Maxine approved fixing A10–A11 (log #37). |
| 3 | 2026-12-13 | After fixing A10–A11, [log #37](Phase_1_BUILD_LOG.md#entry-37) | 1 new (A12); A10–A11 fixed | Awaiting Maxine's approval to fix A12. Q-15 still needs a decision. |
| 4 | 2026-12-14 | P0 + M0 + fixes, commit `53c3131` + uncommitted ([log #46](Phase_1_BUILD_LOG.md#entry-46) to [#48](Phase_1_BUILD_LOG.md#entry-48), test builder's 138 tests) | 1 new (A13); A12 fixed | CONFLICTS FOUND. Awaiting Maxine's approval to fix A13. Q-18 and Q-19 raised. |
| 5 | 2026-12-14 | After the A13 fix, commit `53c3131` + uncommitted ([log #53](Phase_1_BUILD_LOG.md#entry-53), 180 tests) | 1 new (A14, DES-15(b)); A13 fixed | CONFLICTS FOUND. Awaiting Maxine's decision on Q-20 and Q-21. Q-19 is now a declared shortcut (B5). |
| 6 | 2026-12-13 | A14 fix (Q-22 answered, [log #67](Phase_1_BUILD_LOG.md#entry-67)), commit `67dead2` + uncommitted, 197 tests | 0; A14 fixed | **COMPLIANT.** No open conflicts. Q-20 and Q-21 superseded by Q-22. |
| 7 | 2026-12-14 | M1 editor, branch `feat/m1-config-model` | 0 | **COMPLIANT** (not merged yet). |
| 8 | 2026-12-15 | M2 editor, branch `feat/m2-intake` | 0 | **COMPLIANT** (not merged yet). |
| 9 | 2026-12-15 | M3 editor, branch `feat/m3-packing`, commit `e41cdad` + uncommitted (test builder's tests) | 0 | **COMPLIANT.** Packer with tiers, MaxRects, baseline limit, waste cap. No new questions. |

---

## Run 8 (2026-12-14)

M2 — Order intake and geometry (plan.md). Requirements checked: **ORD-01..09** (manifest loading, validation, path confinement, GLB checking, order lines, stable ID, mass from mass_kg), **ORD-10** (F: OrderSource interface), **NFR-07** (clear error messages).

### Summary (run 8)

- **0 conflicts.** M2 is **COMPLIANT**. Every M2 requirement (ORD-01..09, NFR-07, ORD-10) is correctly implemented.
- **No intent hard constraints broken.** M2 deals with order intake only; it does not touch structure, design, packaging or display, so the intent's hard constraints (wood and fasteners only, wooden outer crate, one part per box, foam fills gaps, packaging modeled, nothing hardcoded, meshes never shown, local only) remain satisfied. CFG-01 check: 0 hardcoded numbers.
- **All measurements pass:** pytest 256 passed (+76 from run 6, all M2 tests), ruff clean, traceability 80/94, 0 hardcoded numbers. Sample order: 9 lines, 33 parts, 621.9 kg → 3 crates, 1058.9 kg, USD 6,071.22, design time 7 ms (UI-08 ≤ 30 s: ok). All three crates pass their checks.
- **B and C sections:** no changes from run 6. M2 does not affect the existing P0 shortcuts (B1–B5) or the gaps for future milestones.
- **No new questions.** No ambiguities found.

### A. Conflicts open after run 7

**None.** M2 introduces no new conflicts.

### M2 validation details

| Requirement | What the docs require | What M2 implements | Compliant? |
|---|---|---|---|
| **ORD-01** | Manifest location from config key `manifest_path`; user not asked for a file | `ManifestFileSource.__init__` takes `settings.manifest_path` (line 67 in `manifest_file.py`). | ✓ |
| **ORD-02** | Single button (N/A for M2: web layer) | — | — |
| **ORD-03** | Manifest validated; errors name part and field | Pydantic `_Manifest` model validates schema; errors caught in lines 82-97 and formatted by `_fail()` function (lines 55-62) with part ID and field name. Fixtures test every missing/invalid field. | ✓ |
| **ORD-04** | Model path confined to manifest folder | Lines 116-122: `model_path.is_relative_to(base)` check; `IntakeError` with code `model_path_outside_manifest` on failure. Fixtures `dotdot_path` and `etc_hosts_path` test this. | ✓ |
| **ORD-05** | GLB bounds match `dimensions_mm` within ±1 mm per axis | Lines 128-138: checks both sorted sizes and axis-by-axis order (spec §4.2 clarifies this). Tolerance from `settings.design.geometry_tolerance_mm` (default 1.0 mm). Fixtures `wrong_scale`, `wrong_dimension`, `swapped_axes` test this. | ✓ |
| **ORD-06** | Every `suggested_quantities` value becomes a line; missing list → 1 | Lines 149-160: iterates over `suggested_quantities` if present, else uses `default_quantity_if_missing` from config (default 1). Fixtures `missing_list` and `empty_list` test this. | ✓ |
| **ORD-07** | P.O. and customer from config, labeled assumed | Lines 162-173: reads `cfg.po_number` and `cfg.customer`, adds them to `assumed_fields`. | ✓ |
| **ORD-08** | Stable order ID | Lines 163-166: SHA-256 of canonical JSON + po_number + customer → `ORD-` + first 10 hex chars. Same inputs → same ID. | ✓ |
| **ORD-09** | Mass from `mass_kg`, never computed | Line 144: `mass_kg=mp.mass_kg` directly. Fixture `mass_vs_density` has density that would give different mass; the supplied mass_kg is used. | ✓ |
| **ORD-10** (F) | OrderSource interface; design depends only on Order model | `ManifestFileSource` implements the `OrderSource` protocol (spec §4.2). The `load()` method returns an `Order`. Future-ready for API-based intake. | ✓ |
| **NFR-07** | Errors specific and actionable, naming part/field | Every error from `_fail()` names the field and, where applicable, the part ID. Examples: `"part PART-002: dimensions_mm: Input should be greater than 0"`. Fixtures test this. | ✓ |

### Additional validations

| Check | Result |
|---|---|
| **Duplicate part IDs** | Rejected (line 113-114), though not explicitly in requirements. Good additional validation. |
| **Empty parts list** | Rejected by `min_length=1` in `_Manifest` model (line 52). Sensible validation. |
| **Path safety** | Python 3.9+ `is_relative_to()` used; spec requires Python ≥ 3.10, so this is safe. |
| **Validation strictness** | Pydantic `Strict` types reject wrong-type inputs (e.g., `"21.5"` string for a number). Exceeds requirements in a good way. |
| **Quantity validation** | Quantities < 1 rejected (lines 154-159). Fixtures `quantity_zero` and `quantity_fraction` test this. |
| **Schema version** | Major version "1" required (lines 98-105); version "2.0" rejected. Fixture `schema_version_2` tests this. |
| **Model file exists** | Checked (line 123-124). Fixture `model_missing` tests this. |
| **GLB loads** | Errors caught and reported (lines 13-21 in `geometry.py`). Fixture `not_a_glb` tests this. |

### B. Declared prototype shortcuts (run 8)

No changes from run 6. M2 does not affect:
- B1: cut list without positions until M4
- B2: foam estimate until M5
- B3: empty members/fasteners/restraints until M4/M5
- B4: tier 0 for all until M3
- B5: `max_crate_gross_kg` not enforced until M8

### C. Gaps (run 8)

No changes from run 6. M2 is intake only; design and blueprint gaps remain as documented in earlier runs.

### Documents against each other and against the code (run 8)

| Check | Result |
|---|---|
| **intent.md → requirements.md ORD-01..09** | Consistent. Intent's "click a button, order loads" maps to ORD-01..09. |
| **requirements.md → spec.md §4.2** | Consistent. Spec §4.2 describes the implementation in detail. The axis-by-axis + sorted check for ORD-05 is clarified in the spec and correctly implemented. |
| **plan.md M2** | Done. `scripts/make_fixtures.py` exists; `intake/manifest_file.py` and `intake/geometry.py` implement the requirements; fixtures in `tests/fixtures/good/` and `tests/fixtures/bad/` cover the cases. |
| **config keys M2 uses** | Present in M1's config: `order.default_quantity_if_missing` (line 18 in `config.toml`), `design.geometry_tolerance_mm` (line 40). |

### D. Verified compliant (run 8)

| Rule | Evidence |
|---|---|
| **ORD-01..09, ORD-10, NFR-07** | Table above; all compliant. |
| **Sample order** | Loads as 9 lines, 33 parts, 621.9 kg (requirements Appendix B). |
| **Fixtures** | `scripts/make_fixtures.py` generates 9 good and 25 bad cases. Each bad case tests a specific validation and expects a named error. All pass. |
| **CFG-01** | 0 hardcoded numbers (compliance check). |
| **Intent hard constraints** | Not applicable to M2 (intake only). No design, structure or display code changed. The existing checks from run 6 still hold. |
| **pytest, ruff, traceability** | 256 passed (+76 M2 tests), ruff clean, 80/94 requirements covered (14 gaps for M3..M12). |
| **Measurements** | Sample order result unchanged from run 6: 3 crates, correct masses, all checks pass. |

### Measurements (run 8, sample order; `PYTHONPATH=src ../Hadrian-Shipping-Crate-Designer/.venv/Scripts/python scripts/compliance_check.py`)

pytest 256 passed, ruff clean, traceability 80/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1058.9 kg, USD 6,071.22, design time 7 ms (UI-08 ≤ 30 s: ok). Result: **all measurements pass**.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste (≤ 0.15) | Void (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Exact | Not on end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 3580 × 444 × 355 | 0.564 | 0.573 | 0.00 | 0.33 | 25.0 | forklift | 1688 | 401.1 (+0.02) | oversize, overweight | yes | yes |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 355.6 (+0.02) | overweight | yes | yes |
| 3 — 13 housings | 2066 × 1008 × 532 | 1.108 | 1.141 | 0.06 | 0.24 | 25.0 | forklift | 402 | 302.1 (-0.06) | oversize, overweight | yes | yes |

---

## Run 7 (2026-12-14)

**M1 — Configuration and data model** (requirements CFG-01...06, DEP-05). Diff base: `94b8b2c` (branch `fix/a14-waste-ratio`).

### Summary (run 7)

- **0 conflicts.** M1 is COMPLIANT.
- **Intent:** the eight hard constraints are **not broken**. No requirement is contradicted.
- **Documents:** spec §3 and §4.1 were updated correctly to describe the new M1 types and config keys. plan.md P0 table "Data model" row updated to declare the prototype shortcuts. requirements.md unchanged (correctly: M1 implements existing requirements, doesn't add new ones).
- **Prototype shortcuts:** all declared in plan.md P0 table and spec §3 comment. `members[]`, `fasteners[]`, `restraints[]` empty until M4; `foam_blocks[]` empty until M5; `alternatives[]` empty until M8; tier=0 until M3.
- **All measurements pass:** pytest 230 passed (213 unit + 17 integration), ruff clean, traceability 80/94, 0 hardcoded numbers, sample order 3 crates / 1058.9 kg / USD 6,071.22 / 7 ms (UI-08 ≤ 30 s: ok).
- **No new questions.** Q-27 remains the next free number.

### A. Conflicts (run 7)

**None.**

### B. Declared prototype shortcuts (run 7)

B1 to B5 as in run 6, unchanged. The M1 data-model shortcuts are correctly declared:
- B6 (implicit in B1–B4): `CrateDesign.members[]`, `fasteners[]`, `restraints[]` are empty until M4 (plan.md P0 table "Data model" row; spec §3 PROTOTYPE comment lines 127–129).
- B7: `CrateDesign.foam_blocks[]` is empty until M5 (same).
- B8: `Design.alternatives[]` is empty until M8 (same).
- B9: `Placement.tier` is 0 for all placements until M3 (plan.md P0 table "Packing" row; spec §4.3 step 2 says "One tier only" in P0, replaced in M3).

### C. Gaps (run 7)

As in run 6. M1 closes the config and data-model gaps from run 6's list. New M1 requirements (CFG-01...06, DEP-05) are now covered (traceability: 80/94, +0 from run 6 because M1 requirements were already tested in earlier runs and re-tested in M1).

### Documents against each other and against the code (run 7)

| Check | Result |
|---|---|
| intent.md, requirements.md, spec.md | Consistent. requirements.md unchanged (M1 implements existing requirements). spec §3 updated with every M1 type (Orientation with perm and label, Member, FoamBlock, Fastener, Restraint, Lift, PackedUnit.mass_kg computed field, Placement.orientation/tier/blocked, CrateDesign.members/foam_blocks/fasteners/restraints/lift/lumber_volume_m3, Design.chosen_split/alternatives/notes/costs). spec §4.1 updated (every key required; assumed_values includes catalog; unit extraction explained; allowable_udl_kg_per_m_at_1m added to lumber catalog). |
| plan.md P0 table | Updated "Data model" row declares the M1 prototype shortcuts (members/fasteners/restraints empty until M4, foam_blocks empty until M5, alternatives empty until M8, tier 0 until M3). |
| Config keys | config/crate_config.toml has every requirements Appendix A key plus the spec §4.1 extras (log_dir, ui_time_limit_s, checker_grid_mm, geometry_tolerance_mm, lateral_load_factor_g, fastener_mass_kg_per_crate_m2, exhaustive_split_max_parts, [structure] group, lumber_catalog with allowable_udl_kg_per_m_at_1m). All 110 assumed values listed (8 lumber items × 7 fields + 55 config keys). |
| CFG-01 no hardcoded values | 0 numeric literals in design/ and cost/ beyond the allowed set (0, 1, 2, 3, 4, 12, 60, 100, 1000, 1e6, 1e9, 1e-6, 1e-9). Every business value comes from config. |
| CFG-03 error messages | Missing key, wrong type, out-of-range value, duplicate lumber ID, structure item not in catalog: all stop startup with "config error: <dotted.key>: <reason>". |
| CFG-05 assumed_values() | Returns 110 rows (order, cost, design, structure, materials, packaging sections + 8 lumber items). Unit extracted from key name ("USD/ft²", "kg/m²", "kg/m at 1 m span"). |
| DEP-05 paths relative to config file | manifest_path, blueprint_dir, log_dir, orders_dir resolve against the config file's folder, not cwd. |
| All spec §3 types frozen | Orientation, Envelope, PackedUnit, Part, OrderLine, Order, Placement, Member, CutPiece, FoamBlock, Fastener, Restraint, Lift, CrateDesign, CrateCost, SplitOption, Design: all pydantic models with frozen=True. Mutations raise ValidationError. |
| orientation_of correctness | The 6 rotation labels (R0, Z90, X90, Y90, Y90Z90, X90Z90) cover every 90° permutation of (l, w, h). perm[i] = index into dims for crate axis i. Computed by hand and verified with all 6 test cases. Tolerance 1e-6 for float equality. |

### D. Verified compliant (run 7)

| Rule | Evidence |
|---|---|
| CFG-01 (every assumed value in config) | 0 hardcoded numbers (compliance_check.py); `test_every_config_key_is_required_no_defaults` removes each major key and confirms loading fails; `test_no_hardcoded_numbers_in_design_or_cost` (AST scan). |
| CFG-02 (CRATE_CONFIG override) | `test_crate_config_env_var_overrides_default` (existing). |
| CFG-03 (validation at startup, key named) | `test_every_config_key_is_required_no_defaults`, `test_config_error_messages_start_with_config_error_prefix`, `test_non_string_runtime_path_does_not_crash`, `test_main_exits_with_code_2_on_config_error`, `test_duplicate_lumber_catalog_id_rejected`. |
| CFG-04 (changing config changes outcome) | `test_doubling_material_cost_per_sqft_doubles_material_line`, `test_changing_oversize_length_makes_surcharge_appear_or_disappear`, `test_changing_packaging_costs_changes_total`. |
| CFG-05 (config hash and assumed values) | Config hash = 32a0749fcf97 (SHA-256 first 12 hex); `test_assumed_values_include_new_m1_keys` checks new keys appear with units; `test_unit_of_extracts_unit_from_key_name`. |
| CFG-06 (all Appendix A keys) | `test_config_file_has_all_appendix_a_keys_plus_spec_additions`, `test_new_m1_lumber_items_1x6_and_2x6_in_catalog`. |
| DEP-05 (no hardcoded paths) | Paths resolve against config file folder (config.py lines 253–255); `test_manifest_path_is_relative_to_config_file` (existing). |
| All spec §3 types correct | `test_full_design_json_round_trip` serializes and round-trips a complete Design with all M1 types (Orientation, Placement with orientation/tier, Member, FoamBlock, Fastener, Restraint, Lift, PackedUnit.mass_kg computed, CrateDesign with all new fields, Design.chosen_split/alternatives/costs); `test_orientation_of_*` (10 tests). |
| DES-05 orientations | `test_orientation_of_all_six_turns_cover_every_permutation`, `test_orientation_of_raises_on_non_turn`. |
| Intent hard constraints | Not broken. Wood with nails and screws only (fastener_types in config); always a wooden outer crate (design logic, not M1); one part per box (DES-17, packaging.py, not M1); foam fills gaps (DES-18, estimated in P0, M5 builds it); packaging modeled (config has all DES-17/DES-18/CST-11 keys); nothing hardcoded (0 literals); meshes never shown (UI, not M1); local only (DEP-03, not M1). |
| Everything in run 6, section D | Still passes (230 tests green). |

### Measurements (run 7, sample order; `.venv/Scripts/python scripts/compliance_check.py`)

pytest 230 passed, ruff clean, traceability 80/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1058.9 kg, USD 6,071.22, design time 7 ms (UI-08 <= 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ 0.15, DES-15b) | Void incl. padding (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) | Not on end (DES-05b) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 × Machined steel bracket (PART-001) | 3580 × 444 × 355 | 0.564 | 0.573 | 0.00 | 0.33 | 25.0 | forklift | 1688 | 401.1 (+0.02) | oversize, overweight | yes | yes |
| 2 — 7 × Long steel shaft (PART-002) | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 355.6 (+0.02) | overweight | yes | yes |
| 3 — 13 × Irregular aluminum housing (PART-003) | 2066 × 1008 × 532 | 1.108 | 1.141 | 0.06 | 0.24 | 25.0 | forklift | 402 | 302.1 (-0.06) | oversize, overweight | yes | yes |

---

## Run 6 (2026-12-13)

Re-run after Q-22 answered (Maxine, log #67): DES-15(b) now limits **waste beyond padding** (empty grid slots × box volume ÷ interior volume before lengthening) to `max_waste_ratio` = 0.15, replacing `max_void_ratio` 0.60. Foam room, blocking gaps, bearer and end foam are required padding, not waste. Probe script: `/tmp/probe6.py` (not part of the repo).

### Summary (run 6)

- **A14 is FIXED** (proof below). The packer now rejects layouts with waste beyond padding over `max_waste_ratio` (0.15). Waste is computed correctly as (empty slots × box volume) ÷ interior volume. The sample order's waste is 0.00, 0.00, 0.06. Small parts work (100mm cube: void 0.64, waste 0.00). No leftover `max_void_ratio` references in code or config.
- **No new conflicts.** 0 open conflicts after the A14 fix.
- **Intent:** the eight hard constraints are **not broken**. All requirements pass.
- **Q-20 and Q-21** are superseded by Q-22 (documented in Questions for Maxine.md). Q-19 remains a declared P0 shortcut (B5).
- All measurements pass: pytest 197 passed, ruff clean, traceability 80/94, 0 hardcoded numbers. No new questions.

### A. Conflicts open after run 6

**None.** A14 from run 5 is fixed.

### A14: now fixed (proof)

| Check | Result |
|---|---|
| Config | `max_waste_ratio = 0.15` in `config/crate_config.toml` line 36 (DES-15(b), Q-22). `max_void_ratio` removed. |
| Code | `packer.best_grid` line 83-85: rejects layouts with `waste > max_waste_ratio + EPS`. `designer._crate` line 87: stores `waste_ratio` from grid, measured before lengthening. No "void" references in src/ or config/. |
| Data model | `CrateDesign.waste_ratio` field (model/design.py line 92) with correct comment. |
| Docs | requirements.md DES-15(b) and Appendix A line 238; spec.md §4.3 step 4 line 191, Appendix A line 443, O-10 line 514; plan.md P0 Packing row line 32. All reference `max_waste_ratio` and waste beyond padding. |
| Questions | Q-20 status: superseded by Q-22. Q-21 status: superseded by Q-22. Q-22 status: Answered (a). |
| Tests | tests/unit/test_waste_ratio.py (stage 3 passed); test-reports/A14-waste-ratio-tests.md and A14-waste-ratio-test-validation.md (stage 4 passed). |
| Measurements | compliance_check.py lines 92-96, 110-118, 167: measures and validates waste ≤ `max_waste_ratio`. Sample order: crate 1 waste 0.00, crate 2 waste 0.00, crate 3 waste 0.06. All ≤ 0.15. |
| Independent probe | `/tmp/probe6.py`: verified waste = (empty slots × box volume) ÷ interior; packer enforces max_waste_ratio; small part (100mm cube) has void 0.64 but waste 0.00 (padding doesn't count). All tests pass. |
| Blueprint | Line 62 of blueprint.html.j2: displays "Waste beyond padding: X% (limit Y%)" correctly. |

The void ratio (whole interior including padding) is still computed by `compliance_check.py` for information (line 109), but is no longer limited. Small parts that have high void due to fixed padding (25mm foam room, 34mm packaging, 38mm bearer) now work because only the **empty slots** count as waste, not the padding.

### B. Declared prototype shortcuts (run 6)

B1 to B5 as in run 5. No changes.

### C. Gaps (run 6)

As in run 5. No changes.

### Documents against each other and against the code (run 6)

| Check | Result |
|---|---|
| intent, requirements, spec | All use "waste beyond padding" and `max_waste_ratio`. No `max_void_ratio` in source code or config. Leftover `max_void_ratio` references only in crossed-out text (requirements open item 5), historical logs, and test reports. |
| Appendix A keys | requirements Appendix A line 238 and spec Appendix A line 443 match config/crate_config.toml line 36: `max_waste_ratio = 0.15`. |
| DES-15(b) | requirements line 99, spec §4.3 step 4 line 191, packer.py lines 9-12 and 83-85, designer.py line 87, compliance_check.py lines 110-118: all consistent. |
| Q-20, Q-21, Q-22 | Questions for Maxine.md lines 229, 241, 254: all correctly updated. |

### D. Verified compliant (run 6)

| Rule | Evidence |
|---|---|
| DES-15(b) | Probe: waste calculated as (empty slots × box volume) ÷ interior; packer rejects layouts over 0.15; sample crates 0.00, 0.00, 0.06. Test suite green (197 passed). |
| CFG-01 | 0 hardcoded numbers; `max_waste_ratio` in config only. |
| Intent hard constraints | Not broken (wood with nails and screws only; always a wooden outer crate; one part per box; foam fills gaps; packaging modeled; nothing hardcoded; meshes never shown; local only). |
| Everything in run 5, section D | The full suite is green (197 passed, +17 from run 5). |

### Measurements (run 6, sample order; `.venv/Scripts/python scripts/compliance_check.py`)

pytest 197 passed, ruff clean, traceability 80/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1058.9 kg, USD 6,071.22, design time 7 ms (UI-08 <= 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste (≤ 0.15) | Void (info) | Foam room (≥ 25) | Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Exact | Not on end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 3580 × 444 × 355 | 0.564 | 0.573 | 0.00 | 0.33 | 25.0 | forklift | 1688 | 401.1 (+0.02) | oversize, overweight | yes | yes |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 355.6 (+0.02) | overweight | yes | yes |
| 3 — 13 housings | 2066 × 1008 × 532 | 1.108 | 1.141 | 0.06 | 0.24 | 25.0 | forklift | 402 | 302.1 (-0.06) | oversize, overweight | yes | yes |

Total outer sizes: 3642 × 506 × 544, 1676 × 1668 × 458, 2128 × 1070 × 721. Each is lower than long, inside and outside.

---

## Run 5 (2026-12-14)

Re-run after the approved fix for A13 (Maxine, log #53: Q-18 = (b), Q-19 = keep default (a)). Probe script: `/tmp/probe/probe5.py` (not part of the repo).

### Summary (run 5)

- **A13 is fixed** (proof below). 0 of 2,996 probe crates stand on end inside or outside; 0 packed units stand on their longest side (cubes exempt); DES-15(a) holds for every crate once `lengthened_mm` is taken off; DES-04 foam room is at least 25 mm everywhere; no overlaps; the parts are centred in the added length.
- **1 new conflict: A14 (DES-15(b), void ratio).** The void ratio is not enforced by the code (only measured by `compliance_check.py`), and Q-18 exempted the added length from DES-15(a) only, not from (b). Result: 43 probe crates are over `max_void_ratio` (0.60) **only because of the lengthening**, and a further 507 are over it with no lengthening, or even before it (small parts, see below). **None of the sample-order crates, and none of the sample-part probes (PART-001/002/003 at x1 to x8), is over.** See A14 and Q-20, Q-21.
- **Intent:** the eight hard constraints are **not broken**. The intent line "nothing rectangular is ever shipped standing on end: not a part's box and not a crate" is now **kept** in every probe case.
- **Q-19** is a declared P0 shortcut now (plan.md P0 table "Weight cap" row, and a PROTOTYPE note in `designer.py` that the blueprint prints): class B, not a conflict.
- All measurements pass: pytest 180 passed, ruff clean, traceability 79/94, 0 hardcoded numbers. New questions: Q-20, Q-21.

### A. Conflicts open after run 5

| # | Rule | What the docs say | What the code does | Fix |
|---|---|---|---|---|
| A14 | **DES-15(b)** (void ratio) with **DES-05(b)** and Q-18 | DES-15(b): "the void ratio ... shall not exceed `max_void_ratio` (default 0.60)". DES-15(a) alone says "Length added only to meet DES-05(b) is not counted against this cap (Q-18)". (b) has no such exemption. Spec §4.3 step 4 and the packer docstring speak of the size cap only; nothing in the docs says what happens when (b) cannot hold. | `designer._crate` lengthens the crate whenever the height is not below the length, and nothing reads `max_void_ratio` (only `config.py` loads it; `compliance_check.py` measures it for the three sample crates). Probe: 550 of 2,996 crates are over 0.60 (max 0.92). 43 are over only because of the lengthening (e.g. one 150 mm cube, 0.54 before, 0.61 after; one 100 x 50 x 200 pair at 14 kg: 0.57 before, 0.63 after). 155 more were already over before the lengthening and the lengthening made it worse. 352 are over with no lengthening at all (parts about 100 mm and smaller in every dimension, where the 25 mm foam room, 34 mm packaging and the bearer are a large share of a small crate; also one-off cases up to a 600 mm longest side). | Decision for Maxine (Q-20, Q-21): exempt the added length from DES-15(b) as well as (a), and say what happens for small parts (an exemption, a higher `max_void_ratio`, or fail under DES-16). Fix is a document change (needs approval), then a test and a measurement across small parts. Not fixed here. |

The sample order is not affected: void 0.33, 0.33, 0.24 with `max_void_ratio` 0.60. Why this is a conflict and not a gap: DES-15(b) is a "shall" with a Verify line that says "for every crate in the reference scenario and in the synthetic fixtures", the docs give no exemption, and the code publishes crates that break it. It is also a change of behaviour that Maxine's Q-18 answer did not cover.

### A13: now fixed (proof)

| Check (probe, `design_order` on synthetic orders) | Result |
|---|---|
| Crates probed | 2,996 (85 shapes x masses 0.5, 5, 14, 16, 29 kg x quantities 1, 2, 3, 4, 5, 8, 12, plus PART-001/002/003 alone at x1 to x8). Shapes: cubes and near-cubes (a, a+1, a+10) at 50, 100, 150, 200, 300, 400, 600 mm; long, flat, thin and mixed boxes; sizes 50 to 600 mm; all three sample parts. |
| `DesignError` raised | 0 (before the fix, lone cubes and near-cubes failed with rule DES-05) |
| Crate on end, **inside** (H >= L) | 0 |
| Crate on end, **outside** (outer height >= outer length) | 0 (before: 208 of 2,452 in run 4) |
| Packed unit with longest side vertical (cubes exempt) | 0 |
| Packed-unit size is a permutation of the DES-17 packed size | all |
| Overlapping units | 0 |
| Crates that needed lengthening | 353; the length added was 27 to 145 mm; parts are centred (equal end foam) for every light crate |
| DES-15(a): (interior length - `lengthened_mm`) x W x H <= baseline | 0 failures. I recomputed the baseline independently (one row, lowest-height orientation, 25 mm foam room, 38 mm bearer, blocking gap for units over 15 kg); it equals `baseline_volume_m3` for every crate. |
| DES-15(a) **without** discounting the lengthening | 324 of the lengthened crates would exceed the baseline, so the exemption is needed and is used as Q-18 says |
| DES-04 foam room (min of the five faces) | at least 25.0 mm in every crate |
| Sample single parts | PART-001 x1: 487 x 304 x 355 inside, 549 x 366 x 544 outside, +43 mm added. PART-003 x2: 664 x 529 x 532 inside, 726 x 591 x 721 outside, +38 mm added. PART-002 x1/x2 and PART-003 x1 and PART-001 x2: no lengthening needed. All lower than long. |

Margin note: PART-003 x2 is 721 mm high and 726 mm long outside, so it passes by 5 mm (the `foam_cut_increment_mm` that the loop adds). That meets "lower than long". It is a valid result, not a conflict.

### The void-ratio probe (DES-15(b))

| Group | Crates | Over 0.60 |
|---|---|---|
| All probes | 2,996 | 550 (max 0.923, a 50 mm cube alone) |
| Lengthened crates | 353 | 198 over: 43 over **only** because of the lengthening; 155 over before it too |
| Not lengthened | 2,643 | 352 over (all have a longest part side up to 600 mm, but a smallest side of 100 mm or less) |
| Sample parts PART-001/002/003 at x1 to x8 | 21 | **0** |
| Sample order (3 crates) | 3 | **0** (0.33, 0.33, 0.24) |

### B. Declared prototype shortcuts (run 5)

B1 to B4 as before. **New: B5, `max_crate_gross_kg` (DES-16, Q-19).** A positive cap is loaded and validated but not enforced until M8. It is listed in plan.md's P0 shortcut table ("Weight cap" row) and in the blueprint's PROTOTYPE notes (`PROTOTYPE_NOTES` in `designer.py`), so it meets class B. It was a gap in run 4; it moves to B now that it is declared.

### C. Gaps (run 5)

As in run 4. `max_crate_gross_kg` is now B5. `compliance_check.py` now measures DES-05(b) (new column) and DES-15(a) without the lengthening, which closes the run 4 scripts gap.

### Documents against each other and against the code (run 5)

| Check | Result |
|---|---|
| intent "never on end" -> DES-05(b) -> spec §4.3 step 3 and O-9 -> plan P0 "Packing" row -> code | Consistent. DES-05(b) and DES-15(a) carry the Q-18 text; O-9 describes the loop, `lengthened_mm`, the centring and the DES-15(a) measurement exactly as the code does; plan.md lists the lengthening and the weight-cap shortcut. |
| Spec §4.3 step 3 and step 6 | Step 3 only says "layouts whose crate is lower than it is long are preferred". The lengthening (and the extra foam at the ends) is described only in O-9. Not a conflict, since O-9 is the spec's record of it. Suggest adding one sentence to step 3 when the spec is next edited. |
| Spec §3 data model | `CrateDesign` does not list `lengthened_mm`; O-9 names it. Same remark: documented in O-9. |
| DES-15 Verify and the new exemption | The exemption is in (a) only. This is the source of A14. |
| Q-18 and Q-19 entries | Status Answered with the answer text; they match the docs and the code. |
| Intent text | Unchanged; "Nothing rectangular ships on end: not a part's box and not a crate" is now kept. |

### D. Verified compliant (run 5)

| Rule | Evidence |
|---|---|
| DES-05(a), (b) | The probe above; `orient.py`; `designer._crate` loop (each pass adds the shortfall plus one cut increment to the length and nothing to the height, so it ends). |
| DES-15(a) | Independent recomputation of the baseline for 2,996 crates. |
| DES-04 | Probe, at least 25 mm on every face. |
| Intent hard constraints (wood with nails and screws only; always a wooden outer crate; one part per box; foam fills gaps (estimated, B4); packaging modeled; nothing hardcoded; meshes never shown; local only) | No change in the code for any of them; 0 numeric literals in `design/` and `cost/`; the lengthening uses `foam_cut_increment_mm` from config. |
| CFG-01 | `compliance_check.py`: 0 hardcoded numbers. |
| Everything in run 4, section D | The full suite is green (180 passed). |

### Measurements (run 5, sample order; `.venv/bin/python scripts/compliance_check.py`)

pytest 180 passed, ruff clean, traceability 79/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1058.9 kg, USD 6,071.22, design time 5 ms (UI-08 <= 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | m3 | Baseline m3 (DES-15a) | Void (<= 0.6) | Foam room (>= 25) | Lift | Opening | Gross kg (DES-11 delta) | Surcharges | Exact | Not on end |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 - 13 brackets | 3580 x 444 x 355 | 0.564 | 0.573 | 0.33 | 25.0 | forklift | 1688 | 401.1 (+0.02) | oversize, overweight | yes | yes |
| 2 - 7 shafts | 1614 x 1606 x 269 | 0.697 | 0.697 | 0.33 | 25.0 | forklift | 700 | 355.6 (+0.02) | overweight | yes | yes |
| 3 - 13 housings | 2066 x 1008 x 532 | 1.108 | 1.141 | 0.24 | 25.0 | forklift | 402 | 302.1 (-0.06) | oversize, overweight | yes | yes |

Note: `compliance_check.py` measures only the three sample crates, so it would not catch A14; the probe above does.

## Run 4 (2026-12-14)

### Summary (run 4)

- **A12 is fixed** (proof below).
- **1 new conflict: A13.** DES-05(b) says every crate is lower than it is long, **inside and outside**. The code checks the **inside only**. Some crates stand on end outside. None of the three sample crates does, but a crate holding one PART-001 (506 × 366 × 544 mm outside) or two PART-003 (688 × 591 × 721 mm) does.
- **Intent:** the eight hard constraints from the skill's list are **not broken**. But the intent's new line "nothing rectangular is ever shipped standing on end: not a part's box and not a crate" (success section, log #48) **is broken** by A13 in those cases.
- **`max_crate_gross_kg` is loaded but no design code reads it:** classed as a **gap (C), M8**, not a conflict (see C below and Q-19).
- All measurements pass. New questions: Q-18, Q-19 (added at the end of Questions for Maxine.md).

### A. Conflicts open after run 4

| # | Rule | What the docs say | What the code does | Fix |
|---|---|---|---|---|
| A13 | **DES-05(b)**, intent "What success looks like" (log #48, Q-17) | "every crate shall be **lower than it is long, inside and outside**. If no layout allows this, the part fails under DES-16." Test: "every crate's height is below its length." | `design/packer.py` `best_grid` rejects a layout only when the **interior** height `lz >= lx`. The outer size is built later in `structure.build` (adds skid or runner, deck, lid and cleat: about +190 mm of height but only +62 mm of length), and nothing checks it. Measured with synthetic orders: 208 of 2,452 designs had outer height >= outer length (for example 400 × 350 × 330 mm, 20 kg: interior 484 × 414 × 447, outer 546 × 476 × 636). Sample parts alone: PART-001 ×1 = 506 × 366 × 544; PART-003 ×2 = 688 × 591 × 721. The new tests only check the three sample crates, so they miss this. | Make the packer or designer test the **outer** height against the outer length (using the crate base, deck and lid from `structure`) and raise `DesignError(rule="DES-05")` when no layout passes. Add a test with a crate that is lower than long inside but not outside. If the answer to Q-18 is to lengthen the crate instead, that changes DES-15(a): needs approval. |

### A. Conflicts from run 3 — fixed in log #46

| # | Rule | Fix | Proof |
|---|---|---|---|
| A12 | Spec §7 config sketch (`max_crate_gross_kg = 0  # 0 = no cap`) | `config.py` validator `_zero_or_none_means_no_cap` maps 0 and the string "none" to no cap; `config/crate_config.toml` now has `max_crate_gross_kg = 0`; requirements Appendix A and C now say `0 = no cap (`"none"` also accepted)`. | `test_max_crate_gross_zero_means_no_cap`, `test_max_crate_gross_values`, `test_max_crate_gross_rejects_negative_and_junk` (negative, junk, and boolean are rejected); config file line 37 reads `= 0`. Checked: the loaded setting is None. |

### Changes since run 3 that were checked

| Change | Docs | Result |
|---|---|---|
| Q-15 (log #47): DES-15(a) baseline uses each box's lowest-height orientation (shortest side vertical); new DES-05(b) | requirements DES-05(b), DES-15(a); spec §4 packer steps 3-4, O-8; intent success paragraph | **Compliant.** `packer.baseline_volume` sorts the sides and puts the smallest vertical, with the same foam room and spacing as the layouts. Measured: every crate's interior <= baseline (0.564 / 0.697 / 1.108 m³ against 0.573 / 0.697 / 1.141). |
| Q-17 (log #48), part 1: no packed unit has its longest side vertical (cubes exempt) | DES-05(b) | **Compliant.** `orient.orientations` drops every orientation with z equal to the longest side unless all sides are equal. Two equal longest sides also work. The three sample crates have no unit on its longest side. 6 tests in `test_orient.py`. |
| Q-17 (log #48), part 2: every crate lower than long, inside and outside; otherwise `DesignError` DES-05 | DES-05(b) | **Inside: compliant. Outside: CONFLICT A13.** A rejected layout gives `DesignError(rule="DES-05", part_id=...)`, which matches DES-05(b) and DES-16. See Q-18 for cubes. |
| Test builder bug fix, `intake/manifest_file.py`: a non-object top-level manifest names the field "manifest" | ORD-03, NFR-07 | **Compliant.** Error text names a field; nothing in the docs is contradicted. |
| Test builder bug fix, `storage/local.py`: `latest()` sorts by timestamp then by collision suffix as a number | BLP-13, BLP-14 | **Compliant.** File names still follow `<order-id>_<timestamp>.html`; nothing is overwritten. The sort fix only affects which file is "latest" after 10+ collisions. |
| 138 new tests and `test-reports/P0-tests.md` | NFR-03 | **Compliant.** Tests only; no code, doc or config change. They do not cover the outer height rule (A13). |

### The `max_crate_gross_kg` question (decided: gap, not conflict)

- **Docs:** spec §4.3 and DES-16 say a part over `max_crate_gross_kg` fails with `DesignError(part_id, rule)`. plan.md assigns DES-16 and "a part over the hard limits fails with the rule named" to **M8**.
- **Code:** the key is loaded and validated (CFG-06, A12). No design code reads it. The shipped value is 0 = no cap, so no sample or default run is affected.
- **Why a gap:** the enforcement is not built yet, it is planned in M8, and nothing in the docs is contradicted by the default configuration. Earlier runs (1 to 3) listed it as a gap too.
- **Housekeeping, needs Maxine:** it is not in plan.md's P0 shortcut table or on the PROTOTYPE banner, so a positive cap is silently ignored. This is raised as Q-19. If Maxine wants it strictly declared, the fix is a doc edit (a P0 table row), not code.

### B. Declared prototype shortcuts (unchanged from run 3)

B1 (SPL-03 to 06, M8), B2 (DES-12, M7/M10), B3 (spec §4.3 tiers, M3), B4 (DES-18/BLP-05 foam, M5). No new shortcut was found that is missing from plan.md, except the `max_crate_gross_kg` point above.

### C. Gaps (new or changed in run 4)

| Area | Missing | Milestone |
|---|---|---|
| Design | `max_crate_gross_kg` hard limit (DES-16), as above | M8 |
| Scripts | `scripts/compliance_check.py` does not measure DES-05(b) (no unit with its longest side vertical, outer height below outer length), which is how A13 got through | M12 or sooner (editor's call) |
| Traceability | 79 of 94 rule IDs have a test (was 44/94). The 15 without are the gaps listed under run 3, section C. | M1 to M12 |

All other gaps are as in run 3, section C.

### D. Verified compliant (changes in run 4)

| Rule | Evidence |
|---|---|
| Intent hard constraints (wood with nails and screws only; always a wooden outer crate; one part per box; foam fills gaps (estimated, B4); packaging modeled; nothing hardcoded; meshes never shown; local only) | Not broken. Code and tests as in run 3; 0 hardcoded numbers (measured); `test_no_hardcoded_numbers_in_design_or_cost`; `test_architecture.py`. |
| DES-05(a), (b) for packed units | `orient.py`; `test_orient.py`; `test_no_box_stands_on_end`. |
| DES-15(a), (b) | Measured table below; `test_every_crate_is_no_larger_than_the_baseline` with the helper updated to the lowest-height baseline. |
| CFG-03, CFG-06 for `max_crate_gross_kg` | `test_max_crate_gross_*` in `test_config.py` and `test_compliance_fixes.py`. |
| CFG-01 | 0 numeric literals in `design/` and `cost/`. The only constant in the changed code is `EPS = 1e-6`, a float tolerance, not a business value. |
| Spec §2.2 | Import rules test passes (171 passed). |
| Everything listed in run 3, section D | Still passes in the full suite. |

### Measurements (run 4, sample order; `.venv/bin/python scripts/compliance_check.py`)

pytest 171 passed, ruff clean, traceability 79/94, 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, design time 5 ms (UI-08 <= 30 s: ok). Result: all measurements pass.

| Crate | Interior (mm) | Interior m³ | Baseline m³ | Void (<= 0.6) | Foam room (>= 25) | Lift | Opening | Gross kg (DES-11 delta) | Surcharges | Exact |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 3580 × 444 × 355 | 0.564 | 0.573 | 0.33 | 25.0 | forklift | 1688 | 401.1 (+0.02) | oversize, overweight | yes |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.33 | 25.0 | forklift | 700 | 355.6 (+0.02) | overweight | yes |
| 3 — 13 housings | 2066 × 1008 × 532 | 1.108 | 1.141 | 0.24 | 25.0 | forklift | 402 | 302.1 (-0.06) | oversize, overweight | yes |

Total: 3 crates, 1,058.9 kg, USD 6,071.22 (run 3: 977.5 kg, USD 5,811.67). Outer sizes: 3642 × 506 × 544, 1676 × 1668 × 458, 2128 × 1070 × 721: each is lower than long. The shafts now lie flat, side by side. This measurement does not cover A13, which shows only for other crate contents (see A13).

Extra measurement for A13 (not part of `compliance_check.py`, run by the validator on synthetic orders through `design_order`): 2,452 designs, 12 refused with DES-05 (all cubes or near-cubes alone), 208 with outer height >= outer length.

---

## Earlier runs (kept as written)

## Summary (run 3)

- **A10 and A11 from run 2 are fixed** (table below).
- **1 new conflict, caused by the A11 fix:**
  - **A12:** spec §7 says `max_crate_gross_kg = 0` means no cap; the code expects `"none"` and rejects 0.
- **No intent hard constraint is broken.** All measurements pass.
- **Still open for Maxine: Q-15.** Following DES-15(a) exactly makes long single-row crates, and the shafts stand on end in a crate 1.6 m tall and 0.32 m wide.

## A. Conflicts open after run 3 (A12 fixed in run 4, see above)

| # | Rule | What the docs say | What the code does | Fix |
|---|---|---|---|---|
| A12 | **Spec §7** config sketch | `max_crate_gross_kg = 0  # 0 = no cap` | The config file uses `max_crate_gross_kg = "none"`. The loader accepts `"none"` or a positive number, and **rejects 0** (log #37). | Make the code follow the spec: accept `0` as no cap, and write `0` in the config file. Keep `"none"` as an alias. No doc change. |

## A. Conflicts from run 2 — fixed (log #37)

| # | Rule | Fix | Proof |
|---|---|---|---|
| A10 | Spec §3 data model | "Data model" row added to plan.md's P0 table (replaced in M1); a note added to the blueprint's PROTOTYPE banner; `baseline_volume_m3` added to spec §3. | plan.md P0 table; banner text; spec.md §3 |
| A11 | CFG-06 Appendix A keys | `orders_dir` and `max_crate_gross_kg` added to the config and loaded. | `test_config_has_every_appendix_a_key` (parses Appendix A); `test_max_crate_gross_none_means_no_cap` |

## A. Conflicts from run 1 — fixed (log #36)

| # | Rule | Fix | Proof |
|---|---|---|---|
| A1 | DES-15(a) compactness | The packer tries all 6 orientations and every grid, and rejects any layout larger than the baseline. The baseline is itself a candidate. | `test_every_crate_is_no_larger_than_the_baseline`; measured: interior = baseline for all 3 crates |
| A2 | CFG-01 hardcoded rules | New `[structure]` config section (member items, skid count, bearers per row, cleat spacing, handhold length, foam estimate). Items are validated against the catalog. | `test_no_hardcoded_numbers_in_design_or_cost` (0 found); `test_structure_item_must_be_in_catalog` |
| A3 | CST-08 exact decimals | `CrateCost` keeps exact values. Rounding happens only in the blueprint and the API (`cents`). | `test_costs_stay_exact_until_display`; measured "exact: yes" |
| A4 | DES-11 fastener mass | `fastener_mass_kg_per_crate_m2` × outer surface is added to the gross weight. | `test_gross_weight_includes_fasteners`; measured Δ ≤ 0.04 kg |
| A5 | DES-08/09 lift rule | The light version is built first and kept only if its **finished gross weight** is at or under the limit. | `test_lift_rule_uses_gross_weight` (a 2 kg part gets handholds, a 25 kg part gets skids) |
| A6 | DES-07 blocking | Heavy boxes are spaced by the blocking thickness. Blocking runs on all four sides of every heavy box. | `test_every_heavy_box_has_blocking_on_four_sides` |
| A7 | BLP-04 labels | Boxes in the plan and side views are labelled with the part ID and instance. | `test_views_label_boxes_with_part_id` |
| A8 | UI-02 manifest after the click | The manifest section is hidden until the button is clicked. On page load the page only looks up the latest blueprint. | `test_manifest_is_hidden_until_the_click` |
| A9 | Spec §5 template name | Spec updated to the static `web/templates/index.html` (Maxine approved fixing the conflicts with this fix). | spec.md §4.8, §5 |

**Found and fixed during the fix:** A1 made the crates narrow, so lengthwise skids gave fork openings of only 26–157 mm (DES-08 needs ≥ 200). Skids now run across the width when that's what gives the opening (spec §4.3 allows entry from the ends or from the long sides). Proof: `test_fork_openings_meet_the_minimum`, and openings of 700–1794 mm measured.

## B. Declared prototype shortcuts (unchanged)

| # | Rule | Shortcut | Fixed in |
|---|---|---|---|
| B1 | SPL-03…06 | One crate per part ID; no cost-based split, no alternatives. | M8 |
| B2 | DES-12 | No independent checker; blueprints are published unchecked. | M7, M10 |
| B3 | Spec §4.3 tiers | One tier only. | M3 |
| B4 | DES-18, BLP-05 | Foam is an estimate; there is no foam cut list. | M5 |

## C. Gaps (not built yet, no contradiction)

| Area | Missing | Milestone |
|---|---|---|
| Config | per-key tests for CFG-02/04/05; strength ratings (DES-10); `ui_time_limit_s`, `lateral_load_factor_g`, `exhaustive_split_max_parts` | M1 |
| Intake | `schema_version` check (ORD-03); bad-input fixtures (NFR-04); intake tests | M2 |
| Design | strength check (DES-10); `max_crate_gross_kg` hard limit (DES-16); DES-13 test; rotation label (DES-05) | M3, M4, M8 |
| Cost | hand-calculated tests (CST-01…11); per-line costs on the page (CST-07) | M6, M11 |
| Blueprint | front view (BLP-04); fastener schedule (BLP-07); six-direction securing table (BLP-09); PDF print test (BLP-01); re-render from JSON (BLP-16) | M9 |
| Logging | JSON-lines run log (NFR-05) | M10 |
| Web | line mass and packed-size columns (UI-02); error fixture tests (UI-07); other browsers (UI-10) | M11 |
| Tests and docs | e2e through a real HTTP server (NFR-02); README start command (DEP-01, NFR-08); Dockerfile (DEP-07) | M12 |

## D. Verified compliant

| Rule | Evidence |
|---|---|
| Intent hard constraints | Wood with nails and screws only (catalog plus `fastener_types`); always a wooden outer crate; one part per box (DES-17 test); foam fills the gaps (estimated, B4); packaging modeled in size, weight and cost; nothing hardcoded (0 literals); meshes never shown; local only (DEP-03). |
| DEP-02…06 | Config host and port (default loopback); no network; `/healthz`; no absolute paths; stateless. |
| CFG-01, 03, 05 | One config file, 0 hardcoded numbers; validation names the key; the blueprint lists the values and the hash. |
| ORD-01, 04, 05, 06, 08, 09, 10 | As run 1 (manifest from config, path confinement, GLB check, 9 lines / 33 parts, stable ID, `mass_kg` used, order built in code works). |
| DES-01…04, 07, 08, 09, 11, 14, 15, 17 | Tests listed above, plus the smoke tests; measurements below. |
| SPL-01, 02 | Every part placed once; no parts-per-package input. |
| CST-01…06, 08, 10, 11 | Formulas as specified; exact sums; surcharges strict `>`; a separate cost component. |
| UI-02 (timing), 03…09 | Manifest after the click; totals; no 3D and no quantity controls; crate summary; blueprint link; readable errors; 15 ms; busy state. |
| BLP-02, 03, 04 (labels), 08, 11…15 | Header; metric and imperial; part-ID labels; build-order steps; contents; ISPM-15; timestamped, never overwritten; storage interface. |
| NFR-01, 06 | One-command suite; escaping and path safety. |
| Spec §2.2 | Import rules test passes. |

## Measurements (run 2, sample order)

| Crate | Interior (mm) | Interior m³ | Baseline m³ | Void | Foam room | Lift | Fork opening | Gross | Surcharges |
|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 3580 × 342 × 457 | 0.560 | 0.560 | 0.32 | 25 mm | forklift, from the long sides | 1688 mm | 395.5 kg | oversize, overweight |
| 2 — 7 shafts (on end) | 1606 × 256 × 1627 | 0.669 | 0.669 | 0.31 | 25 mm | forklift, from the long sides | 700 mm | 292.7 kg | overweight |
| 3 — 13 housings | 3794 × 519 × 542 | 1.067 | 1.067 | 0.21 | 25 mm | forklift, from the long sides | 1794 mm | 289.4 kg | oversize, overweight |

Total: 3 crates, 977.5 kg, USD 5,811.67 at placeholder prices (run 1: 1,114 kg, USD 6,104). Design time 15 ms.

Note for M4: with skids 1.7 m apart, the deck span between skids is long. The strength check (DES-10, a gap) will have to add a skid or a stronger deck.

---

## Run 17 (M11) — 2026-12-15

**Date:** 2026-12-15  
**Commit:** `23eef31` (branch `feat/m11-web`, cut from `feat/m10-pipeline`), + uncommitted changes  
**Step checked:** M11 — Web app (stage 5 of the editor workflow)  
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows, focus: UI-01…10, DEP-01, DEP-02, DEP-04, DEP-06, NFR-06, NFR-07), [spec.md](spec.md) (focus: §4.8 Web), [plan.md](plan.md) M11 "Done when".

### Summary (run 17)

- **0 conflicts.** M11 is COMPLIANT.
- **Context:** M11 adds two new columns to the manifest table: `line_mass_kg` and `packed_mm` (UI-02). Most of the web app was implemented in P0; the M11 changes are: `web/routes.py` new `_packed_sizes(design)` helper, `_manifest_rows`/`_summary` now accept optional packed sizes dict, `index.html` and `app.js` display the two new columns. The M11 worktree is branch `feat/m11-web`, cut from `feat/m10-pipeline` (which contains M7 and M10; M8 and M9 are on other branches).
- **Intent:** the eight hard constraints are **not broken**. Specifically: (7) meshes never shown — no 3D display on the page (UI-04); (8) local only — server listens on 127.0.0.1 by default (DEP-02).
- **Focus requirements:**
  - **UI-01:** One web page at `/` — `app.py` lines 43-45 serves `index.html`.
  - **UI-02:** Parts manifest table with part ID, name, material, quantity, mass per part, **line mass**, dimensions and **packed (wrapped and boxed) dimensions** — `index.html` lines 20-23 has all 9 columns; `app.js` lines 32-39 populates them; `routes.py` lines 20-39 `_manifest_rows` returns all fields including `line_mass_kg` and `packed_mm`. The packed size is `None` until the design is created (`routes.py` line 87, `GET /api/orders/current` calls `_summary(order)` with no packed dict).
  - **UI-03:** Order totals and P.O./customer — `app.js` lines 29, 42.
  - **UI-04:** No 3D models, no controls — verified by inspection.
  - **UI-05:** Crate summary — `app.js` lines 77-88.
  - **UI-06:** Blueprint link with folder and filename — `app.js` lines 45-51, `index.html` lines 37-39.
  - **UI-07:** Readable errors, no stack traces — `app.py` lines 28-41 error handlers (422 for domain errors, 500 with generic message for unexpected, trace only in log); `app.js` lines 14-26 `showError`.
  - **UI-08:** 30 s limit — compliance check shows 152 ms (< 30 s: ok).
  - **UI-09:** Progress indicator, disabled button — `app.js` lines 116, 119.
  - **UI-10:** Chrome, Safari, Firefox — standard web APIs (Demo requirement).
  - **DEP-01:** One command to start — `python -m crate_designer` (`__main__.py` lines 16-30).
  - **DEP-02:** Configurable host/port, default 127.0.0.1 — `__main__.py` line 25, config (spec §7) default `127.0.0.1:8080`.
  - **DEP-04:** `/healthz` endpoint — `routes.py` lines 74-80.
  - **DEP-06:** No state between requests — `routes.py` line 85 re-loads order on every call.
  - **NFR-06:** Security — `app.js` comment line 1: textContent only, never innerHTML; `storage/base.py` line 10 SAFE_NAME regex prevents path traversal; `storage/local.py` line 52 checks regex before opening.
  - **NFR-07:** Specific errors — `app.js` lines 20-24 displays message, part_id, field, rule.
- **Spec §4.8:** Routes: GET /, GET /api/orders/current, POST /api/design, GET /blueprints/{filename}, GET /healthz — all present. Errors: domain → 422, others → 500. `index.html` is static (no Jinja2 template processing, served by reading file). Start: `python -m crate_designer` on 127.0.0.1:8080. All verified compliant.
- **Spec §5 note:** Plan.md lists `index.html.j2` but spec §5 says static `index.html` (log #36) — the spec wins. The code has `index.html` (not .j2) in `templates/` and serves it by reading the file directly (`app.py` line 45), no template processing. Compliant with spec.
- **Prototype shortcuts:** B1, B3, B5 as in run 16. B2, B4, B6-B9 closed in earlier runs.
- **All measurements pass:** pytest 386 passed (+1 from run 16: M11 test), ruff clean, traceability 88/94 (+2: UI-02 line_mass_kg/packed_mm), 0 hardcoded numbers, sample order 3 crates / 1069.8 kg / USD 6,210.58 / 152 ms (UI-08 ≤ 30 s: ok). All 3 sample crates pass all 11 checker rules.
- **Questions:** No new questions raised.

### A. Conflicts (run 17)

**None.**

### B. Declared prototype shortcuts (run 17)

B1, B3, B5 as in run 16:

- B1 (Structure): one crate per part ID (M8 replaces with the cost-based splitter).
- B2 (closed in M5): real foam blocks F1…Fn.
- B3 (Cost, closed in M6): cost formula verified; **alternatives empty until M8**.
- B4 (Checker, closed in M7): independent checker wired in, re-checks the phase 1 rules (DES-01 to 09, 17, 18).
- B5 (Weight cap): a positive `max_crate_gross_kg` is loaded but not enforced (M8 enforces, Q-19).
- B6-B9 (closed in M3-M5): members/fasteners/restraints filled, foam blocks filled, tiers.

### C. Gaps (run 17)

As in run 16. M11 closed:
- UI-01 to UI-10: web page, manifest table with line_mass_kg and packed_mm, totals, no 3D/controls, crate summary, blueprint link, readable errors, 152 ms < 30 s, progress indicator, standard APIs.
- DEP-01, DEP-02, DEP-04, DEP-06: start command, configurable host/port, /healthz, stateless.
- NFR-06, NFR-07: security (textContent, SAFE_NAME, path confinement), specific errors.

Remaining gaps (M8-M12):
- DES-13, DES-14 (designer, splitter determinism end-to-end), DES-16 (M8)
- SPL (splitter, M8)
- BLP (blueprint, M9)
- **NFR-02 (e2e test, M12)**
- **Phase 2:** checker's re-checks of DES-10 (strength) and DES-11 (gross weight), per Maxine's ruling (monitor log #133).

### D. Verified compliant (run 17)

| Rule | Evidence |
|---|---|
| UI-01 (page at /) | `app.py` lines 43-45: GET / returns index.html. |
| UI-02 (manifest table) | `index.html` lines 20-23: 9 columns including "Line mass (kg)" and "Packed size (mm)". `app.js` lines 32-39: populates all columns including r.line_mass_kg and r.packed_mm. `routes.py` lines 20-39: _manifest_rows returns line_mass_kg (p.mass_kg × ln.quantity) and packed_mm (packed.get(p.id), None until designed). |
| UI-03 (totals, P.O., customer) | `app.js` line 29: order_id, po_number, customer, manifest; line 42: lines, total_parts, total_mass_kg. |
| UI-04 (no 3D, no controls) | `index.html`, `app.js`: no 3D library, no quantity inputs. |
| UI-05 (crate summary) | `app.js` lines 77-88: showDesign displays crates table with outer_mm, gross_kg, cost; line 88: total. |
| UI-06 (blueprint link) | `app.js` lines 45-51: showBlueprint sets href, folder, filename. `index.html` lines 37-39. |
| UI-07 (readable errors) | `app.py` lines 28-41: domain → 422, others → 500 with generic message, trace in log. `app.js` lines 14-26: showError displays message, part_id, field, rule. |
| UI-08 (30 s limit) | Compliance check: 152 ms < 30 s. |
| UI-09 (progress, disabled) | `app.js` line 116: disabled true, busy shown; line 119: restored in finally. |
| UI-10 (browsers) | Standard fetch, createElement, textContent. Demo requirement. |
| DEP-01 (one command) | `__main__.py` lines 16-30: `python -m crate_designer` loads config, sets up logging, creates app, starts uvicorn. |
| DEP-02 (host/port) | `__main__.py` line 25: uvicorn.run(app, host=settings.runtime.host, port=settings.runtime.port). Config default: 127.0.0.1:8080 (spec §7). |
| DEP-04 (/healthz) | `routes.py` lines 74-80: returns 200 if store.writable(), else 503 with reason. |
| DEP-06 (stateless) | `routes.py` line 85: GET /api/orders/current re-loads order from manifest. No in-memory state. |
| NFR-06 (security) | `app.js` line 1 comment: textContent only, never innerHTML. `storage/base.py` line 10: SAFE_NAME regex. `storage/local.py` line 52: checks regex before open. Path confinement in `intake/manifest_file.py` (ORD-04, run 8). |
| NFR-07 (specific errors) | `app.js` lines 20-24: displays message, part_id, field, rule. `app.py` error handlers include these fields. |
| Spec §4.8 (routes) | GET / (app.py 43-45), GET /api/orders/current (routes.py 82-87), POST /api/design (routes.py 89-105), GET /blueprints/{filename} (app.py 47-53), GET /healthz (routes.py 74-80). All present. |
| Spec §4.8 (errors) | Domain exceptions → 422 (app.py 28-30). Others → 500 generic (app.py 32-41). |
| Spec §4.8 (static HTML) | `app.py` line 45: reads file, no Jinja2 rendering. |
| Intent constraint 7 (meshes) | No 3D display. UI-04. |
| Intent constraint 8 (local) | Default 127.0.0.1. DEP-02. |
| Everything in run 16 | Still passes (386 tests green, +1 from run 16). |

### Measurements (run 17)

pytest 386 passed (+1 from run 16), ruff clean, traceability 88/94 (+2: UI-02 line_mass_kg, packed_mm), 0 hardcoded numbers, 9 lines / 33 parts / 621.9 kg, 3 crates, 1069.8 kg, USD 6,210.58, design time 152 ms. Result: all measurements pass.

| Crate | Interior (mm) | m³ | Baseline m³ | Waste (≤ 0.15) | Void | Foam room (≥ 25) | Lift | Opening | Gross kg (Δ) | Surcharges | Cost | Not on end | Members | Strength | Fasteners | Restraints | Cut lists | Foam blocks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 2215 × 717 × 355 | 0.564 | 0.573 | 0.01 | 0.33 | 25.0 | forklift | 256 | 415.6 (-0.02) | oversize, overweight | yes | yes | 105 | 74 | 556 | yes | yes | 105 |
| 2 — 7 shafts | 1614 × 1606 × 269 | 0.697 | 0.697 | 0.00 | 0.33 | 25.0 | forklift | 700 | 369.7 (+0.00) | overweight | yes | yes | 83 | 51 | 584 | yes | yes | 57 |
| 3 — 13 housings | 1490 × 1296 × 532 | 1.027 | 1.141 | 0.00 | 0.18 | 25.0 | forklift | 546 | 284.4 (-0.02) | overweight | yes | yes | 67 | 35 | 396 | yes | yes | 10 |

All measurements pass. The web app correctly implements UI-01 to UI-10, DEP-01/02/04/06, NFR-06/07. M11 is compliant.

---

## Run history

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 1 | 2026-12-13 | P0 + M0 (commit `adc22dc`), [log #34](Phase_1_BUILD_LOG.md#entry-34) | 9 (A1–A9) | Reported. Maxine approved fixing. |
| 2 | 2026-12-13 | After fixing A1–A9, [log #36](Phase_1_BUILD_LOG.md#entry-36) | 2 new (A10, A11); A1–A9 fixed | Maxine approved fixing A10–A11 (log #37). |
| 3 | 2026-12-13 | After fixing A10–A11, [log #37](Phase_1_BUILD_LOG.md#entry-37) | 1 new (A12); A10–A11 fixed | Awaiting Maxine's approval to fix A12. Q-15 still needs a decision. |
| 4 | 2026-12-14 | P0 + M0 + fixes, commit `53c3131` + uncommitted ([log #46](Phase_1_BUILD_LOG.md#entry-46) to [#48](Phase_1_BUILD_LOG.md#entry-48), test builder's 138 tests) | 1 new (A13); A12 fixed | CONFLICTS FOUND. Awaiting Maxine's approval to fix A13. Q-18 and Q-19 raised. |
| 5 | 2026-12-14 | After the A13 fix, commit `53c3131` + uncommitted ([log #53](Phase_1_BUILD_LOG.md#entry-53), 180 tests) | 1 new (A14, DES-15(b)); A13 fixed | CONFLICTS FOUND. Awaiting Maxine's decision on Q-20 and Q-21. Q-19 is now a declared shortcut (B5). |
| 6 | 2026-12-13 | A14 fix (Q-22 answered, [log #67](Phase_1_BUILD_LOG.md#entry-67)), commit `67dead2` + uncommitted, 197 tests | 0; A14 fixed | **COMPLIANT.** No open conflicts. Q-20 and Q-21 superseded by Q-22. |
| 7 | 2026-12-14 | M1 — Configuration and data model, commit `e594b9b` + uncommitted test files, 213 tests | 0 | **COMPLIANT.** CFG-01...06, DEP-05 implemented. Spec §3 and §4.1 updated. All prototype shortcuts declared. |
| 8 | 2026-12-14 | **M2 — Order intake and geometry**, commit `580e5db` + uncommitted (test builder's tests, 256 total) | 0 | **COMPLIANT.** ORD-01..09, ORD-10 (F), NFR-07 all verified. No new conflicts, no new questions. |
| 9 | 2026-12-15 | M3 editor, branch `feat/m3-packing`, commit `e41cdad` + uncommitted (test builder's tests) | 0 | **COMPLIANT.** Packer with tiers, MaxRects, baseline limit, waste cap. No new questions. |
| 10 | 2026-12-15 | M4 — Crate structure, strength and weight, commit `f11a6ee` + uncommitted test files, 278 tests | 0 | **COMPLIANT.** DES-01, 02, 06, 07 (blocking, restraints), 08, 09, 10, 11, BLP-06, 07 verified; all measurements pass; plan.md M4 ☑. |
| 11 | 2026-12-15 | M5 — Foam fill | 0 | COMPLIANT |
| 12 | 2026-12-15 | M6 — Cost, commit `58afd39` + uncommitted test files, 279 tests | 0 | **COMPLIANT.** CST-01..11 verified; hand calculation matches to cent; shown lines add up (Q-30 default); all measurements pass; plan.md M6 ☑. |
| 13 | 2026-12-15 | M7 — Independent checker, commit `5246fad` + uncommitted, 379 tests | 0 | **COMPLIANT.** DES-12 and re-checks of DES-01..09, DES-17, DES-18; all 3 sample crates pass all 11 rules; plan.md M7 ☑. |
| 14 | 2026-12-15 | M8 — Splitting the order and the full design, commit `a1bc4ae` + uncommitted, 305 tests (merged into M12 from `feat/m8-splitter`) | 0 | **COMPLIANT** |
| 15 | 2026-12-15 | M9 — Blueprint, branch `feat/m9-blueprint`, uncommitted on `5eb5ac4`, 290 tests | 1 (spec §4.6 order, Q-43) | **CONFLICTS FOUND.** Assembly step order (walls before hold-downs) conflicts with spec §4.6 but is physically correct per spec §4.3 and Q-27. Recommendation: update spec §4.6. |
| 15b | 2026-12-15 | M9 — Blueprint (re-run), branch `feat/m9-blueprint`, uncommitted on `5eb5ac4`, 290 tests | 0 (A1 resolved) | **COMPLIANT.** Spec §4.6 updated per Q-43 (Maxine, log #155): walls → top foam → hold-downs. Code and spec now match. plan.md M9 ☑. |
| 16 | 2026-12-15 | M10 — Storage, pipeline and logging, commit `5c97330` + uncommitted, 385 tests | 0 | **COMPLIANT.** NFR-05, BLP-13/14/15, DES-12 wired, DES-16; plan.md M10 ☑. |
| 17 | 2026-12-15 | M11 — Web app, commit `23eef31` + uncommitted, 386 tests | 0 | **COMPLIANT.** UI-01..10, DEP-01/02/04/06, NFR-06/07; line_mass_kg and packed_mm columns added; 152 ms < 30 s; plan.md M11 ☑. |

---

## Run 15 (M9 — Blueprint) — 2026-12-15

**Date:** 2026-12-15  
**Branch:** `feat/m9-blueprint`  
**Commit:** (uncommitted changes on 5eb5ac4)  
**Step checked:** M9 — Blueprint (render, svg_views, template)  
**Agent:** requirements-validator (Sonnet 4.5), run 15

### A. Conflicts (run 15)

| # | Rule | What the docs say | What the code does | Fix |
|---|---|---|---|---|
| A1 | Spec §4.6 (BLP-08) | "numbered assembly steps generated from the build order: wrap and box each part → base → floor → bearers/blocking → load packed units → foam blocks (by label) → **hold-downs → walls → top foam** → lid" | The code implements: ... → foam blocks → **walls → top foam → hold-downs** → lid (renderer.py:165-166). The walls go up before the hold-downs, because the hold-downs are screwed to the side walls (fastener schedule) and press through the top foam, never on the boxes (spec §4.3, Q-27). An upper tier's intermediate deck also rests on cleats on the side walls (spec §4.3, §4.6). | Update spec §4.6 to match the physical build order: "... → foam blocks (by label) → walls → top foam → hold-downs → lid" (needs approval; Q-43). Requirements BLP-08 is less specific and does not conflict. |

### B. Declared prototype shortcuts (run 15)

**None.** M9 is a full implementation. The design has no PROTOTYPE notes (M5-M8 completed the design rules).

### C. Gaps (run 15)

| # | What | Requirement | Note |
|---|---|---|---|
| C1 | Print test on US Letter and A4 | BLP-01 | Manual check by Maxine (Q-5). The CSS is present (`@page { margin: 12mm }`, `break-inside: avoid`, no fixed widths), but the actual print layout is pending her verification. |

### D. Compliant (run 15)

| # | Rule | What proves it |
|---|---|---|
| D1 | BLP-01 (self-contained file) | Template has no external links: no `http`, `src=`, `href=`, `<link>` or `<script>` tags (grep). CSS and SVG are inline (renderer.py:302, spec §4.6). Test `test_page_is_self_contained` verifies. |
| D2 | BLP-02 (order identification) | Template and render function include order ID, P.O., customer, manifest, timestamp, config hash (renderer.py:355). |
| D3 | BLP-03 (dimensions and weight) | Per crate: interior, outer (metric and imperial), gross weight (renderer.py:333-335). |
| D4 | BLP-04 (views) | `svg_views.py` draws 9 views per crate: 6 structure (plan, lid, front, back, left, right) and 3 loading (plan, front, end). Units are dashed outlines labelled with part ID, never the mesh (svg_views.py:1-16, 486-498). Test `test_crate_views` verifies. |
| D5 | BLP-05 (cut list, packing list, foam list) | `cut_rows` (renderer.py:78-94) lists every member label by matching each member to its row (Q-44). `packing_rows` (renderer.py:97-124) lists parts per crate. Foam cut list in template. Test `test_crate_views` verifies that every member and foam label appears on some view (line 338). Test `test_cut_rows` case 2 verifies that real labels are shown, not ranges (Q-44). |
| D6 | BLP-06 (cut lists = volumes) | Compliance check: "Cut lists = volumes (BLP-06): yes" for all 3 crates. |
| D7 | BLP-07 (fastener schedule) | Fasteners per crate listed in template. Only nails and screws (DES-02). |
| D8 | BLP-08 (assembly steps) | `assembly_steps` (renderer.py:163-270) generates numbered steps in build order. Steps vary for light vs heavy, single vs multi-tier. Test `test_assembly_steps` checks both. **Conflict with spec §4.6 order documented in A1 (Q-43).** Requirements BLP-08 is less specific and does not conflict. |
| D9 | BLP-09 (securing and lifting) | `securing_rows` (renderer.py:127-142) lists what holds each unit in each direction. `lifting` (renderer.py:273-288) describes how the crate is lifted. Tests verify. |
| D10 | BLP-10 (cost, split rationale, assumptions) | `split_rationale` (renderer.py:289-304) shows chosen vs alternatives (SPL-06). Cost breakdown per crate and total (CST-07). Assumed values table (CFG-05, CST-09). |
| D11 | BLP-11 (parts per crate) | `packing_rows` (renderer.py:97-124) lists parts per crate by part ID. Test `test_packing_rows` verifies that total packed equals order total (line 150-152, SPL-01). |
| D12 | BLP-12 (wood specification) | `wood_rows` (renderer.py:307-315) lists every catalog item used. Template includes ISPM-15 marking. |
| D13 | BLP-16 (design data only) | `render` (renderer.py:318-375) takes `Design`, `Order` and `Settings` as input. Test `test_render_from_serialised_design_is_identical` (test_blueprint.py:139) verifies that re-rendering from serialized design produces identical output. |
| D14 | SPL-06 (split rationale) | `split_rationale` (renderer.py:289-304) shows the chosen split and all alternatives with cost differences. Test `test_split_rationale` has two cases: with alternatives (3 options) and without (only chosen, "No alternatives were recorded"). The brief notes that on this branch M8 is not merged yet, so `Design.alternatives` is not filled. The code handles both cases correctly. |
| D15 | CST-07 (cost breakdown) | Cost lines per crate and total shown. Test `test_cost_lines_and_assumed_values_are_listed` (test_blueprint.py:103). |
| D16 | CST-08 (exactness) | `cents` (renderer.py:34-36) rounds to the cent for display. Compliance check: "Cost exact (CST-08): yes" for all 3 crates. |
| D17 | CST-09 (cost parameters) | Assumed values table in template lists all cost parameters. Test `test_cost_lines_and_assumed_values_are_listed` (test_blueprint.py:103). |
| D18 | DES-07 (restraints) | `securing_rows` (renderer.py:127-142) lists what holds each unit. Compliance check: "Restraints (DES-07): yes". |
| D19 | DES-08, DES-09 (lifting) | `lifting` (renderer.py:273-288) describes forklift for heavy (over `person_lift_max_kg`), handholds for light. Test `test_lifting` verifies. |
| D20 | UI-07 (escaping) | Jinja2 autoescape is on (renderer.py:24-26). Test `test_part_names_are_escaped_in_the_page` and `test_part_ids_are_escaped_in_svg` verify. |

### Measurements (run 15, compliance_check.py)

```
- pytest: ok — 290 passed in 5.93s
- ruff: ok — All checks passed!
- traceability: ok — 85/94 covered; 9 without a test
- CFG-01 hardcoded numbers in design/ and cost/: 0
- Sample order: 9 lines, 33 parts, 621.9 kg → 3 crates, 1069.8 kg, USD 6210.58
- Design time: 162 ms (UI-08 ≤ 30 s: ok)
```

| Crate | BLP-06 | DES-07 | DES-10 | DES-11 Δ | Surcharges | All pass |
|---|---|---|---|---|---|---|
| 1 — 13 brackets | yes | yes | pass | -0.02 kg | oversize, overweight | ✅ |
| 2 — 7 shafts | yes | yes | pass | +0.00 kg | overweight | ✅ |
| 3 — 13 housings | yes | yes | pass | -0.02 kg | overweight | ✅ |

**Result:** all measurements pass.

### Intent hard constraints (run 15)

| Constraint | Status | Evidence |
|---|---|---|
| Wood structure with nails and screws only | ✅ | DES-01, DES-02, BLP-07. Fastener schedule shows only nails and screws. |
| Always a wooden outer crate | ✅ | Every order gets a wooden crate (design always produces one). |
| One part per box | ✅ | DES-17. Packing list shows each part boxed alone. |
| Foam fills gaps | ✅ | DES-18, BLP-05. Foam cut list shown. |
| Packaging modeled | ✅ | DES-17, DES-18, CST-11. Boxes, wrap and foam are in the design data and cost. |
| Nothing hardcoded | ✅ | CFG-01. Compliance check: 0 hardcoded numbers in design/ and cost/. |
| Meshes never shown | ✅ | BLP-04. Views show dashed outlines, never the mesh. Test `test_every_view_draws_every_box` verifies units are drawn as boxes (class="unit"). |
| Local only (phase 1) | ✅ | BLP-13, BLP-14. Blueprints written to local folder. No network calls (DEP-03). |

**All intent hard constraints are met.**

### Open questions judged (run 15)

**Q-43 (assembly step order):** The spec says "hold-downs → walls → top foam" but the code does "walls → top foam → hold-downs" because the hold-downs are screwed to the side walls and press through the top foam (spec §4.3, Q-27). **This conflicts with spec §4.6 (A1).** The default is physically correct but contradicts the spec's written order. **Recommendation:** update spec §4.6 to match the physical build order.

**Q-44 (cut-list labels):** The designer's `CutPiece.label` is a first–last range, which can be misleading. The blueprint lists the real labels instead (renderer.py:78-94, `cut_rows` matches each member to its row). **This does not conflict with any doc.** The spec and requirements say the cut list must list labels (BLP-05), and it does. The designer's data model is left as-is for now (Q-44).

### Summary (run 15)

**Conflicts:** 1 (spec §4.6 assembly step order, Q-43)  
**Intent hard constraints:** all met (8/8)  
**Measurements:** all pass  
**New questions:** none  
**Recommendation:** update spec §4.6 to match the physical build order (walls before hold-downs).

**Verdict:** CONFLICTS FOUND (1). The conflict is with spec §4.6 only; the code is physically correct per spec §4.3 and Q-27. Requirements BLP-08 does not conflict.

## Run 15b (M9 — Blueprint, re-run) — 2026-12-15

**Date:** 2026-12-15  
**Branch:** `feat/m9-blueprint`  
**Commit:** (uncommitted changes on 5eb5ac4)  
**Step checked:** M9 — Blueprint (re-validation after spec fix)  
**Agent:** requirements-validator (Sonnet 4.5), run 15b

### Context (run 15b)

Run 15 found one conflict (A1): spec §4.6 line 313 ordered the assembly steps as "hold-downs → walls → top foam", while `blueprint/renderer.py` builds walls → top foam → hold-downs. The code order is physically correct: the hold-downs are screwed to the side walls and press through the top foam (spec §4.3, Q-27), so the walls must be up first.

Maxine approved fixing the spec ([Q-43 answered](../Hadrian-Shipping-Crate-Designer/Questions%20for%20Maxine.md#q-43), log #155): *"Yes, fix the spec"*. Spec §4.6 line 313 has been updated to match the physical build order: "walls → top foam → hold-downs → lid", with explanation that walls come before hold-downs because the hold-downs are screwed to the walls, and walls come before an upper tier because the intermediate deck rests on cleats on the walls (Maxine, Q-43, log #155).

This run re-validates that the conflict is resolved.

### A. Conflicts (run 15b)

**None.** A1 is resolved. Spec §4.6 line 313 now reads:

> numbered assembly steps generated from the build order: wrap and box each part → base → floor → bearers/blocking → load packed units → foam blocks (by label) → **walls → top foam → hold-downs** → lid (BLP-08). The walls go up before the hold-downs, because the hold-downs are screwed to the side walls and press through the top foam (§4.3, Q-27). In a crate with more than one tier, the walls go up before the second tier, because each intermediate deck rests on cleats on the side walls; each upper tier then repeats support cleats and deck → bearers/blocking → load (Maxine, Q-43, log #155).

This matches `blueprint/renderer.py` lines 248-265: walls (line 248-249) → top foam under hold-downs (250-251) → hold-downs (252-257) → top foam over hold-downs (258-260) → lid (261-265).

### B. Declared prototype shortcuts (run 15b)

**None.** Same as run 15.

### C. Gaps (run 15b)

Same as run 15:

| # | What | Requirement | Note |
|---|---|---|---|
| C1 | Print test on US Letter and A4 | BLP-01 | Manual check by Maxine (Q-5). The CSS is present, but actual print layout pending verification. |

### D. Compliant (run 15b)

All D1-D20 from run 15 remain compliant. D8 (BLP-08, assembly steps) is now fully compliant with spec §4.6 (A1 resolved).

### Measurements (run 15b, compliance_check.py)

```
- pytest: ok — 290 passed in 5.11s
- ruff: ok — All checks passed!
- traceability: ok — 85/94 covered; 9 without a test
- CFG-01 hardcoded numbers in design/ and cost/: 0
- Sample order: 9 lines, 33 parts, 621.9 kg → 3 crates, 1069.8 kg, USD 6210.58
- Design time: 152 ms (UI-08 ≤ 30 s: ok)
```

**Result:** all measurements pass (unchanged from run 15).

### Intent hard constraints (run 15b)

Same as run 15: **all 8 intent hard constraints are met** (wood structure, wooden crate, one part per box, foam fills gaps, packaging modeled, nothing hardcoded, meshes never shown, local only).

### Consistency check (run 15b)

- **Spec §4.6 vs code:** walls → top foam → hold-downs → lid in both. ✅
- **Spec §4.6 vs requirements BLP-08:** BLP-08 is high-level ("build the base, load, place foam, fit hold-downs, close"). The spec's detailed order is a valid expansion. ✅
- **Spec §4.6 vs spec §4.3:** §4.3 says hold-downs press through top foam and are screwed to walls. §4.6 now explains walls come before hold-downs for this reason. ✅
- **Spec §4.6 vs intent.md:** Intent mentions "assembly steps" at high level. No conflict. ✅

### Summary (run 15b)

**Conflicts:** 0 (A1 resolved by spec fix)  
**Intent hard constraints:** all met (8/8)  
**Measurements:** all pass  
**Gaps:** 1 (C1: print test, pending Maxine)  
**New questions:** none

**Verdict:** **COMPLIANT.** M9 is ready.
