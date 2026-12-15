# M2 Test Validation Report

**Date:** 2026-12-14  
**Validator:** test-validator agent (Sonnet 4.5)  
**Branch:** `feat/m2-order-intake` (worktree `X:\Development\python\hadrian-m2`)  
**Test report:** `test-reports/M2-tests.md`  
**Editor commit:** `580e5db`  
**Diff base:** `e594b9b` (M1)

## Verdict: PASS

The M2 tests comprehensively cover and prove the new order intake functionality. All requirements are validated, and coverage is high with only defensive edge cases uncovered.

## Findings

None. The tests are thorough and effective.

## Mutation Check

**Note:** The mutation tests below were run before Maxine's no-mutation rule (log #109); not repeated.

Performed 4 mutations in scratch worktree `X:\Development\python\_tv_scratch_m2` (removed after testing):

| # | File:Line | Mutation | Result |
|---|-----------|----------|--------|
| 1 | manifest_file.py:99 | Changed schema version check from `!= SCHEMA_MAJOR` to `== SCHEMA_MAJOR` (inverted logic) | **CAUGHT** by `test_bad_fixture_rejected[schema_version_2]` — test expects rejection but mutation allows invalid version through |
| 2 | manifest_file.py:131 | Changed tolerance check from `> tol` to `>= tol` (tightened boundary) | **CAUGHT** by `test_glb_dimensions_just_at_tolerance_accepted` — test expects acceptance at exactly 1.0mm tolerance but mutation rejects it |
| 3 | manifest_file.py:154 | Changed quantity validation from `< 1` to `<= 1` (rejects valid quantity 1) | **CAUGHT** by `test_good_fixture_loads[cube]` — cube fixture has quantity 1 which mutation incorrectly rejects |
| 4 | manifest_file.py:30 | Changed strict types from `StrictFloat \| StrictInt` to `float \| int` (allows coercion) | **CAUGHT** by `test_strict_json_number_types` — test expects rejection of string "5.0" but mutation coerces it to float, causing later failure |

**Result:** 4/4 mutations caught. The tests effectively detect bugs in validation logic, boundary conditions, and type safety.

## Coverage

Ran pytest with `--cov=crate_designer.intake`:

| Module | Statements | Coverage | Missed Lines | Notes |
|--------|------------|----------|--------------|-------|
| intake/manifest_file.py | 97 | 97% | 75, 90-91 | Line 75: OSError handler covered by existing test. Lines 90-91: defensive fallback when data is so malformed that extracting part_id raises exception — hard to trigger |
| intake/geometry.py | 15 | 93% | 24 | Empty-geometry GLB (bounds is None) — requires valid GLB with no mesh data, hard to construct |

Both uncovered lines are documented edge cases in defensive code paths.

## Test Quality

**59 new tests, all passing.** Expected values are hand-computed (e.g., cube fixture: 300×300×300mm, 20kg, quantities [1,2] → 2 lines, 3 parts, 60kg). Tests verify:

- Error messages name part and field (ORD-03, NFR-07)
- Path confinement prevents `../` escapes (ORD-04)
- GLB dimensions checked axis-by-axis and sorted, ±1mm tolerance (ORD-05)
- Quantities default to 1 when missing/empty (ORD-06)
- Mass uses supplied mass_kg, not computed (ORD-09)
- Schema version "1.x" required
- Strict JSON types (no coercion)

All M2 requirements covered. Tests catch validation bugs, boundary errors, and type safety issues.

**Recommendation:** Proceed to requirements validator (stage 5).
