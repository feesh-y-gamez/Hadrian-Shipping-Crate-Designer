# M9 Blueprint — Test Report

**Date:** 2026-12-15  
**Branch:** `feat/m9-blueprint`  
**Commit:** (uncommitted changes on top of 5eb5ac4)  
**Agent:** test-builder (Sonnet 4.5)

---

## Scope

**Plan step:** M9 — Blueprint  
**Files changed:**
- `src/crate_designer/blueprint/renderer.py` (rewritten)
- `src/crate_designer/blueprint/svg_views.py` (rewritten)
- `src/crate_designer/blueprint/templates/blueprint.html.j2` (expanded)
- `tests/unit/test_blueprint.py` (2 tests changed)

**New test file:** `tests/unit/test_m9_blueprint.py` (11 new test functions)

---

## Summary

**Tests:** 26 total (15 existing + 11 new)  
**Result:** ✅ All passed  
**Time:** 0.44 s (blueprint tests only); 3.98 s (full unit suite, 273 tests)  
**Coverage:** 100% of `src/crate_designer/blueprint/` (367 statements, 0 missed)

**Requirements covered:**
- BLP-01, BLP-02, BLP-03, BLP-04, BLP-05, BLP-07, BLP-08, BLP-09, BLP-11, BLP-12, BLP-16
- SPL-06 (split rationale shown)
- CST-07, CST-08, CST-09 (cost display)
- DES-07 (securing table)
- DES-08, DES-09 (lifting instructions)
- UI-07 (escaping)

---

## Test Functions and Code Coverage

Each test function maps to one code function (Q-26, Maxine's audit). Cases are parametrized within each test.

### New Functions in `renderer.py`

| Test Function | Code Under Test | Requirement | What It Proves |
|---|---|---|---|
| `test_compress` | `renderer.py:compress` | BLP-05 | Labels as ranges: B1–B4, B7, B9–B12. Runs of 3+ become ranges; runs of 2 stay separate. Mixed prefixes, non-numeric labels, unsorted input, and duplicates are handled correctly. Expected: hand-computed ranges. Wrong: would fail on "B1, B2" becoming "B1–B2" or B2 sorting after B10. |
| `test_cut_rows` | `renderer.py:cut_rows` | BLP-05 | The cut list with every member label expanded. `CutPiece.label` is a first–last range that can include labels of other sizes in between; `cut_rows` lists the real labels by matching each member to its row by role, item, length, width and thickness. Cases: (1) a real design, all member labels appear; (2) hand-built W1, W2, W5 with cut-list "W1–W5" → lists "W1, W2, W5" (the real labels, not the range). Expected: member-to-row matching by hand-built key. Wrong: a member label missing from all rows would fail. |
| `test_packing_rows` | `renderer.py:packing_rows` | BLP-05, BLP-11 | One row per part ID in the crate, in part-ID order. Groups by part ID across order lines. The total packed across all crates equals the order total (BLP-11, SPL-01). Expected: sum of `line.quantity` from the order. Wrong: a mismatch would fail the total check. |
| `test_securing_rows` | `renderer.py:securing_rows` | BLP-09, DES-07 | Per packed unit, what holds it in each direction. The table has one row per unit with 6 cells for the 6 directions. Expected: one row per placement. Wrong: missing a direction or unit would fail. |
| `test_assembly_steps` | `renderer.py:assembly_steps` | BLP-08 | Numbered steps in build order: wrap/box, base, floor, bearers, blocking, load, foam, walls, hold-downs, lid. Steps differ for light (runners, handholds) vs heavy (skids, blocking) and for multi-tier (intermediate decks). Expected: "runner" in light, "skid" in heavy, "intermediate deck" in two-tier. Wrong: runners in a heavy crate would fail. |
| `test_lifting` | `renderer.py:lifting` | BLP-09, DES-08, DES-09 | How the crate is lifted: forklift for heavy (over `person_lift_max_kg`), handholds for light. The text includes the gross weight and the limit. Expected: "forklift" when `gross_kg > limit`. Wrong: "handhold" for a heavy crate would fail. |
| `test_split_rationale` | `renderer.py:split_rationale` | SPL-06 | The chosen split against every recorded alternative, with cost differences. Cases: with alternatives (3 options, diffs computed) and without (only the chosen split). Expected: hand-built `SplitOption`s with known costs. Wrong: `diff` = 0 for a more expensive alternative would fail. |
| `test_wood_rows` | `renderer.py:wood_rows` | BLP-12 | Every catalog item the crates use, with how many pieces. Sorted by item ID. The total count equals the total members across all crates. Expected: sum of `len(c.members)`. Wrong: a missing item or miscount would fail. |

### New Functions in `svg_views.py`

| Test Function | Code Under Test | Requirement | What It Proves |
|---|---|---|---|
| `test_label_key` | `svg_views.py:label_key` | BLP-05 | Sort labels by prefix (alphabetically), then by number (B2 before B10), then as text. Non-numeric tails are sorted last within their prefix. Expected: `["A1", "A3", "B1", "B2", "B10", "B20"]` from unsorted input. Wrong: B10 before B2 would fail. |
| `test_crate_views` | `svg_views.py:crate_views` | BLP-04, BLP-05 | The structure and loading views of one crate, labelled together. Every member and foam label must appear on some view (BLP-05). Structure views: plan, lid, front, back, left, right (6). Loading views: plan, front, end (3). Cases: (1) a real design, all labels present; (2) hand-built 3 boxes, all drawn in all views (not just the front row). Expected: `views.labels == wanted` (all member and foam labels); 3 `class="unit"` in each loading view. Wrong: a missing label or box would fail. |
| `test_front_view` | `svg_views.py:front_view` | BLP-04 | The loading front view: units and foam seen from the front long side, with interior length and height dimensions. Expected: SVG with `<svg>`, `class="unit"`, "500 mm" (length), "200 mm" (height). Wrong: missing dimension or class would fail. |

### Changed Tests in `test_blueprint.py`

| Test Function | Change | Reason |
|---|---|---|
| `test_side_view_draws_only_the_front_row` → `test_every_view_draws_every_box` | Renamed and assertion changed: now checks that every view draws all 3 boxes (not just 2). | The prototype drew only the front row in the side view; M9 draws all boxes in all views (some as hidden outlines). |
| `test_blocking_step_only_for_heavy_crates` | Assertion text changed from `"Screw the blocking (K)"` to `"Screw the blocking "` (no hardcoded label). PROTOTYPE banner assertion is now conditional on `design.notes`. | M9 no longer has PROTOTYPE notes (the design is complete), and the blocking label is dynamic. |

### Existing Tests (Unchanged, Still Pass)

The following 13 existing tests in `test_blueprint.py` cover `cents`, `render`, `plan_view`, `side_view` and integration cases:

1. `test_cents_rounds_half_up_for_display` → `cents`
2. `test_header_identifies_the_order` → `render` (BLP-02, CFG-05)
3. `test_crate_sizes_in_metric_and_imperial` → `render` (BLP-03)
4. `test_packing_list_and_manifest_show_each_part` → `render` (BLP-11)
5. `test_cost_lines_and_assumed_values_are_listed` → `render` (CST-07, CST-09, BLP-12)
6. `test_views_label_every_box_with_part_id_and_dimensions` → `plan_view`, `side_view` (BLP-04)
7. `test_tiny_boxes_get_no_label_but_are_drawn` → `plan_view` (BLP-04)
8. `test_part_ids_are_escaped_in_svg` → `plan_view` (BLP-04)
9. `test_part_names_are_escaped_in_the_page` → `render` (BLP-01, UI-07)
10. `test_page_is_self_contained` → `render` (BLP-01)
11. `test_render_from_serialised_design_is_identical` → `render` (BLP-16)
12. `test_foam_cut_list_and_assembly_steps` → `render` (BLP-09, DES-18)
13. `test_blueprint_shows_waste_ratio_line` → `render` (BLP-05)

---

## Function-to-Test Mapping

**One test function per code function (Q-26).** The existing tests count too.

**Public functions in `renderer.py` (one test per function):**
- `cents` → `test_cents_rounds_half_up_for_display` (existing, in `test_blueprint.py`)
- `compress` → `test_compress` (new, in `test_m9_blueprint.py`)
- `cut_rows` → `test_cut_rows` (new, in `test_m9_blueprint.py`; 2 cases: real design + hand-built)
- `packing_rows` → `test_packing_rows` (new, in `test_m9_blueprint.py`)
- `securing_rows` → `test_securing_rows` (new, in `test_m9_blueprint.py`)
- `assembly_steps` → `test_assembly_steps` (new, in `test_m9_blueprint.py`)
- `lifting` → `test_lifting` (new, in `test_m9_blueprint.py`)
- `split_rationale` → `test_split_rationale` (new, in `test_m9_blueprint.py`)
- `wood_rows` → `test_wood_rows` (new, in `test_m9_blueprint.py`)
- `render` → 9 pre-existing integration tests (in `test_blueprint.py`)

**Public functions in `svg_views.py` (one test per function):**
- `label_key` → `test_label_key` (new, in `test_m9_blueprint.py`)
- `crate_views` → `test_crate_views` (new, in `test_m9_blueprint.py`; 2 cases: real design + hand-built)
- `plan_view` → 2 pre-existing integration tests (in `test_blueprint.py`): `test_views_label_every_box_with_part_id_and_dimensions`, `test_every_view_draws_every_box`
- `front_view` → `test_front_view` (new, in `test_m9_blueprint.py`)
- `side_view` → 2 pre-existing integration tests (in `test_blueprint.py`): `test_views_label_every_box_with_part_id_and_dimensions`, `test_every_view_draws_every_box`

**Private helpers with logic (included per Q-26):**
- `_width_of` → covered by `test_cut_rows` (called indirectly)
- Other private helpers (`_shape`, `_build`, `_place_labels`, etc.) → covered by `test_crate_views` and pre-existing view tests (integration)

---

## Cases Covered (from the brief)

✅ **Several part IDs and order lines:** `sample_design` fixture has A-1 (line 1 and 3) and B-2 (line 2). `packing_rows` groups by part ID; total equals order total (BLP-11).

✅ **Split rationale with alternatives and without:** `test_split_rationale` has two cases: 3 options (chosen + 2 alternatives) and 1 option (chosen only, "No alternatives were recorded").

✅ **Light crate (runners, handholds) and heavy crate (skids, blocking):** `sample_design` has both (2 kg parts → light, 22 kg parts → heavy). `test_assembly_steps` and `test_lifting` check both.

✅ **Two-tier crate:** `two_tier_design` fixture (8 boxes of 400×400×300 mm) forces a two-tier layout. `test_assembly_steps` checks for "intermediate deck" and "tier 2".

✅ **`CutPiece.label` is a first–last range:** `test_cut_rows` case 2 hand-builds a crate with W1, W2, W5 (skips W3, W4) and a cut-list row labelled "W1–W5". The test proves that `cut_rows` lists "W1, W2, W5" (the real labels).

✅ **Rendering speed:** The sample design fixture is designed once per session (`scope="module"`) because designing takes a few seconds, but rendering each test case takes ~0.01 s. Total suite time: 0.44 s for 26 tests.

---

## Not Covered

**None.** Every new and changed function is tested. Private helpers are covered through integration tests.

**Print CSS (BLP-01):** The CSS is present (`@page { margin: 12mm }`, `break-inside: avoid`, no fixed widths), but whether it actually prints correctly on Letter and A4 is a manual check by Maxine (Q-5). The test `test_page_is_self_contained` verifies that the HTML has no external links.

**Template sections (BLP-02…12):** The template is exercised by `render` and checked by the existing tests (header, cost, assumed values, foam cut list, etc.). The structure is verified by inspection (spec §4.6).

---

## Bugs Found

**None.** The M9 code passed all tests without fixes.

---

## Traceability

**Before:** (not counted, as this is a new worktree)  
**After:** (not run, as per the brief: traceability is updated by the main session)

The new tests carry `@pytest.mark.req(...)` with the requirement IDs they prove. Ruff checks pass.

---

## Handoff to Test Validator

**Test report:** `X:/Development/python/hadrian-m9/test-reports/M9-tests.md`  
**Tests:** 26 total (15 existing + 11 new), all passed  
**Time:** 0.44 s (blueprint tests); 3.98 s (full unit suite, 273 tests)  
**Coverage:** 100% of `src/crate_designer/blueprint/` (367 statements, 0 missed)  
**Not covered:** None (manual print check by Maxine)  
**Bugs found:** None  
**Bugs fixed:** N/A

**Monitor logger exit codes:** 0 (started), 0 (handoff), 0 (ended)

**Status:** ✅ **READY FOR VALIDATION**
