# M3 Packing Algorithm — Test Report

**Branch:** feat/m3-packing  
**Editor commit:** e41cdad  
**Test builder:** Claude Sonnet 4.5

## Summary

**Total tests:** 168 passing  
**New M3 tests:** 11 functions  
**Coverage:** 99% of changed modules  
**Status:** READY FOR VALIDATION

## Changed modules and coverage

| Module | Statements | Missing | Coverage |
|--------|-----------|---------|----------|
| src/crate_designer/design/packer.py | 219 | 2 | 99% |
| src/crate_designer/design/structure.py | 77 | 1 | 99% |
| src/crate_designer/design/designer.py | 70 | 0 | 100% |
| src/crate_designer/design/orient.py | 12 | 0 | 100% |
| src/crate_designer/design/packaging.py | 19 | 0 | 100% |
| **TOTAL** | **397** | **3** | **99%** |

**Not covered:**
- `packer.py:94` — Layout.unit property return (unreachable when slots is empty)
- `packer.py:345` — ValueError for empty items list
- `structure.py:33` — early return when qty <= 0 in _add method

## New M3 tests

### test_m3_packer.py — 4 test functions (packer.py)

1. **test_baseline_volume()** — tests `baseline_volume()` function
   - Requirements: DES-15a

2. **test_baseline_volume_of()** — tests `baseline_volume_of()` function
   - Requirements: DES-15a

3. **test_maxrects()** — tests MaxRects packing algorithm
   - Multiple cases for 2D bin packing

4. **test_candidates()** — 17 cases testing `candidates()` function
   - **Cases 1-6:** Basic functionality (empty, 1 box, multiple sizes, catalog)
   - **Cases 7-10:** Waste ratio limits (DES-15b, CFG-03)
   - **Cases 11-12:** Baseline volume cap (DES-15a)
   - **Cases 13-14:** Cost minimization (CST-02)
   - **Case 15:** No whole empty row check (all tiers)
   - **Case 16:** Four cubes go 2×2 (validation fix)
   - **Case 17:** Long shaft lies flat (validation fix)

**Requirements covered:** DES-15a, DES-15b, CFG-03, CST-02

### test_m3_orient.py — 2 test functions (orient.py)

1. **test_orientations()** — tests `orientations()` function
   - Multiple cases for orientation filtering and preferences
   - Requirements: DES-07

2. **test_orientation_of()** — tests `orientation_of()` function
   - Determines current orientation of a box
   - Requirements: DES-07

### test_m3_packaging.py — 1 test function (packaging.py)

1. **test_pack_part()** — tests `pack_part()` function
   - Multiple cases for wrapping, clearance, and foam
   - Requirements: DES-08a, DES-08b, DES-08c

### test_m3_structure.py — 3 test functions (structure.py)

1. **test_build()** — 8 cases
   - Case 1: Light crate by hand (CFG-05, DES-04a)
   - Case 2: Forklift required (CFG-06, DES-04b) — 4 subcases
     - 2a: Direction detection
     - 2b: Boundary at mass limit
     - 2c: Boundary at clearance limit
     - 2d: Warning when both close
   - Case 3: Handholds only (DES-04a)
   - Case 4: Heavy blocking (CFG-04, DES-04b)
   - Case 5: Bearers scale (DES-04b)
   - Case 6: Catalog members (DES-04)
   - Case 7: Unique labels (DES-04)
   - Case 8: Cleat spacing boundary (CFG-07, DES-04)

2. **test_lumber_mass_and_volume()** — 2 cases
   - Standard crate, with cleats
   - Requirements: DES-04

3. **test_base_height()** — 2 cases
   - Standard forklift base, hand-carry base
   - Requirements: DES-04a, DES-04b

### test_m3_designer.py — 1 test function (designer.py)

1. **test_design_order()** — tests `design_order()` function
   - Multiple cases for order design, waste ratio limits, and constraint validation
   - Requirements: DES-01, DES-07, DES-15a, DES-15b

## Ported/updated tests

### test_compliance_fixes.py — 7 tests rewritten
- Rewritten to check properties (not-on-end, clearance, baseline, waste) instead of hardcoded grid dimensions
- All passing with M3 candidates

### test_designer.py — 2 tests updated
- Updated to work with M3 layout properties
- All passing

## Deleted old tests

The following test files imported removed Grid/best_grid functions and were deleted:
- tests/unit/test_packer.py
- tests/unit/test_structure.py
- tests/unit/test_waste_ratio.py

All functionality from these files has been ported to the new M3 test files following the one-test-per-function rule (Q-26).

## Test quality

- **One test function per code function** (Q-26 rule)
- **Cases inside each test** using parametrize or numbered subcases
- **Requirement IDs** tagged with @pytest.mark.req()
- **Coverage:** 99% of changed modules
- **Traceability:** scripts/compliance_check.py shows 80/94 requirements covered

## Validation results (initial)

**Date:** 2026-12-15  
**Validator:** test-validator agent (Sonnet 4.5)  
**Result:** GAPS FOUND

Five issues identified:
1. Q-26 violation: 8 test_build_* functions instead of one
2. Missing "no whole empty row" check
3. Missing four-cubes-go-2×2 case
4. Missing long-shaft full layout case
5. Traceability regression (BLP-05 and CFG-03 tests)

## Fixes after validation

**Date:** 2026-12-15  
**Test builder:** Claude Sonnet 4.5

### Fix #1: Merged test_build_* functions (Q-26 compliance)

**File:** tests/unit/test_m3_structure.py

Merged 8 separate test_build_* functions into one test_build() function with 8 numbered cases:
- Case 1: Light crate by hand
- Case 2: Forklift required (4 subcases: 2a direction, 2b mass boundary, 2c clearance boundary, 2d warning)
- Case 3: Handholds only
- Case 4: Heavy blocking
- Case 5: Bearers scale
- Case 6: Catalog members
- Case 7: Unique labels
- Case 8: Cleat spacing boundary

**Result:** 3 tests in test_m3_structure.py now pass (test_build, test_lumber_mass_and_volume, test_base_height)

### Fix #2: Added "no whole empty row" check

**File:** tests/unit/test_m3_packer.py  
**Location:** test_candidates() Case 15

For n boxes in [1, 2, 3, 5, 7, 8], verify that for each tier with boxes:
```
(ny - 1) × nx < n ≤ nx × ny
```

This ensures MaxRects doesn't leave a whole empty row unused.

### Fix #3: Added four-cubes-go-2×2 case

**File:** tests/unit/test_m3_packer.py  
**Location:** test_candidates() Case 16

For 4 cubes of 100×100×100:
- Verify that a 2×2 layout exists in the candidates
- Expected interior approximately (250, 250, 163)

This validates that MaxRects can produce the hand-derived optimal layout.

### Fix #4: Added long-shaft full layout case

**File:** tests/unit/test_m3_packer.py  
**Location:** test_candidates() Case 17

For 1 box of 1564×206×206:
- Verify the shaft lies flat (long axis horizontal)
- Verify interior[0] ≥ 1564 + 50 - 10 (shaft length + clearance, allowing tolerance)
- Verify interior[2] < 1564 (not on end)

### Fix #5: Restored BLP-05 and CFG-03 tests

**File:** tests/unit/test_blueprint.py  
**New test:** test_blueprint_shows_waste_ratio_line()

Verifies blueprint displays "Waste beyond padding: N% (limit M%)" in the inside-size row.

**Requirements covered:** BLP-05

**File:** tests/unit/test_config.py  
**New test:** test_max_waste_ratio_validation()

Four cases:
1. Accepts 0
2. Rejects negative
3. Rejects 1
4. Rejects >1

**Requirements covered:** CFG-03

## Final results after fixes

**Total tests:** 168 passing  
**Ruff status:** All checks passed!  
**Compliance check:**
- pytest: ok — 168 passed in 2.63s
- ruff: ok — All checks passed!
- traceability: ok — 80/94 covered
- all measurements pass

**Coverage:** 99% of changed modules maintained

**Traceability:** Restored to 80/94 (from 79/94 after initial stage 3)

**Status:** READY FOR VALIDATION (re-run after fixes)

## Bugs found and fixed

No bugs found in production code. All issues were in test code (Q-26 violation, missing test cases, missing tests for deleted requirements).

## Conclusion

M3 packing algorithm tests complete with:
- 11 new test functions covering packer.py, orient.py, packaging.py, structure.py, and designer.py
- 1 test function per code function (Q-26 rule)
- Cases inside each test for normal, boundary, and failure conditions
- Requirement IDs tagged with @pytest.mark.req()
- 99% coverage of changed modules
- All old tests ported or rewritten
- 168 total tests passing
- Ruff clean
- Compliance check: all measurements pass, traceability 80/94
- Fixes applied after validation
- No production code bugs found

**READY FOR VALIDATION**
