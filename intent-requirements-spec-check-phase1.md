# Compliance check: phase 1 build vs intent, requirements and spec

**Latest run:** 2026-12-15, run 7 (step `phase1#monitor-integration`, [log #82](Phase_1_BUILD_LOG.md#entry-82)). Commit `177e46b` + uncommitted changes, branch `integrate-workflow-monitoring`. Workflow tooling only, not app code. Earlier runs are kept below (run 6 and older sections).
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows), [spec.md](spec.md).
**How:** the skill [validate-intent-requirements-spec](.claude/skills/validate-intent-requirements-spec/SKILL.md): read the docs and every module, run `scripts/compliance_check.py` (pytest 197 passed, ruff clean, traceability 80/94, 0 hardcoded numbers), check the intent's hard constraints, independent probe of waste calculation.

Maxine's rule (log #34): **gaps are OK; going against intent, requirements or spec is NOT OK.**

| Group | Meaning | Action |
|---|---|---|
| **A. Conflict** | The code does something the docs forbid, computes a defined value differently, or differs from the spec without the spec being updated. | Fix, after Maxine approves. |
| **B. Declared prototype shortcut** | A P0 simplification listed in plan.md and on the blueprint's PROTOTYPE banner that breaks a "shall" until its milestone. | Fix in the named milestone. |
| **C. Gap** | Not built yet, and nothing contradicts the docs. | Build in the named milestone. |

## Run 7 (2026-12-15): monitor-integration (workflow tooling)

Step: `phase1#monitor-integration` (log #82), stage 5. Changed: private submodule `monitor/` (agentic-dev-monitor, pinned `033f940`, ruff-excluded), `scripts/wf_event.py`, `scripts/new_step_branch.py`, `config/monitor.example.json`, CLAUDE.md "Workflow monitoring", the three agent files, README, `.gitignore`, `tests/unit/test_wf_event.py`, `tests/unit/test_new_step_branch.py`.

### Summary (run 7)

- **0 conflicts.** Intent hard constraints are **not broken**.
- The app is untouched: `git diff HEAD -- src` is empty, and `config/crate_config.toml` and `tests/conftest.py` are unchanged. DEP-03 (no outbound calls) and NFR-01 still hold: pytest-socket (`--allow-hosts` in pyproject.toml) still blocks the network in the suite, and the new tests use a fake logger script through `subprocess`, not the network.
- Nothing under `src/` imports `monitor/`, `wf_event` or `new_step_branch` (grep). The app does not depend on the submodule.
- **Empty-monitor proof:** the repo was copied to `/tmp/emptymon` with an empty `monitor/` (0 files, no `.git`, no `.venv`). Result there: pytest **264 passed, 1 skipped** (the skip is `test_wf_event.py:228`, "monitor/ submodule is not checked out"); `compliance_check.py` all pass, ruff clean, 0 hardcoded numbers, same sample-order numbers as with the monitor. `wf_event.py started ...` there prints "monitor/ is empty ... event not sent" and exits 0. With the monitor present: pytest 265 passed.
- **Mapping in CLAUDE.md against `monitor/docs/INTEGRATION.md` §3 and §9:** matches.
  - Twelve stages: the logger's roles are the §9 list. CLAUDE.md uses `chunk-start`, `edit`, `test`, `validate`, `completed-mark`, `land` (work item, stages 4 to 9) and `pre-push-suite`, `push`, `docs-scrub` (plan level). `scripts/wf_event.py` has `WORK_ITEM_STAGES` and `PLAN_STAGES` with exactly the twelve; plan-level calls are sent without `--work-item`, work-item calls get `--work-item/--repo/--branch` from git (§9: a plan stage sent inside a work item's trace is counted as Unstaged).
  - `Work-Item:` trailer: `new_step_branch.py` makes 16 random bytes as 32 hex, writes the trailer in the branch's first own commit, and `wf_event.py` reads the newest trailer among commits not on `main` (§3). A work-item stage on a branch with no trailer exits 2.
  - Outcomes `done|held|failed|blocked` and verdicts PASS/FAIL/LANDED match `events.py` (`OUTCOMES`, `VERDICTS`). The plan-level item id `phase1` and step item `phase1#<step>` match §3/§9.
- Measurements: unchanged and all pass (below).

### A. Conflicts (run 7)

None.

### B. Declared prototype shortcuts (run 7)

Unchanged. No new shortcut.

### C. Gaps (run 7)

- CLAUDE.md's stage table lists nine of the twelve stages; `plan`, `plan-review` and `plan-land` are not listed (no plan stage is run by this workflow yet). Not a conflict; `wf_event.py` accepts them.
- spec.md's file manifest lists only `scripts/trace_report.py`; the other scripts (`compliance_check.py`, `export_transcript.py`, now `wf_event.py`, `new_step_branch.py`) are not listed. This was already so before this step and the new files are workflow tooling outside the app architecture, so it is a gap, not a conflict.
- `config/monitor.example.json` holds a Windows example path (`X:/Development/...`); the real `config/monitor.json` is git-ignored. Harmless.

### D. Verified compliant (run 7)

| Rule | Proof |
|---|---|
| DEP-03, NFR-01, intent "local only" | App code untouched; pytest-socket still blocks the network in the suite; the monitor server is bound to 127.0.0.1 and used only by dev tooling, never at app runtime; no `src/` reference to the monitor. |
| CFG-01, intent "nothing hardcoded" | `compliance_check.py`: 0 hardcoded numbers in `design/` and `cost/`. |
| Public clone installs, tests and runs | Empty-monitor copy: 264 passed, 1 skipped; compliance_check passes. |
| Spec §2.2 import rules | Test still passes; the scripts are outside `src/`. |
| Tooling lint | ruff passes; `monitor` is excluded in `pyproject.toml` (linted in its own repo). |

### Measurements (run 7, sample order; `.venv/bin/python scripts/compliance_check.py`)

pytest 265 passed (264 passed + 1 skipped without the monitor), ruff clean, traceability 80/94, 0 hardcoded numbers, design time 6 ms (UI-08 ok). 9 lines, 33 parts, 621.9 kg to 3 crates, 1058.9 kg, USD 6071.22. Every crate passes foam room 25 mm, DES-15 waste (0.00, 0.00, 0.06 against 0.15), DES-11 gross weight (within 0.06 kg), CST-08 exact, not on end. Same as the previous run's rules; all pass.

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

## Run history

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 1 | 2026-12-13 | P0 + M0 (commit `adc22dc`), [log #34](Phase_1_BUILD_LOG.md#entry-34) | 9 (A1–A9) | Reported. Maxine approved fixing. |
| 2 | 2026-12-13 | After fixing A1–A9, [log #36](Phase_1_BUILD_LOG.md#entry-36) | 2 new (A10, A11); A1–A9 fixed | Maxine approved fixing A10–A11 (log #37). |
| 3 | 2026-12-13 | After fixing A10–A11, [log #37](Phase_1_BUILD_LOG.md#entry-37) | 1 new (A12); A10–A11 fixed | Awaiting Maxine's approval to fix A12. Q-15 still needs a decision. |
| 4 | 2026-12-14 | P0 + M0 + fixes, commit `53c3131` + uncommitted ([log #46](Phase_1_BUILD_LOG.md#entry-46) to [#48](Phase_1_BUILD_LOG.md#entry-48), test builder's 138 tests) | 1 new (A13); A12 fixed | CONFLICTS FOUND. Awaiting Maxine's approval to fix A13. Q-18 and Q-19 raised. |
| 5 | 2026-12-14 | After the A13 fix, commit `53c3131` + uncommitted ([log #53](Phase_1_BUILD_LOG.md#entry-53), 180 tests) | 1 new (A14, DES-15(b)); A13 fixed | CONFLICTS FOUND. Awaiting Maxine's decision on Q-20 and Q-21. Q-19 is now a declared shortcut (B5). |
| 6 | 2026-12-13 | A14 fix (Q-22 answered, [log #67](Phase_1_BUILD_LOG.md#entry-67)), commit `67dead2` + uncommitted, 197 tests | 0; A14 fixed | **COMPLIANT.** No open conflicts. Q-20 and Q-21 superseded by Q-22. |
| 7 | 2026-12-15 | `phase1#monitor-integration` (workflow tooling, [log #82](Phase_1_BUILD_LOG.md#entry-82)), commit `177e46b` + uncommitted | 0 | **COMPLIANT.** App untouched; empty-monitor copy passes (264 passed, 1 skipped). No new questions. |

## Run 8 (2026-12-15): `phase1#monitor-integration` after the log #84-#85 changes

Branch `integrate-workflow-monitoring`, commit `177e46b` + uncommitted changes. Scope: stage 4 gaps 2-4 fixed (`scripts/wf_event.py`: first of several `Work-Item:` trailers plus a warning; `scripts/new_step_branch.py`: the new branch is removed when the first commit fails), F-42 applied (the chunk-start message is `Start <step>: <title> (phase1#<step>)`), and the new CLAUDE.md lines (`phase1#...` in that one commit only; a running stage shows only when it ends; one branch per work item, log #84).

**Conflicts: 0.** No intent hard constraint is broken.

| Check | Result |
|---|---|
| App untouched | `git status` shows nothing under `src/` or `config/crate_config.toml`; only `config/monitor.example.json` is new. |
| Empty-monitor copy | Copy of the tree with an empty `monitor/`: 268 passed, 1 skipped (the submodule test). |
| `compliance_check.py` (monitor present) | 269 passed; ruff ok; traceability 80/94; 0 hardcoded numbers; all three sample crates pass; design time 6 ms. |
| `phase1#` in commits | `git log origin/fix/a14-waste-ratio..HEAD`: one commit (`177e46b`), 0 mentions. `.git/COMMIT_EDITMSG` (last message): 0 mentions. |
| INTEGRATION.md section 3 | Id made once at branch creation, in the first commit as `Work-Item: <id>`; `wf_event.py` reads the trailer of the newest commit not on `main`. Consistent. |
| INTEGRATION.md section 9 | A branch takes a plan's events when a commit message on it cites `<plan>#<step>`; the single chunk-start commit does that. Consistent with F-42. |
| Intent / requirements / spec | Workflow tooling only; no row or spec section is touched. |

**Gap, not a conflict:** this branch has no commit that cites `phase1#monitor-integration`, so the monitor will show that item's events as a legacy row of the plan, not under this branch. It follows the F-42 rule (no citing in other commits). Branches made by `new_step_branch.py` do not have the problem.

**New questions:** none.

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 8 | 2026-12-15 | `phase1#monitor-integration` after log #84-#85 (gaps 2-4, F-42), commit `177e46b` + uncommitted | 0 | **COMPLIANT.** App untouched; empty-monitor copy passes (268 passed, 1 skipped); `compliance_check.py` ok (269 passed). No commit or staged message cites `phase1#`. |

## Run 9 (2026-12-15): `phase1#monitor-integration` against the walkthrough (log #89)

Branch `integrate-workflow-monitoring`, commit `177e46b` + uncommitted changes. Scope: monitor pinned at `3e62455` (walkthrough "Adding the monitor to your app", steps 1-6 and Troubleshooting), step ids with a dash (`phase1#M-1`), the CLAUDE.md "Waiting on Maxine" rule and pin note, the new `tests/unit/test_monitor_briefs.py`, and the build log move (#87).

**Conflicts: 0.** No intent hard constraint is broken.

| Check | Result |
|---|---|
| App untouched | `git status` shows nothing under `src/` or `config/crate_config.toml`. |
| Empty-monitor copy | Copy of the tree with an empty `monitor/`: 282 passed, 9 skipped (all monitor-dependent tests). |
| `compliance_check.py` (monitor present) | 291 passed; ruff ok; traceability 80/94; 0 hardcoded numbers; 3 crates pass; design time 6 ms. |
| Walkthrough step 1 (pin) | Gitlink is `3e62455`; CLAUDE.md names the same pin; `test_monitor_checkout_is_the_pinned_commit` checks it. Compliant. |
| Step 2 (config) | `config/monitor.example.json`: repo `hadrian`, `landed_branch` main, `work_item_globs` feat/fix/docs/integrate-*. No `agent_name_pattern` (optional). Compliant. |
| Step 3 (start) | CLAUDE.md and README give `monitor/bin/start --config`, the dashboard address, stop. `cutover_check` is not mentioned (gap). |
| Step 4 (twelve stages) | CLAUDE.md maps 10 rows to roles chunk-start, edit, test, validate (x2), completed-mark, pre-push-suite, push, land, docs-scrub. `plan`, `plan-review`, `plan-land` have no logger (gap; plan.md exists already). Plan-level roles carry no work-item flags; work-item roles get them from `wf_event.py`. |
| Step 5 (id and citation) | `new_step_branch.py` makes the id once, writes `Work-Item:` in the first commit, cites `phase1#M-1` there only (F-42), maps M1 to M-1. Consistent. |
| Step 6 (briefs and test) | Three agent briefs have started/ended/decision lines; `test_monitor_briefs.py` runs every command against a scratch server, checks roles are among the twelve, work-item flags on stages 4-9 only, tree rows, and the pin. Deviation from the walkthrough's wording: briefs do not write `--work-item/--repo/--branch`; the wrapper adds them. Same result, not a conflict. |
| Waiting on Maxine | CLAUDE.md: no handoff to a person, held + HELD decision. Consistent with the walkthrough (waits are timed). |
| Build log (#87) | CLAUDE.md says `Agentic Workflow Monitoring Log.md` in two places and lists the three logs; HANDOFF.md line 89 agrees. **Inconsistency:** HANDOFF.md line 87 (Logging) still names `Phase_1_BUILD_LOG.md` as where each prompt is logged. Docs consistency only; no requirement is affected. Fix: change that line (editor's file, not mine). |
| Intent / requirements / spec | Workflow tooling only; no row or spec section is touched. |

**Gaps, not conflicts:** no commit on this branch cites `phase1#monitor-integration` (legacy row, as in run 8); plan-level stages 1-3 not logged; `cutover_check` not in the docs; HANDOFF.md line 87 as above.

**New questions:** none.

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 9 | 2026-12-15 | `phase1#monitor-integration` against walkthrough `3e62455` (log #89), commit `177e46b` + uncommitted | 0 | **COMPLIANT.** App untouched; empty-monitor copy passes (282 passed, 9 skipped); `compliance_check.py` ok (291 passed). One docs inconsistency noted (HANDOFF.md line 87). |

## Run 10 (2026-12-15): `phase1#monitor-integration` after the log #90 fixes

Branch `integrate-workflow-monitoring`, commit `177e46b` + uncommitted changes. Scope: `new_step_branch.py::create` restores a detached HEAD before deleting a half-made branch; new tests in `tests/unit/test_monitor_briefs.py` (owner table, real subprocess run) and `test_new_step_branch.py` (detached HEAD, third branch); HANDOFF.md logging line names `Agentic Workflow Monitoring Log.md`.

**Conflicts: 0.** No intent hard constraint is broken.

| Check | Result |
|---|---|
| App untouched | `git status` shows nothing under `src/` or `config/crate_config.toml`. |
| Empty-monitor copy | Copy of the tree with an empty `monitor/`: 284 passed, 13 skipped (monitor-dependent tests). |
| `compliance_check.py` | 297 passed; ruff ok; traceability 80/94; 0 hardcoded numbers; 3 crates pass; design time 6 ms. |
| Pin | Staged gitlink `3e62455`; CLAUDE.md names the same pin. |
| `phase1#` in commit messages | 0 on `origin/main..HEAD`. |
| Step ids with a dash | CLAUDE.md uses `phase1#M-1` and says the monitor ignores `phase1#M1`. |
| Waiting on Maxine | CLAUDE.md: no handoff to a person; held + HELD decision. Consistent. |
| HANDOFF.md | Line 87 now names `Agentic Workflow Monitoring Log.md` (run 9 inconsistency fixed); line 89 agrees (next entry #91, next question Q-24). |
| Intent / requirements / spec | Workflow tooling only; no row or spec section is touched. |

**Gaps, not conflicts:** README.md line 92 lists only `Phase_1_BUILD_LOG.md` and `Planning_Build_LOG.md`, not the Agentic log (docs consistency; fix in README). No commit cites `phase1#monitor-integration` (legacy row); plan-level stages not logged; `cutover_check` not in the docs.

**New questions:** none.

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 10 | 2026-12-15 | `phase1#monitor-integration` after log #90 fixes, commit `177e46b` + uncommitted | 0 | **COMPLIANT.** App untouched; empty-monitor copy passes (284 passed, 13 skipped); `compliance_check.py` ok (297 passed). HANDOFF.md fixed; README.md log table still omits the Agentic log. |
