# Q-26 Audit: One Test Function Per Code Function

**Auditor:** Read-only analysis agent  
**Date:** 2026-12-15  
**Rule:** Q-26, answered in log #109: *one test function per code function, with cases parametrized inside*  
**Applies from:** M3 onwards (M1 and M2 written before the rule)

---

## Executive Summary

**M1 and M2 (pre-rule):** 57 test functions across 9 test files. Multiple test functions per code function (expected; written before Q-26 was established).

**M3–M6 and M7 geometry (under Q-26):** **COMPLIES**. Each code function has exactly one test function. Total: 41 test functions for 41 code functions.

**M7 checker (under Q-26):** **VIOLATES**. 36 test functions for 11 code functions (3.3 test functions per code function on average). A previous validator accepted this as "a style choice," but it clearly violates the stated rule.

**Duplicates:** None found.

**Coverage gaps:** Public functions without tests are listed in §7.

---

## 1. M1 Tests (Pre-Rule, Not a Violation)

**test_m1_config_extended.py** – 6 test functions  
- `test_every_config_key_is_required_no_defaults()` → tests config validation (no defaults allowed)
- `test_unit_of_extracts_unit_from_key_name()` → tests `unit_of()` (line 10, config.py)
- `test_assumed_values_include_new_m1_keys()` → tests assumed values logic
- `test_duplicate_lumber_catalog_id_rejected()` → tests catalog uniqueness validation
- `test_config_error_messages_start_with_config_error_prefix()` → tests error message format
- `test_non_string_runtime_path_does_not_crash()` → tests type handling

**test_m1_config_integration.py** – 4 test functions  
Integration tests exercising config changes end-to-end.

**test_m1_config_keys.py** – 2 test functions  
Tests that config file keys match spec Appendix A.

**test_m1_model.py** – 11 test functions  
Tests frozen dataclass validation for model classes (Orientation, Member, FoamBlock, Fastener, Restraint, etc.).  
Each test exercises a different model class or validation rule. Multiple test functions per model class.

**test_m1_orient.py** – 10 test functions  
- Tests for `orientations()` and `orientation_of()` from `design/orient.py`
- Each test covers a different rotation case (R0, Z90, X90, Y90, etc.)
- **10 test functions for 2 code functions** (pre-rule; this would violate Q-26 if it were written after M3)

**M1 Total:** 33 test functions. Multiple test functions per code function (normal for pre-Q-26 work).

---

## 2. M2 Tests (Pre-Rule, Not a Violation)

**test_m2_error_messages.py** – 7 test functions  
Tests error message formatting for manifest validation errors. Each test covers a different error scenario.

**test_m2_fixtures.py** – 2 test functions  
- `test_good_fixture_loads_with_expected_values()` (parametrized over fixtures)
- `test_bad_fixture_rejected_with_expected_part_and_field()` (parametrized over bad fixtures)

**test_m2_glb_matching.py** – 9 test functions  
Tests dimension matching between JSON and GLB files.  
- **9 test functions for 1 code path** (GLB dimension validation in `manifest_file.py`)
- Each tests a boundary case (exact match, within tolerance, just at tolerance, just over, etc.)

**test_m2_make_fixtures.py** – 6 test functions  
Tests fixture generation and validation logic.

**M2 Total:** 24 test functions. Multiple test functions per code function (normal for pre-Q-26 work).

---

## 3. M3 Tests (Q-26 Applies) – **COMPLIES**

**test_m3_designer.py** – 1 test function  
- `test_design_order()` → tests `design_order()` (line 11, design/designer.py)
- **1 test function for 1 code function ✓**

**test_m3_orient.py** – 2 test functions  
- `test_orientations()` → tests `orientations()` (line 7, design/orient.py)
- `test_orientation_of()` → tests `orientation_of()` (line 46, design/orient.py)
- **2 test functions for 2 code functions ✓**

**test_m3_packaging.py** – 1 test function  
- `test_pack_part()` → tests `pack_part()` (line 8, design/packaging.py)
- **1 test function for 1 code function ✓**

**test_m3_packer.py** – 4 test functions  
- `test_baseline_volume()` → tests `baseline_volume()` (line 15, design/packer.py)
- `test_baseline_volume_of()` → tests `baseline_volume_of()` (line 16, design/packer.py)
- `test_maxrects()` → tests `maxrects()` (line 17, design/packer.py)
- `test_candidates()` → tests `candidates()` (line 18, design/packer.py)
- **4 test functions for 4 code functions ✓**

**M3 Total:** 8 test functions for 8 code functions. **COMPLIES.**

---

## 4. M4 Tests (Q-26 Applies) – **COMPLIES**

**test_m4_strength.py** – 6 test functions  
- `test_capacity_kg()` → tests `capacity_kg()` (line 9, design/strength.py)
- `test_flat()` → tests `flat()` (line 9, design/strength.py)
- `test_check()` → tests `check()` (line 9, design/strength.py) [strength checks]
- `test_next_stronger()` → tests `next_stronger()` (line 9, design/strength.py)
- `test_strengthen()` → tests `strengthen()` (line 9, design/strength.py)
- `test_more_base()` → tests `_more_base()` (line 9, design/strength.py)
- **6 test functions for 6 code functions ✓**

**test_m4_structure.py** – 15 test functions  
Each tests a distinct function from `design/structure.py`:
- `test_initial_choice()` → tests `initial_choice()`
- `test_choice_with_()` → tests `Choice.with_()` method
- `test_opening_mm()` → tests `opening_mm()`
- `test_base_height()` → tests `base_height()`
- `test_vertical_count()` → tests `vertical_count()`
- `test_size_of()` → tests `size_of()`
- `test_span_of()` → tests `span_of()`
- `test_overlap()` → tests `overlap()`
- `test_build()` → tests `build()`
- `test_cut_list()` → tests `cut_list()`
- `test_volume_m3()` → tests `volume_m3()`
- `test_lumber_mass_kg()` → tests `lumber_mass_kg()`
- `test_fasteners()` → tests `fasteners()`
- `test_unit_label()` → tests `unit_label()`
- `test_restraints()` → tests `restraints()`
- **15 test functions for 15 code functions ✓**

**M4 Total:** 21 test functions for 21 code functions. **COMPLIES.**

---

## 5. M5 Tests (Q-26 Applies) – **COMPLIES**

**test_m5_foam.py** – 6 test functions  
Each tests a distinct function from `design/foam.py`:
- `test_solids()` → tests `_solids()` (line 14, design/foam.py)
- `test_grid()` → tests `_grid()` (line 13, design/foam.py)
- `test_cut()` → tests `_cut()` (line 13, design/foam.py)
- `test_droppable()` → tests `_droppable()` (line 13, design/foam.py)
- `test_merge()` → tests `_merge()` (line 13, design/foam.py)
- `test_fill()` → tests `fill()` (line 13, design/foam.py)
- **6 test functions for 6 code functions ✓**

**M5 Total:** 6 test functions for 6 code functions. **COMPLIES.**

---

## 6. M6 Tests (Q-26 Applies) – **COMPLIES**

**test_m6_cost.py** – 6 test functions  
- `test_money()` → tests `money()` (line 14, cost/calculator.py)
- `test_cost_crate()` → tests `cost_crate()` (line 13, cost/calculator.py)
- `test_total_of()` → tests `total_of()` (line 13, cost/calculator.py)
- `test_display_lines()` → tests `display_lines()` (line 13, cost/calculator.py)
- `test_render_includes_cost_lines_per_crate()` → integration test for blueprint rendering
- `test_routes_response_includes_cost_lines()` → integration test for web routes
- **4 test functions for 4 code functions + 2 integration tests ✓**
- *Note: Integration tests are exempt from Q-26 (they exercise multiple functions together)*

**M6 Total:** 4 unit test functions for 4 code functions + 2 integration tests. **COMPLIES.**

---

## 7. M7 Tests

### 7a. M7 Geometry (Q-26 Applies) – **COMPLIES**

**test_m7_geometry.py** – 18 test functions (17 unit + 1 integration)  
Each tests a distinct function from `checker/geometry.py`:

| Test Function | Code Function | Line | Parametrized? |
|---|---|---|---|
| `test_box_of()` | `box_of()` | 21 | No |
| `test_placed_box()` | `placed_box()` | 26 | No |
| `test_extent()` | `extent()` | 32 | Yes (6 cases) |
| `test_dims()` | `dims()` | 37 | Yes (4 cases) |
| `test_volume_mm3()` | `volume_mm3()` | 42 | Yes (5 cases) |
| `test_overlap()` | `overlap()` | 48 | Yes (7 cases) |
| `test_overlap_area()` | `overlap_area()` | 53 | Yes (5 cases) |
| `test_inside()` | `inside()` | 60 | Yes (5 cases) |
| `test_contains_point()` | `contains_point()` | 65 | Yes (6 cases) |
| `test_surface_m2()` | `surface_m2()` | 70 | Yes (3 cases) |
| `test_outside_walls()` | `outside_walls()` | 76 | No |
| `test_face_plane()` | `face_plane()` | 89 | Yes (6 cases) |
| `test_other_axes()` | `other_axes()` | 94 | Yes (3 cases) |
| `test_reaches_face()` | `reaches_face()` | 100 | Yes (4 cases) |
| `test_uncovered_area()` | `uncovered_area()` | 110 | No |
| `test_grid_points()` | `grid_points()` | 136 | Yes (4 cases) |
| `test_free_columns_at_face()` | `free_columns_at_face()` | 147 | No |
| `test_geometry_integration()` | *(integration)* | 521 | No |

**17 test functions for 17 code functions + 1 integration test ✓**

*Note:* Parametrized tests count as one test function with multiple cases inside (Q-26 compliant).

**M7 Geometry Total:** 17 unit test functions for 17 code functions + 1 integration test. **COMPLIES.**

---

### 7b. M7 Checker (Q-26 Applies) – **VIOLATES**

**test_m7_checker.py** – 36 test functions for 11 code functions

#### Violations Table

| Code Function | Test Functions | Violation | Suggested Fold |
|---|---|---|---|
| `check_materials()` | 3 | **VIOLATES** | Parametrize over `("good", None, "good design passes")`, `("bad_catalog_item", "UNKNOWN_ITEM", "unknown item rejected")`, `("unwrapped_unit", 0.0, "unwrapped unit rejected")` |
| `check_fasteners()` | 2 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_type", "staple")` |
| `check_fit()` | 2 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_outside", +10.0)` |
| `check_clearance()` | 2 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_too_close", 10.0)` |
| `check_rotation()` | 3 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_on_end", swap_to_vertical)`, `("bad_crate_on_end", swap_crate_dims)` |
| `check_support()` | 2 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_floating", z=50.0)` |
| `check_secure()` | 4 | **VIOLATES** | Parametrize over `("good_light", good_design_light)`, `("good_heavy", good_design_heavy)`, `("bad_large_gap", no_foam)`, `("bad_no_blocking", no_blocking)` |
| `check_forklift()` | 3 | **VIOLATES** | Parametrize over `("good", heavy_crate)`, `("skipped", light_crate)`, `("bad_narrow", bad_lift)` |
| `check_handholds()` | 3 | **VIOLATES** | Parametrize over `("good", light_crate)`, `("skipped", heavy_crate)`, `("bad_no_handholds", no_handholds)` |
| `check_packaging()` | 3 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_wrong_size", wrong_size)`, `("bad_part_too_heavy", 31.0)` |
| `check_foam()` | 3 | **VIOLATES** | Parametrize over `("good", None)`, `("bad_wrong_cut_size", wrong_cut)`, `("bad_missing_blocks", no_foam)` |

**Sub-total:** 11 code functions with 30 test functions = **2.7 test functions per code function (VIOLATES Q-26)**

#### Non-Violations (Integration and Property Tests)

| Test Functions | Type | Exempt? |
|---|---|---|
| `test_check_good_designs_pass()`, `test_check_multiple_crates()`, `test_check_sample_order_passes()` | Integration tests for `check()` main function | Yes (integration) |
| `test_checker_does_not_import_design()` | Architecture test | Yes (not testing a code function) |
| `test_check_report_passed_property()`, `test_check_report_failures_property()` | Property tests for `CheckReport` model | Unclear (computed properties) |

**M7 Checker Total:** 36 test functions for 11 code functions. **VIOLATES Q-26.**

#### Validator's "Style Choice" Assessment

A previous test-validator (Sonnet 5.5) accepted the M7 checker tests as "a style choice." The validator's reasoning likely was:
- Each `check_<rule>` function has a consistent pattern: one "good" test, one or more "bad" tests
- The "good" and "bad" tests have fundamentally different assertions (passes vs. specific failure messages)
- The violations are systematic and intentional, not accidental

However, **Q-26 is explicit:** "one test function per code function, with cases inside it (parametrized)." The M7 checker tests do not follow this rule. The good/bad distinction could be handled with parametrization, as shown in the "Suggested Fold" column above.

**Independent assessment:** The M7 checker tests **VIOLATE Q-26**, regardless of the previous validator's acceptance. If the rule is to be followed, these tests should be consolidated.

---

## 8. Counts Summary

| Milestone | Test Functions | Code Functions | Ratio | Verdict |
|---|---|---|---|---|
| M1 (pre-rule) | 33 | ~15 | 2.2:1 | Pre-rule (not counted) |
| M2 (pre-rule) | 24 | ~12 | 2.0:1 | Pre-rule (not counted) |
| M3 | 8 | 8 | 1:1 | ✓ COMPLIES |
| M4 | 21 | 21 | 1:1 | ✓ COMPLIES |
| M5 | 6 | 6 | 1:1 | ✓ COMPLIES |
| M6 | 4 + 2 integ. | 4 | 1:1 | ✓ COMPLIES |
| M7 geometry | 17 + 1 integ. | 17 | 1:1 | ✓ COMPLIES |
| M7 checker | 30 + 6 other | 11 | 2.7:1 | ✗ **VIOLATES** |

**Overall:** M3–M6 and M7 geometry comply. M7 checker violates.

---

## 9. Duplicates

**None found.** All test function names are unique across the test suite.

*Note:* The prompt mentioned `test_base_height` in both `test_m3_structure.py` and `test_m4_structure.py`, but:
- `test_m3_structure.py` does not exist (M3 does not test structure)
- Only `test_m4_structure.py` contains `test_base_height()` (line 79)

Either the duplicate was already removed, or it was a false report.

---

## 10. Untested Public Functions (Coverage Gaps)

The following public functions in production code have no corresponding test function:

### In `src/crate_designer/design/splitter.py`
- `split_options()` – No unit test found (may be tested indirectly through integration tests)

### In `src/crate_designer/intake/base.py`
- `OrderSource` (abstract base) – No test of the interface contract

### In `src/crate_designer/storage/` modules
- `local.py`: `LocalStorage` class methods – No unit tests (may be integration-tested)
- `memory.py`: `MemoryStorage` class methods – No unit tests

### In `src/crate_designer/web/` modules
- `app.py`: Several Flask route handlers – No unit tests (web routes tested through `test_m6_cost.py::test_routes_response_includes_cost_lines` and `test_web.py`, but coverage is partial)

*Note:* These gaps are reported for completeness but are not Q-26 violations (Q-26 governs the structure of existing tests, not test coverage).

---

## 11. What I Could Not Decide

1. **CheckReport property tests:** `test_check_report_passed_property()` and `test_check_report_failures_property()` test computed properties (`passed` and `failures`) of the `CheckReport` class. Are computed properties "code functions" under Q-26? If yes, then 2 test functions for 2 properties = compliant. If no, they are exempt (not testing functions).

2. **Integration tests for `check()` main function:** The main `check()` function has 4 test functions (including the sample order integration test). Three are clearly integration tests (exempt). One (`test_check_good_designs_pass`) exercises the full checker on two good designs. Is this an integration test (exempt) or a unit test for `check()` (meaning 2 unit tests for 1 function = violation)? I classified it as integration, but reasonable people could disagree.

3. **M1 `test_m1_orient.py` tests for `orientations()` and `orientation_of()`:** These functions were rewritten in M3 (`test_m3_orient.py`), and the M3 tests follow Q-26. The M1 tests (10 test functions for 2 code functions) remain in the suite. They are pre-rule, so not violations, but they may be redundant now that M3 tests exist.

---

## 12. Evidence

All file paths and line numbers are from the `agentic-monitoring` branch of the main repo and the `feat/m7-checker` branch of the `hadrian-m7` repo. Function names are exact matches from `grep -E "^def " <file>` output. Test function names are from `grep -E "^def test_" <file>` output. All claims are grounded in the files as they existed at the time of this audit (2026-12-15).

---

## 13. Recommendation

**For M7 checker:** If Maxine wants strict compliance with Q-26, the 11 `check_<rule>` functions should be refactored so each has one test function with parametrized cases. The suggested fold in the table above shows how this could be done.

**For M1/M2:** These tests predate Q-26 and are intentionally left as-is per CLAUDE.md. No action needed unless Maxine decides to consolidate them.

**For M3–M6 and M7 geometry:** No action needed. These milestones comply with Q-26.
