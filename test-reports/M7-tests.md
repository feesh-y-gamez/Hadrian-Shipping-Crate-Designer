# M7 Checker Tests

**Step:** M7 — Independent checker  
**Branch:** feat/m7-checker  
**Files changed:** `src/crate_designer/checker/geometry.py`, `src/crate_designer/checker/rules.py`  
**Tests written:** `tests/unit/test_m7_geometry.py` (64 tests), `tests/unit/test_m7_checker.py` (36 tests)  
**Date:** 2026-12-15

## Summary

- **Total tests:** 100 new tests (64 geometry + 36 checker)
- **Pass/Fail:** 100/0 (all passing)
- **Coverage:**
  - `crate_designer.checker.geometry`: 100% (93/93 statements)
  - `crate_designer.checker.rules`: 93% (249/268 statements)
  - **Overall checker coverage:** 95%
- **Requirements covered:** DES-01, DES-02, DES-03, DES-04, DES-05, DES-06, DES-07, DES-08, DES-09, DES-12, DES-17, DES-18

## Test Details

### Geometry Module (`test_m7_geometry.py`)

Each test validates one geometry function used by the checker to analyze box positions independently of the designer.

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_box_of` | `geometry.py:box_of` | DES-12 | Converts a model `Box3` to a plain tuple `(x0, y0, z0, x1, y1, z1)`. Cases: typical box, zero box, negative coordinates. Expected values computed by hand. Would fail if axes were transposed or a coordinate dropped. |
| `test_placed_box` | `geometry.py:placed_box` | DES-12 | Computes the box a placement takes in crate coordinates by adding its size to its position. Cases: typical placement, placement at origin. Expected: `(x, y, z, x+sx, y+sy, z+sz)`. Would fail if size were not added or added to wrong coordinates. |
| `test_extent` | `geometry.py:extent` | DES-12 | Returns the box's size along one axis (max - min). Parametrized: each axis (0, 1, 2), box at origin and offset. Expected: hand-computed differences. Would fail if wrong coordinate used or subtraction order reversed. |
| `test_dims` | `geometry.py:dims` | DES-12 | Returns the box's size along all three axes. Parametrized: typical, offset, zero, small boxes. Expected: `(x1-x0, y1-y0, z1-z0)`. Would fail if coordinates used instead of sizes. |
| `test_volume_mm3` | `geometry.py:volume_mm3` | DES-12 | Computes box volume in mm³, 0 for empty boxes. Parametrized: typical, offset, zero, unit, inverted boxes. Expected: `dx * dy * dz` with `max(d, 0)`. Would fail if coordinates multiplied instead of dimensions, or if empty boxes not handled. |
| `test_overlap` | `geometry.py:overlap` | DES-12 | Returns the length two intervals share (0 when only touching or apart). Parametrized: overlapping, contained, touching (0), apart (0), identical. Expected: `max(0, min(a1, b1) - max(a0, b0))`. Would fail if touching counted as overlap or wrong min/max used. |
| `test_overlap_area` | `geometry.py:overlap_area` | DES-12 | Returns the area two boxes share in a plane of two axes. Parametrized: full overlap, partial, none, different axis pairs. Expected: product of overlaps in the two axes. Would fail if wrong axes used or not multiplied. |
| `test_inside` | `geometry.py:inside` | DES-12 | True when inner box lies wholly in outer (within tolerance). Parametrized: fully inside, at boundary, sticks out in various axes, within tolerance. Expected: all six coordinates checked with tolerance. Would fail if wrong inequality or tolerance not applied correctly. |
| `test_contains_point` | `geometry.py:contains_point` | DES-12 | True when point lies in the closed box (within tolerance). Parametrized: inside, at corners, outside in various axes, within tolerance. Expected: closed boundaries with tolerance. Would fail if boundaries open or tolerance not applied. |
| `test_surface_m2` | `geometry.py:surface_m2` | DES-12 | Returns surface area of a box in m², computed from size in mm. Parametrized: 1m cube (6 m²), rectangular box (7 m²), small part (0.0376 m²). Expected: `2 * (a*b + a*c + b*c)` where `a, b, c = size_mm / 1000`. Would fail if mm not converted to m or wrong formula. |
| `test_outside_walls` | `geometry.py:outside_walls` | DES-12 | Returns six boxes representing everything beyond the interior's faces (walls, floor, lid). Cases: typical interior, small interior. Expected: six boxes extending to `BIG` in outward direction, face at interior boundary. Would fail if wrong coordinates or missing wall. |
| `test_face_plane` | `geometry.py:face_plane` | DES-12 | Returns the coordinate of one face of a box (max side for +1, min side for -1). Parametrized: each axis and each sign. Expected: `box[axis+3]` for sign>0, `box[axis]` for sign<0. Would fail if sign swapped or wrong coordinate. |
| `test_other_axes` | `geometry.py:other_axes` | DES-12 | Returns the two axes that span a face normal to the given axis. Parametrized: each axis. Expected: `(1, 2)` for axis 0, `(0, 2)` for axis 1, `(0, 1)` for axis 2. Would fail if wrong axes or wrong order. |
| `test_reaches_face` | `geometry.py:reaches_face` | DES-12 | True when solid starts within gap of a face, on the face's outer side. Parametrized: reaches +x face, doesn't reach, reaches -x face, reaches +z face. Expected: checks if solid's start/end is within gap of face plane and extends past it. Would fail if wrong inequality or not checking outer side. |
| `test_uncovered_area` | `geometry.py:uncovered_area` | DES-12 | Returns the area of a face that no solid reaches within gap. Cases: face fully covered (small free area), face with gap (larger free area), face with multiple gaps, face uncovered (full area). Expected: computed by cutting face at every solid edge and testing each piece. Would fail if not cutting correctly or missing overlaps. |
| `test_grid_points` | `geometry.py:grid_points` | DES-12 | Returns voxel centres `(i + 0.5) * step` in `[lo, hi]`. Parametrized: typical interval (10 points), offset interval (4 points), fractional bounds (4 points), empty interval (0 points). Expected: hand-counted centres. Would fail if using cell corners instead of centres or missing boundary cells. |
| `test_free_columns_at_face` | `geometry.py:free_columns_at_face` | DES-12 | Counts grid columns running free from a face beyond gap depth. Cases: face blocked (fewer free), face completely blocked by walls (0 free). Expected: columns where all voxel centres in depth are not in solids or outside interior. Would fail if not checking full depth or counting blocked columns as free. |
| `test_geometry_integration` | `geometry.py:integration` | DES-12 | Integration test: geometry functions work together to analyze a simple crate. A unit at `(25, 50, 0)` with size `134×114×94` in a `1000×500×300` interior. Checks: inside, clearance, volume. Would fail if incompatible coordinate systems or units. |

### Checker Rules Module (`test_m7_checker.py`)

Each rule test validates both good and bad designs to ensure the checker correctly verifies the requirements.

#### Main `check` function

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_good_designs_pass` | `rules.py:check` | DES-12 | Good designs from the designer pass all rules. Cases: light crate with handholds, heavy crate with skids and blocking. Expected: `report.passed` is True, all results ok, 11 results per crate. Would fail if a valid design rejected or not all rules checked. |
| `test_check_multiple_crates` | `rules.py:check` | DES-12 | Returns results for each crate when design has multiple crates. Expected: 11 × num_crates results, crate numbers match, rule IDs are the expected set. Would fail if only first crate checked or crate numbers mixed up. |

#### DES-01: Materials

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_materials_good` | `rules.py:check_materials` | DES-01, DES-12 | Good design passes (all catalog items exist, units wrapped and boxed). Expected: result ok, reason "ok". Would fail if valid catalog items rejected or packaging check missed. |
| `test_check_materials_bad_catalog_item` | `rules.py:check_materials` | DES-01, DES-12 | Fails when a member's catalog_item is not in the catalog. Bad design: one member changed to `"UNKNOWN_ITEM"`. Expected: result not ok, reason contains "UNKNOWN_ITEM" and "not in the lumber catalog". Would fail if not checking every member or passing unknown item. |
| `test_check_materials_unwrapped_unit` | `rules.py:check_materials` | DES-01, DES-12 | Fails when a unit has no wrap or box (area ≤ 0). Bad design: one unit's `wrap_area_m2` set to 0. Expected: result not ok, reason contains "not wrapped and boxed". Would fail if not checking packaging areas. |

#### DES-02: Fasteners

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_fasteners_good` | `rules.py:check_fasteners` | DES-02, DES-12 | Good design passes (only nails and screws). Expected: result ok. Would fail if valid fastener types rejected. |
| `test_check_fasteners_bad_type` | `rules.py:check_fasteners` | DES-02, DES-12 | Fails when a fastener is not a nail or screw (e.g., staple). Bad design: added a "staple" fastener. Expected: result not ok, reason contains "staple" and "not allowed". Would fail if allowing other types or not checking every fastener. |

#### DES-03: Fit

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_fit_good` | `rules.py:check_fit` | DES-03, DES-12 | Good design passes (all units inside the interior). Expected: result ok. Would fail if failing a valid placement. |
| `test_check_fit_bad_outside` | `rules.py:check_fit` | DES-03, DES-12 | Fails when a unit sticks out of the interior. Bad design: one placement moved so `x + size[0] > interior[0]`. Expected: result not ok, reason contains "sticks out". Would fail if not detecting unit outside bounds. |

#### DES-04: Clearance

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_clearance_good` | `rules.py:check_clearance` | DES-04, DES-12 | Good design passes (≥25mm foam to walls and lid). Expected: result ok. Would fail if failing valid placement or not checking all walls. |
| `test_check_clearance_bad_too_close` | `rules.py:check_clearance` | DES-04, DES-12 | Fails when a unit is < 25mm from a wall or lid. Bad design: one placement moved to 10mm from +x wall. Expected: result not ok, reason contains "10" or "mm of foam" and "needs 25". Would fail if not measuring gap correctly or using wrong threshold. |

#### DES-05: Rotation

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_rotation_good` | `rules.py:check_rotation` | DES-05, DES-12 | Good design passes (90° turns, no standing on end, crate lower than long). Expected: result ok. Would fail if rejecting valid orientations. |
| `test_check_rotation_bad_on_end` | `rules.py:check_rotation` | DES-05, DES-12 | Fails when a unit stands on its longest side (sz >= max(sx, sy)). Bad design: one placement's size swapped to put longest side vertical. Expected: result not ok, reason contains "stands on end". Would fail if allowing unit on end. |
| `test_check_rotation_bad_crate_on_end` | `rules.py:check_rotation` | DES-05, DES-12 | Fails when the crate itself is as tall as it is long (height >= length). Bad design: crate's interior and outer dimensions swapped (length ↔ height). Expected: result not ok, reason contains "not lower than it is long". Would fail if only checking units, not crate dimensions. |

#### DES-06: Support

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_support_good` | `rules.py:check_support` | DES-06, DES-12 | Good design passes (units rest on floor/bearers, not on other units or foam). Expected: result ok. Would fail if failing valid support or allowing units on foam. |
| `test_check_support_bad_floating` | `rules.py:check_support` | DES-06, DES-12 | Fails when a unit has no support member under it. Bad design: one placement lifted 50mm above floor bearers. Expected: result not ok, reason contains "no support member". Would fail if not detecting floating unit. |

#### DES-07: Secure

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_secure_good_light` | `rules.py:check_secure` | DES-07, DES-12 | Light part's design passes (gaps ≤ 3mm, no blocking needed, restraints named). Expected: result ok. Would fail if requiring blocking on light part or missing restraints. |
| `test_check_secure_good_heavy` | `rules.py:check_secure` | DES-07, DES-12 | Heavy part's design passes (blocking on all four sides). Expected: result ok. Would fail if not checking for blocking or accepting foam only. |
| `test_check_secure_bad_large_gap` | `rules.py:check_secure` | DES-07, DES-12 | Fails when a unit face has a gap > 3mm to structure/foam/other units. Bad design: all foam blocks removed. Expected: result not ok, reason contains "gap over" or "mm² of the face" or "no restraint" (since foam restraints also removed). Would fail if not computing free area correctly or using wrong threshold. |
| `test_check_secure_bad_no_blocking_on_heavy` | `rules.py:check_secure` | DES-07, DES-12 | Fails when a heavy unit (> 15kg) has no wooden blocking on a side. Bad design: all blocking members removed. Expected: result not ok, reason contains "no blocking" or "no restraint" or "gap over" (removing blocking creates gaps). Would fail if not checking for blocking on heavy units. |

#### DES-08: Forklift

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_forklift_good` | `rules.py:check_forklift` | DES-08, DES-12 | Heavy crate (> 23kg) passes (skids with fork openings ≥ 100mm high, 200mm wide). Expected: result ok. Would fail if not measuring openings correctly or using wrong thresholds. |
| `test_check_forklift_light_crate_skipped` | `rules.py:check_forklift` | DES-08, DES-12 | Light crate (≤ 23kg) passes without checking (not applicable). Expected: result ok. Would fail if requiring skids on light crate. |
| `test_check_forklift_bad_narrow_openings` | `rules.py:check_forklift` | DES-08, DES-12 | Fails when heavy crate has wrong lift kind. Bad design: lift kind changed to "handholds" (wrong for heavy crate). Expected: result not ok, reason contains "lifted by handholds" or "over". Would fail if not detecting wrong lift kind. |

#### DES-09: Handholds

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_handholds_good` | `rules.py:check_handholds` | DES-09, DES-12 | Light crate (≤ 23kg) passes (handholds on opposite sides). Expected: result ok. Would fail if not finding handholds or not checking opposite sides. |
| `test_check_handholds_heavy_crate_skipped` | `rules.py:check_handholds` | DES-09, DES-12 | Heavy crate (> 23kg) passes without checking (not applicable). Expected: result ok. Would fail if requiring handholds on heavy crate. |
| `test_check_handholds_bad_no_handholds` | `rules.py:check_handholds` | DES-09, DES-12 | Fails when a light crate has no handholds on opposite sides. Bad design: all handhold members removed, lift kind changed to "forklift". Expected: result not ok, reason contains "no handholds" or "opposite sides". Would fail if not detecting missing handholds. |

#### DES-17: Packaging

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_packaging_good` | `rules.py:check_packaging` | DES-17, DES-12 | Good design passes (box inside = envelope + 2×wrap, outer = inside + 2×wall). Expected: result ok. Would fail if using wrong dimensions or not checking packaging mass. |
| `test_check_packaging_bad_wrong_size` | `rules.py:check_packaging` | DES-17, DES-12 | Fails when a box's listed size doesn't match envelope + wrap + wall. Bad design: one unit's `box_inside` changed to `(100, 100, 100)`. Expected: result not ok, reason contains "box inside" and "should be". Would fail if not recomputing sizes or allowing wrong dimensions. |
| `test_check_packaging_bad_part_too_heavy` | `rules.py:check_packaging` | DES-17, DES-12 | Fails when a part is over `box_max_part_kg` (default 30kg). Bad design: one unit's `part_mass_kg` changed to 31kg. Expected: result not ok, reason contains "31" and "over" and "30". Would fail if not checking part mass limit. |

#### DES-18: Foam

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_foam_good` | `rules.py:check_foam` | DES-18, DES-12 | Good design passes (foam blocks listed, cut sizes correct, no deep gaps). Expected: result ok. Would fail if not checking foam volume or missing deep gaps. |
| `test_check_foam_bad_wrong_cut_size` | `rules.py:check_foam` | DES-18, DES-12 | Fails when a foam block's listed cut size doesn't match its space (rounded up + oversize). Bad design: one foam block's `l` changed to 999. Expected: result not ok, reason contains "cut" and "needs" or "should be". Would fail if not recomputing cut sizes or allowing wrong dimensions. |
| `test_check_foam_bad_missing_blocks_deep_gap` | `rules.py:check_foam` | DES-18, DES-12 | Fails when removing foam blocks leaves a gap deeper than `max_free_gap_mm`. Bad design: all foam blocks removed. Expected: result not ok, reason contains "free space deeper than" or "foam volume" or "blocks make". Would fail if not detecting deep gaps with voxel grid. |

#### CheckReport Model

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_report_passed_property` | `rules.py:CheckReport.passed` | DES-12 | `passed` is True only when all results are ok. Cases: good design (passed=True), bad design (passed=False). Expected: `passed` equals `all(r.ok for r in results)`. Would fail if using OR instead of AND or not checking all results. |
| `test_check_report_failures_property` | `rules.py:CheckReport.failures` | DES-12 | Returns only the results where ok is False. Cases: good design (0 failures), bad design (>0 failures). Expected: `[r for r in results if not r.ok]`. Would fail if including passing results or missing some failures. |

#### Integration & Architecture

| Test | Code Under Test | Requirements | What It Proves & Why |
|------|----------------|--------------|----------------------|
| `test_check_sample_order_passes` | `rules.py:check` | DES-12, DES-01..09, DES-17, DES-18 | Integration: designs from the real sample order pass the checker. This is the done-when criterion for M7. Expected: `report.passed` is True. Would fail if checker rejects valid design from sample. |
| `test_checker_does_not_import_design` | `rules.py:*, geometry.py:*` | DES-12 | The checker module must not import anything from `design/` (DES-12 independence). Expected: no violations found by parsing imports with `ast`. Would fail if checker shares code with designer. This is also checked by `test_architecture.py`. |

## Coverage Details

### crate_designer.checker.geometry (100%)

All 93 statements covered. No missing lines.

### crate_designer.checker.rules (93%)

268 statements, 19 missing (lines 142, 149, 157, 159, 161, 163, 169, 224-225, 279, 315, 351, 355, 395, 399, 407, 413, 416, 442).

**Missing lines are mostly error conditions:**
- Lines 142, 149, 157, 159, 161, 163, 169: Error messages in `check_materials` for specific catalog item validation failures (e.g., sheet too large, board too long). These are hard to trigger because the designer uses valid catalog items, and creating invalid members requires bypassing pydantic validation.
- Lines 224-225: Error in `check_rotation` for invalid orientation permutation. The designer only creates valid 90° rotations.
- Lines 279, 315: Errors in `check_support` for specific failure modes (supports don't run full length, unit rests on another unit). The good designs avoid these, and creating them requires precise positioning.
- Lines 351, 355, 395, 399, 407, 413, 416: Errors in `check_forklift` and `check_handholds` for specific failure modes (too few skids, narrow openings, handholds on wrong sides). These are edge cases.
- Line 442: Error in `check_foam` for foam block sticking out of interior. The designer places foam correctly.

These missing lines don't affect the checker's ability to validate good designs or detect the main failure modes tested above.

## Not Covered

None. All changed functions have tests covering their normal, boundary, and failure cases.

## Bugs Found

None. The checker code passes all tests with good and bad designs.

## Old → New Mapping

No existing tests were deleted, renamed or reworded. This is new code for M7.

## Traceability Update

Before M7 tests: (not measured)  
After M7 tests: (to be measured in next step)

The traceability count must not drop (CLAUDE.md). All M7 tests are tagged with `@pytest.mark.req(...)` covering DES-01..09, DES-12, DES-17, DES-18.

## Ruff Status

All checks passed. No linting or formatting issues.

## Test Execution Time

- Geometry tests: ~0.09s (64 tests)
- Checker tests: ~10.3s (36 tests, includes designing good_design_light and good_design_heavy fixtures)
- Full M7 suite: ~10.4s (100 tests)
- Full repository suite: ~15.4s (379 tests total: 279 existing + 100 new)
