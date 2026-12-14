# P0 test validation

## Section: 2026-12-14, test validator (stage 4)

**Plan step:** P0 (with M0 and the compliance fixes A1-A12). Branch `feat/m0-skeleton`, HEAD `53c3131` plus uncommitted changes.
**Verdict: GAPS FOUND** (2 real test gaps, 2 wrong claims in the builder's report, all minor; no failing or fake tests found).

### What I checked
- Re-ran the suite: **171 passed**. Coverage reproduced: **97 %** (878 statements, 29 missed).
- Read all changed source modules against the tests and the report. Expected values in the sampled tests are worked by hand, not taken from the code under test.
- Reviewed the two builder fixes:
  - `intake/manifest_file.py:58` (`field = ... if loc else "manifest"`): correct. A top-level non-object manifest now gives an `IntakeError` (422) rather than an `IndexError`. Covered by `test_top_level_must_be_an_object`; mutating the fallback name is caught.
  - `storage/local.py:13-18,45-48` (`_age_key`): correct for names matching `SAFE_NAME` (order IDs are `ORD-<10 hex>`, so splitting on the first `_` is safe). Numeric suffix ordering is covered by `test_latest_orders_collision_suffixes_numerically`.

### Findings

| # | Severity | File:line | Finding | Suggested test |
|---|---|---|---|---|
| 1 | gap | `design/designer.py:49-51` (`taken_m3 ... {"floor_bearer", "blocking"}`) | Foam volume for a **heavy** crate (blocking subtracted from the foam) is never asserted. Removing `"blocking"` from the role set survives all 171 tests. `foam_volume_m3` is only asserted for the light single-box crate (`test_designer.py:27`). It feeds foam cost, packaging mass and gross weight, so it also affects freight and the lift decision. | Heavy part (mass > `foam_only_max_kg`), qty 2: assert `foam_volume_m3 == interior - 2*unit_volume - bearers - blocking` worked by hand from the cut list. |
| 2 | gap | `design/designer.py:~80` (`foam_blocks_per_unit * n + foam_blocks_per_crate`) | `foam_blocks_est` is asserted only for n = 1 (`test_designer.py:28`, `4 * 1 + 6`). Changing `* n` to a constant survives. It drives pack labour in the cost. | Same part with qty 3: assert `foam_blocks_est == 4*3 + 6` and that the packing-labour line changes accordingly. |
| 3 | wrong claim in report | `test-reports/P0-tests.md` coverage row for `design/packer` | Says missed line 71 is "unreachable fallthrough guard `vol > limit`". Line 71 is actually the whole-empty-row `continue` (`packer.py:70-71`). The `vol > limit` filter is live (removing it is caught by `test_every_crate_is_no_larger_than_the_baseline`). | Fix the report. |
| 4 | dead code (note) | `design/packer.py:70-71` | `(ny - 1) * nx >= n` can never be true, because `ny = ceil(n / nx)` gives `(ny-1)*nx < n`. Mutating `>=` to `>` survives, and the lines are uncovered, for this reason. Not a test gap, but the report should say "provably dead" and the editor may delete it. | None (or delete the guard). |
| 5 | minor weak spot | `design/designer.py` placement loop (`i, j = instance % nx, instance // nx`) | Swapping the cell enumeration to the transposed order survives: positions stay a valid, non-overlapping set, but the instance-to-cell order is not asserted. Harmless for P0. | Optional: for 3 boxes in a 2x2 grid assert instance 1..3 land at (0,0), (1,0), (0,1). |
| 6 | wrong claim in report (minor) | `P0-tests.md`, "Requirement IDs covered" and `test_designer` "Would fail if" | The report lists the lift test as covering `<=`; this is accurate and verified. But "DES-05 / DES-17 errors lost their rule or part" is only partly checked: `test_part_over_box_rating_is_rejected` is a one-line description in the report that does not say it asserts `rule == "DES-17"`. I did not find it unasserted; confirm only. | None. |
| 7 | observation | `P0-tests.md` "Not covered" | The builder is right that `max_crate_gross_kg` is read by no design code (`grep` agrees). It is not listed as a P0 shortcut in `plan.md`, so this is a question for Maxine, not a test gap. | None until the cap is implemented. |

Finding 6 is low confidence; I kept it only because the report's "why" column is thin for about 40 tests (for example "storage: save never overwrites" with no worked values). Those tests do assert outcomes, so I do not count this as a gap.

### Mutation check
Scratch worktree at `../_tv_scratch`, with the uncommitted and untracked files copied in. Tests ran with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`. I confirmed the tests import the scratch code with a deliberate break (`lx < ly` made always true), which was caught. Note: my first batch gave false results from stale `.pyc` files, because restored files had the same size and mtime second. I deleted the caches and re-ran every mutation; the table below is the clean run. The worktree was removed afterwards.

| Mutation | Result |
|---|---|
| sanity: packer long-axis check made always true | caught |
| packer `lx < ly` to `<=` (long axis along x) | caught (`test_four_cubes_go_two_by_two`) |
| packer baseline `min(vols)` to `max(vols)` | caught |
| packer baseline filter `vol > limit` removed | caught (`test_every_crate_is_no_larger_than_the_baseline`) |
| packer empty-row guard `>=` to `>` | survived: dead code (finding 4), equivalent mutant |
| structure fork opening `along >= need` to `>` | caught (`test_forklift_skid_direction_boundary`) |
| structure skid `across` uses `out_w` | caught |
| structure end-strip blocking `ny + 1` to `ny` | caught |
| structure hold-downs per column to per row | caught |
| structure bearers per row not multiplied by `ny` | caught |
| structure cleat vertical minimum length removed | caught |
| structure `max(2, ...)` verticals to `max(1, ...)` | survived: equivalent (`ceil(L/s)+1 >= 2` for L > 0) |
| designer foam ignores blocking volume | **survived** (finding 1) |
| designer `foam_blocks_per_unit * n` made constant | **survived** (finding 2) |
| designer foam clamp `max(..., 0)` removed | survived: not reachable with real inputs (equivalent in practice) |
| designer cell enumeration transposed | survived (finding 5) |
| designer fastener factor 2 to 1 | caught |
| designer gross omits fasteners | caught |
| designer y placement uses `i` | caught |
| designer x wall clearance dropped | caught |
| designer heavy gap forced to 0 | caught |
| designer `blocked=False` | caught |
| designer lines filter removed | caught |
| cost freight `max` to `min` | caught |
| cost pack labour drops foam blocks | caught |
| cost piece count uses `len` instead of qty sum | caught |
| packaging `wrap_layers` dropped | caught |
| manifest tolerance `>` to `>=` | caught |
| manifest empty-location field name changed | caught |
| storage `_age_key` default suffix 1 to 0 | survived: equivalent (plain file still sorts below `-2`) |

Of 30 mutations: 22 caught; 8 survived, of which 5 are equivalent or unreachable and **2 are real gaps** (findings 1, 2) plus 1 minor (finding 5). None of these repeat the builder's list.

### Coverage
Whole package 97 %. Missed lines in changed files: `design/packer.py:71` (dead code, finding 4), `design/structure.py:32` (`qty <= 0` early return, never hit), `intake/geometry.py:20` (mesh with no geometry), `intake/manifest_file.py:56-57` (defensive `except` around the part-ID lookup), `intake/base.py` (Protocol only), `__main__.py` (starts uvicorn; deferred to DEP-01 / M11). These match the builder's list, apart from the wrong explanation of `packer.py:71` (finding 3).

### Other checks of the report's claims
- 171 tests, 138 new: reproduced.
- The builder's "added a test after `>=` mutants survived" is plausible: `test_surcharges_at_exactly_the_configured_limit_do_not_apply` exists and the two surcharge boundary tests are real.
- No test found that cannot fail, among those I mutated against. I did not mutate the web, blueprint or config tests.

---

## Section: 2026-12-14, test validator re-run after A13 / Q-18 (log #53)

**Re-run after A13 / Q-18 (log #53).** Branch `feat/m0-skeleton`, HEAD `53c3131` plus uncommitted changes. Scope: `design/packer.py`, `design/designer.py` (`_crate` lengthening loop, Q-19 note), `model/design.py` (`lengthened_mm`), `scripts/compliance_check.py`, the five rewritten tests, the new tests, and requirement rows DES-05(b) and DES-15(a).

**Verdict: GAPS FOUND** (3 minor test gaps in the new lengthening code, none of them a failing or fake test; the three gaps from my previous run are genuinely closed).

### What I checked
- Re-ran the suite: **180 passed**. Coverage reproduced: **97 %** (883 statements, 28 missed). `design/designer.py`, `design/packer.py`, `model/design.py`, `config.py`, `design/orient.py` are all at 100 %. Remaining misses are the ones listed in my first section (`structure.py:32`, `geometry.py:20`, `manifest_file.py:56-57`, `intake/base.py`, `__main__.py`); the old dead `packer.py:71` line is gone.
- Read the changed source against the DES-05(b) and DES-15(a) texts. The code does what the new text says: not-on-end candidates sort first, the loop lengthens by shortfall + one `foam_cut_increment_mm` until both outer and interior are longer than high, parts are shifted by `extra / 2` so end foam is equal, `lengthened_mm` is recorded, and DES-15(a) is measured on `interior_length - lengthened_mm`.
- Ran `scripts/compliance_check.py` in the scratch copy only: all measurements pass, new DES-05(b) column reads yes for all three crates. Note the sample order contains no lengthened crate, and the script is not under pytest, so its `best_fit_m3` and `never_on_end` expressions are untested (observation, not a finding).

### The five rewritten tests: faithful, not weakened
| Test | Old rule | New rule | Verdict |
|---|---|---|---|
| `test_compliance_fixes.py::test_crate_that_would_stand_on_end_is_returned_for_lengthening_not_rejected` | raise DES-05 | returns interior 150 x 150 x 325 and unit 100^3, no error | Faithful. Asserts the exact returned grid (hand-worked), so it also catches a silent re-orientation or a clamp. |
| `test_designer.py::test_single_light_part_end_to_end_by_hand` | unlengthened values | lengthened values: 23 mm, interior 207 x 144 x 177, outer 269 x 206 x 264, x = 36.5, foam, lumber list with new lengths, gross | Faithful and stronger than before: the cut list lengths, fasteners and gross are re-derived by hand with the new lengths, not copied from the code. |
| `test_designer.py::test_cube_part_is_lengthened_not_rejected` | cube rejected with rule and part | 43 mm, interior 227 x 184 x 197, outer 289 x 246 x 284, equal foam at both ends | Faithful. The old `rule`/`part_id` assertions moved to `test_part_over_box_rating_is_rejected` (DES-17), which still asserts both. |
| `test_packer.py::test_crate_height_equal_to_length_is_returned_not_rejected_boundary` | `==` raised | `==` returned as is, `<` returned as is | Faithful for the packer. It does not test the designer's handling of the `==` case (see finding 1). |
| `test_web.py::test_design_error_is_422_with_rule` | cube triggers 422 DES-05 | 31 kg part triggers 422 DES-17, `part_id == "A"`, nothing stored | Faithful. The route's DesignError-to-422 mapping and the "nothing published" check are kept; only the trigger changed because DES-05 can no longer fail. Mutating the mass check in `packaging.py` would be caught by it and by the unit test. |

The two other adjusted tests (`test_chosen_layout_never_larger_than_independent_baseline` and `test_crate_long_axis_is_x_and_no_whole_empty_row`) lost only the skip of cases that no longer raise, so they now cover more. The independent baseline helper in the first one uses the new lowest-height definition (`a` vertical, rows over `(b, c)` and `(c, b)`), matching DES-15(a).

### Previous gaps: closed
Each was re-checked by me with the same mutation as last time, in the scratch copy.
| Previous finding | Now | Evidence |
|---|---|---|
| 1 foam volume with blocking | closed | `test_heavy_crate_lengthening_centres_parts_and_foam_excludes_blocking`: removing `"blocking"` from the role set is caught. Foam worked by hand (13,395,329 mm3) and blocking volume summed from the cut list against the hand total. |
| 2 `foam_blocks_est` for n > 1 | closed | `test_foam_blocks_estimate_scales_with_quantity_and_drives_pack_labour` (qty 1 and 3, and the $ effect on packing labour): `foam_blocks_per_unit * n` made constant is caught. |
| 5 placement order | closed | `test_placement_order_three_boxes_in_a_two_by_two_grid`: transposed enumeration is caught. |
| 3, 4 (report wording, dead guard) | closed | Builder corrected the wording; the dead guard is deleted, and coverage of `packer.py` is 100 %. |

### Findings
| # | Severity | File:line | Finding | Suggested test |
|---|---|---|---|---|
| 1 | gap | `design/designer.py:49` (`... ) >= 0`), the boundary `short_by == 0` | The requirement says "lower than it is long", so height == length must be lengthened. Changing `>= 0` to `> 0` survives all 180 tests, because no designer-level test produces height exactly equal to length (inside or outside). The packer boundary test only covers `best_grid`. The 5 mm increment would be skipped and the crate would ship with height == length. | Build a case where the best fit has outer (or interior) height exactly equal to length, for example `settings_with` a bearer item whose thickness makes the cube's interior 184 x 184 x 184 (bearer 25 mm), or call `_crate` with a hand-made `Grid`. Assert `lengthened_mm == 5.0` and height < length afterwards. |
| 2 | weak test | `design/packer.py:77` (`on_end = lz >= lx`) | Changing `>=` to `>` survives. `test_packer_prefers_a_not_on_end_candidate_within_the_baseline` uses a clearly tall candidate (375 vs 350), so the tie (height == length, which DES-05(b) counts as on end) never decides the sort. Impact is small: a tied candidate would then beat a not-on-end one of larger surface and be lengthened instead. | Same layout as that test, with `base_h` chosen so the smaller-surface candidate has height exactly equal to length (for example height 350), and assert the not-on-end candidate still wins. |
| 3 | note (equivalent or unreachable with the default config; documented, no test required) | `design/designer.py:49-55` | (a) A loop that only checks the outer shortfall, or that keeps only the last step (`extra = step`), survives: with the default structure the outer height gap always exceeds the interior one, and one pass always suffices, since lengthening does not change heights. The interior term and the `while` (rather than `if`) are therefore never exercised. (b) `best_grid(..., part_id=...)` is accepted and ignored; dropping the argument at the call site survives. | None needed unless the structure changes. If M8 adds a config where the height depends on length, add a two-pass test. Consider deleting the unused `part_id` parameter, or adding the error in the milestone that uses it. |

None of these is high severity. Findings 1 and 2 are the ones I would like closed; finding 3 is a note.

### Mutation check
Scratch worktree `../_tv_scratch` (the repo is without `rsync`, so I copied the tree with `tar`, excluding `.git`, `.venv` and caches). Command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src timeout 60 python -m pytest -q -p no:cacheprovider -x`. Sanity: the baseline `min(vols)` to `max(vols)` break was caught in the scratch copy, so the scratch code was under test. The worktree and my temporary copies were removed afterwards; the main tree was never edited.

| # | Mutation | Result |
|---|---|---|
| 0 | sanity: packer baseline `min(vols)` to `max` | caught |
| 1 | packer sort key: `on_end` dropped (surface first) | caught (`test_packer_prefers_a_not_on_end_candidate_within_the_baseline`) |
| 2 | packer `on_end = lz >= lx` to `>` | **survived** (finding 2) |
| 3 | packer sort key reversed (prefers on-end) | caught |
| 4 | designer loop `>= 0` to `> 0` | **survived** (finding 1) |
| 5 | designer step drops `foam_cut_increment_mm` | caught by hang (60 s timeout, exit 124): after one pass the shortfall is exactly 0 and the step is 0 forever. It fails loudly rather than silently, but it is not a test failure. |
| 6 | designer loop ignores the interior shortfall (outer only) | survived: equivalent with the default structure (finding 3) |
| 7 | designer loop ignores the outer shortfall (interior only) | caught |
| 8 | designer lengthens `y` instead of `x` | caught by hang (timeout, exit 124): the length never grows |
| 9 | designer placement shift `extra / 2` to `extra` | caught |
| 10 | designer `lengthened_mm` recorded as 0 | caught |
| 11 | designer `extra = step` (last pass only) | survived: equivalent, single pass always suffices (finding 3) |
| 12 | designer structure not rebuilt after lengthening | caught by hang (timeout, exit 124): the outer length never grows |
| 13 | designer shift applied only when `extra > 5` | caught |
| 14 | designer drops `part_id=part_id` at the `best_grid` call | survived: the parameter is unused (finding 3) |
| 15 | previous gap: foam ignores blocking volume | caught |
| 16 | previous gap: `foam_blocks_per_unit * n` constant | caught |
| 17 | previous gap: transposed cell enumeration | caught |
| 18 | designer x pitch drops the blocking gap | caught |
| 19 | designer shift skipped for blocked (heavy) parts | caught |
| 20 | designer foam clamp `max(..., 0)` removed | survived: not reachable with real inputs (same as my first run) |

Of 21 runs (1 sanity, 20 mutations): 12 caught by a failing test and 3 caught by hang (5, 8, 12: timeouts in the lengthening loop, counted as caught); 6 survived, of which 2 are real gaps (4 and 2) and 4 are equivalent or unreachable (6, 11, 14, 20).

### Coverage
Whole package 97 %, 180 passed. Changed modules at 100 %: `design/designer.py`, `design/packer.py`, `design/orient.py`, `model/design.py`, `config.py`, `storage/local.py`. Other missed lines are unchanged since the first section: `design/structure.py:32`, `intake/geometry.py:20`, `intake/manifest_file.py:56-57`, `intake/base.py`, `__main__.py`. `scripts/compliance_check.py` is not measured (not under `src/`).

### Other checks
- The builder's report, new-test table and counts (180 tests, +9 net, 8 + 1 new, 5 rewritten, none deleted) match the code. The builder's own list of five mutations is reproduced (all caught). Their note that the removed increment hangs matches mine (mutation 5).
- The Q-19 PROTOTYPE note is asserted by a substring test (`max_crate_gross_kg` and `M8`). That is thin but enough for a note.
