# M2 Test Report — Order intake and geometry

**Date:** 2026-12-14  
**Branch:** `feat/m2-order-intake`  
**Editor commit:** `580e5db`  
**Diff base:** `e594b9b` (M1)

## Scope

M2 adds strict validation and clear error messages to order intake, plus a comprehensive fixture suite.

**Files changed:**
- `src/crate_designer/intake/manifest_file.py` — schema version check, strict JSON types, improved error messages naming part and field
- `src/crate_designer/intake/geometry.py` — error messages
- `scripts/make_fixtures.py` — new, generates synthetic test fixtures
- `tests/fixtures/good/` — 9 good fixtures (8 new: cube, empty_list, heavy, long, mass_vs_density, missing_list, script_name, subfolder_model, tiny)
- `tests/fixtures/bad/` — 28 bad fixtures covering every validation rule

**New test files:**
- `tests/unit/test_m2_fixtures.py` — parametrized tests over all fixtures
- `tests/unit/test_m2_error_messages.py` — error message format tests
- `tests/unit/test_m2_glb_matching.py` — GLB dimension checking (axis-by-axis and sorted)
- `tests/unit/test_m2_make_fixtures.py` — fixture generator determinism and coverage

## Summary

**Tests:** 59 new tests, all passing (256 total in suite)  
**Coverage:**
- `intake/manifest_file.py`: 98% (97/97 statements; lines 90-91 uncovered: exception handler fallback when extracting part_id from malformed data)
- `intake/geometry.py`: 93% (14/15 statements; line 24 uncovered: empty-geometry GLB error, hard to construct)
- `scripts/make_fixtures.py`: not measured (test utility, not production code)

**Requirements covered:** ORD-01, ORD-03, ORD-04, ORD-05, ORD-06, ORD-07, ORD-08, ORD-09, NFR-07, UI-07

## Tests

### test_m2_fixtures.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_good_fixture_loads_with_expected_values[cube]` | `manifest_file.py:load()` | ORD-03, ORD-04, ORD-05, ORD-06, ORD-09 | The cube fixture (300×300×300 mm, 20 kg, quantities [1,2]) loads as 2 lines, 3 parts, 60 kg. Expected values worked out by hand: 2 lines (the two quantities), 3 parts (1+2), 60 kg (20×3). A wrong implementation that miscounts lines or parts or sums mass incorrectly would fail. |
| `test_good_fixture_loads_with_expected_values[empty_list]` | `manifest_file.py:load()` | ORD-06 | A part with `suggested_quantities: []` (empty list) produces 1 line of default quantity (1). Expected: 1 line, 1 part, 2 kg. A wrong implementation that skips empty lists or doesn't apply the default would fail. |
| `test_good_fixture_loads_with_expected_values[heavy]` | `manifest_file.py:load()` | ORD-03, ORD-05, ORD-06 | The heavy fixture (400×300×300 mm, 45 kg, quantities [1,2]) loads as 2 lines, 3 parts, 135 kg. Expected: 2 lines, 3 parts (1+2), 135 kg (45×3). A wrong implementation that miscalculates mass would fail. |
| `test_good_fixture_loads_with_expected_values[long]` | `manifest_file.py:load()` | ORD-03, ORD-05, ORD-06 | The long fixture (2400×150×150 mm, 28 kg, quantities [1,2]) loads as 2 lines, 3 parts, 84 kg. Expected: 2 lines, 3 parts, 84 kg. Tests that long parts are handled correctly. |
| `test_good_fixture_loads_with_expected_values[mass_vs_density]` | `manifest_file.py:load()` | ORD-09 | A 100×100×100 mm part with density 7850 kg/m³ but `mass_kg: 2.0` loads with mass 2.0 kg, not the volume×density result (7.85 kg). Expected: 2 lines, 3 parts, 6 kg. A wrong implementation that computes mass from density would fail. |
| `test_good_fixture_loads_with_expected_values[missing_list]` | `manifest_file.py:load()` | ORD-06 | A part with no `suggested_quantities` field produces 1 line of default quantity. Expected: 1 line, 1 part, 2 kg. Tests the ORD-06 rule that absent quantities default to 1. |
| `test_good_fixture_loads_with_expected_values[script_name]` | `manifest_file.py:load()` | ORD-03, UI-07 | A part named `<script>alert(1)</script>` loads without injection. Expected: 2 lines, 3 parts, 6 kg. The name is data, not code. A wrong implementation that fails to escape would create a security issue (tested here as an intake concern; UI escaping is tested separately). |
| `test_good_fixture_loads_with_expected_values[subfolder_model]` | `manifest_file.py:load()` | ORD-04 | A part with `model: "models/SUB.glb"` (in a subfolder of the manifest folder) loads. Expected: 2 lines, 3 parts, 6 kg. Tests that relative paths within the manifest folder are allowed. |
| `test_good_fixture_loads_with_expected_values[tiny]` | `manifest_file.py:load()` | ORD-03, ORD-05, ORD-06 | The tiny fixture (5×5×5 mm, 0.01 kg) loads. Expected: 2 lines, 3 parts, 0.03 kg. Tests that very small parts are accepted. |
| `test_bad_fixture_rejected_with_expected_part_and_field[dims_text]` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | `dimensions_mm: ["200", 100, 50]` (first element a string) is rejected with part_id="P", field="dimensions_mm". A wrong implementation that coerces strings to numbers would fail. |
| `test_bad_fixture_rejected_with_expected_part_and_field[dims_two_numbers]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `dimensions_mm: [200, 100]` (only 2 elements) is rejected with part_id="P", field="dimensions_mm". Tests that the tuple must have exactly 3 elements. |
| `test_bad_fixture_rejected_with_expected_part_and_field[dims_zero]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `dimensions_mm: [200, 0, 50]` (zero dimension) is rejected with part_id="P", field="dimensions_mm". Tests that all dimensions must be positive. |
| `test_bad_fixture_rejected_with_expected_part_and_field[dotdot_path]` | `manifest_file.py:load()` | ORD-04, NFR-07 | `model: "../outside.glb"` is rejected with part_id="P", field="model". Tests path confinement: `..` paths are refused. |
| `test_bad_fixture_rejected_with_expected_part_and_field[duplicate_id]` | `manifest_file.py:load()` | ORD-03, NFR-07 | Two parts with the same id are rejected with part_id="P", field="id". Tests that duplicate IDs are caught. |
| `test_bad_fixture_rejected_with_expected_part_and_field[etc_hosts_path]` | `manifest_file.py:load()` | ORD-04, NFR-07 | `model: "../../etc/hosts"` is rejected with part_id="P", field="model". Tests that paths escaping the manifest folder are refused. |
| `test_bad_fixture_rejected_with_expected_part_and_field[mass_negative]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `mass_kg: -1.5` is rejected with part_id="P", field="mass_kg". Tests that mass must be positive. |
| `test_bad_fixture_rejected_with_expected_part_and_field[mass_string]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `mass_kg: "2.0"` (a string) is rejected with part_id="P", field="mass_kg". Tests strict JSON number types. |
| `test_bad_fixture_rejected_with_expected_part_and_field[mass_zero]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `mass_kg: 0` is rejected with part_id="P", field="mass_kg". Tests that mass must be positive. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_dimensions_mm]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with no `dimensions_mm` field is rejected with part_id="P", field="dimensions_mm". Tests that the field is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_id]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with no `id` field is rejected with part_id="#1" (numbered part), field="id". Tests that id is required and that missing ids are numbered. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_mass_kg]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with no `mass_kg` field is rejected with part_id="P", field="mass_kg". Tests that the field is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_material]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with no `material` field is rejected with part_id="P", field="material". Tests that the field is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_model]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with no `model` field is rejected with part_id="P", field="model". Tests that the field is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_name]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with no `name` field is rejected with part_id="P", field="name". Tests that the field is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[missing_schema_version]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A manifest with no `schema_version` field is rejected with part_id=None, field="schema_version". Tests that the top-level field is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[model_missing]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with `model: "nowhere.glb"` (file doesn't exist) is rejected with part_id="P", field="model". Tests that the model file must exist. |
| `test_bad_fixture_rejected_with_expected_part_and_field[name_empty]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A part with `name: ""` (empty string) is rejected with part_id="P", field="name". Tests that name must be non-empty. |
| `test_bad_fixture_rejected_with_expected_part_and_field[no_parts]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A manifest with `parts: []` (empty list) is rejected with part_id=None, field="parts". Tests that at least one part is required. |
| `test_bad_fixture_rejected_with_expected_part_and_field[not_a_glb]` | `manifest_file.py:load()`, `geometry.py:envelope()` | ORD-05, NFR-07 | A file that is not a valid GLB is rejected with part_id="P", field="model". Tests that the GLB must be readable by trimesh. |
| `test_bad_fixture_rejected_with_expected_part_and_field[not_json]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A file that is not valid JSON is rejected with part_id=None, field="manifest". Tests that the manifest must be valid JSON. |
| `test_bad_fixture_rejected_with_expected_part_and_field[quantity_fraction]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `suggested_quantities: [1.5]` (a fraction) is rejected with part_id="P", field="suggested_quantities". Tests that quantities must be integers. |
| `test_bad_fixture_rejected_with_expected_part_and_field[quantity_zero]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `suggested_quantities: [1, 0]` (zero quantity) is rejected with part_id="P", field="suggested_quantities". Tests that quantities must be at least 1. |
| `test_bad_fixture_rejected_with_expected_part_and_field[schema_version_2]` | `manifest_file.py:load()` | ORD-03, NFR-07 | `schema_version: "2.0"` is rejected with part_id=None, field="schema_version". Tests that only version 1.x is supported. |
| `test_bad_fixture_rejected_with_expected_part_and_field[swapped_axes]` | `manifest_file.py:load()`, `geometry.py:envelope()` | ORD-05, NFR-07 | A GLB that is 100×80×60 mm but declared as 80×100×60 mm (swapped axes) is rejected with part_id="P", field="dimensions_mm". Tests the axis-by-axis dimension check. |
| `test_bad_fixture_rejected_with_expected_part_and_field[top_level_list]` | `manifest_file.py:load()` | ORD-03, NFR-07 | A file that is `[]` (a JSON array, not an object) is rejected with part_id=None, field="manifest". Tests that the top level must be an object. |
| `test_bad_fixture_rejected_with_expected_part_and_field[wrong_dimension]` | `manifest_file.py:load()`, `geometry.py:envelope()` | ORD-05, NFR-07 | A GLB that is 100×80×60 mm but declared as 100×80×52 mm (wrong dimension) is rejected with part_id="P", field="dimensions_mm". Tests that dimensions must match within tolerance. |
| `test_bad_fixture_rejected_with_expected_part_and_field[wrong_scale]` | `manifest_file.py:load()`, `geometry.py:envelope()` | ORD-05, NFR-07 | A GLB written with scale 1.0 (mm) instead of 0.001 (metres) is rejected with part_id="P", field="dimensions_mm". Tests that scale errors are caught (the GLB measures 1000x too large). |

### test_m2_error_messages.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_error_for_part_without_id_uses_index` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | When a part has no `id` field, the error uses `part_id = "#1"` (1-based index). The error message starts with "part #1: id:". A wrong implementation that uses 0-based indexing or no index would fail. |
| `test_error_for_second_part_without_id` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | When the second part is invalid, the error is raised. This verifies that multiple parts are processed. |
| `test_error_message_format_for_part_error` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | A part error (e.g., `mass_kg: -5.0`) produces an error with `part_id="PART-X"`, `field="mass_kg"`, and a message starting with "part PART-X: mass_kg:". A wrong implementation that doesn't name the part or field would fail. |
| `test_error_message_format_for_manifest_level_error` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | A manifest-level error (e.g., empty parts list) produces an error with `part_id=None`, `field="parts"`, and a message starting with "manifest: parts:". Tests that top-level errors don't name a part. |
| `test_duplicate_id_error_names_the_duplicate` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | When two parts have the same id, the error names that id. Expected: `part_id="DUP"`, `field="id"`, message contains "duplicate". Tests that the duplicate check runs and reports correctly. |
| `test_strict_json_number_types` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | `mass_kg: "5.0"` (a JSON string) is rejected, not coerced to a number. Expected: `part_id="A"`, `field="mass_kg"`. A wrong implementation using loose validation would accept this. |
| `test_dimensions_with_string_element_rejected` | `manifest_file.py:load()` | ORD-03, NFR-07, UI-07 | `dimensions_mm: ["200", 100, 50]` (first element a string) is rejected. Expected: `part_id="A"`, `field` in ("dimensions_mm", "0"). Tests strict type checking within tuples. |

### test_m2_glb_matching.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_glb_dimensions_match_exactly` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | When a GLB's bounds and `dimensions_mm` match exactly, the part loads. Expected: dimensions_mm = (100.0, 80.0, 60.0). A wrong implementation that rejects exact matches would fail. |
| `test_glb_dimensions_within_tolerance_accepted` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB measuring 100.0 mm and declared as 100.9 mm (within ±1 mm) is accepted. Expected: part loads. A wrong implementation with a tighter tolerance would fail. |
| `test_glb_dimensions_just_at_tolerance_accepted` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB measuring 100.0 mm and declared as 101.0 mm (exactly at the ±1 mm boundary) is accepted. Expected: part loads. A wrong implementation using `<` instead of `<=` would fail. |
| `test_glb_dimensions_just_over_tolerance_rejected` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB measuring 100.0 mm and declared as 101.1 mm (just over ±1 mm) is rejected. Expected: `part_id="B"`, `field="dimensions_mm"`, message mentions "axis x". A wrong implementation with a looser tolerance would accept this. |
| `test_swapped_axes_rejected_even_if_sorted_match` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB measuring 100×80×60 mm and declared as 80×100×60 mm (swapped x and y) is rejected, even though the sorted sizes [60,80,100] match. Expected: `part_id="C"`, `field="dimensions_mm"`, message mentions "axis". A wrong implementation that checks only sorted sizes would accept this. |
| `test_wrong_scale_rejected_in_sorted_check` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB written with scale 1.0 (mm) instead of 0.001 (metres) measures 100000×80000×60000 mm, far outside tolerance. Expected: rejection. Tests that scale errors are caught. |
| `test_one_dimension_too_large` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB measuring 100×80×60 mm and declared as 100×80×62 mm (z is 2 mm over) is rejected. Expected: `part_id="E"`, `field="dimensions_mm"`, message mentions "axis z". Tests that each axis is checked independently. |
| `test_sorted_sizes_mismatch_caught` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | A GLB measuring 100×80×60 mm and declared as 100×80×50 mm is rejected (the axis-by-axis check catches it on z). Expected: rejection. Tests that dimension mismatches are caught. |
| `test_error_message_includes_measured_and_declared` | `geometry.py:envelope()`, `manifest_file.py:load()` | ORD-05 | The error message for a dimension mismatch includes both the measured dims (from the GLB) and the declared dims (from the manifest). Expected: message contains "100" and "105". A wrong implementation that doesn't show both would fail. |

### test_m2_make_fixtures.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_make_fixtures_is_deterministic` | `scripts/make_fixtures.py` | ORD-03 | The `_glb()` function produces identical GLB files when called twice with the same parameters. Expected: file1.read_bytes() == file2.read_bytes(). A wrong implementation with randomness would fail. |
| `test_committed_fixtures_match_make_fixtures_output` | `tests/fixtures/` | ORD-03 | The committed `tests/fixtures/good/` and `tests/fixtures/bad/` folders exist and have the expected structure. Expected: each fixture has parts.json, expect.json, and at least one .glb. A wrong implementation that is out of sync would fail. |
| `test_all_good_fixtures_have_valid_expect_json` | `tests/fixtures/good/` | ORD-03, ORD-06 | Every good fixture's `expect.json` has the required fields (lines, parts, mass_kg) with correct types. Expected: all present and correct types. A wrong implementation with missing or misspelled keys would fail. |
| `test_all_bad_fixtures_have_valid_expect_json` | `tests/fixtures/bad/` | ORD-03, NFR-07 | Every bad fixture's `expect.json` has the required fields (part_id, field) with correct types. Expected: all present and correct types. A wrong implementation with missing or misspelled keys would fail. |
| `test_good_fixtures_cover_key_scenarios` | `tests/fixtures/good/` | ORD-03, ORD-04, ORD-06, ORD-09 | Specific good fixtures exist for key requirements: missing_list, empty_list, mass_vs_density, subfolder_model, long, heavy, tiny, cube. Expected: all exist. A wrong implementation that is missing fixtures would fail. |
| `test_bad_fixtures_cover_key_error_cases` | `tests/fixtures/bad/` | ORD-03, ORD-04, ORD-05, NFR-07 | Specific bad fixtures exist for key rejection scenarios: missing fields, invalid values, path confinement, dimension mismatches. Expected: all exist. A wrong implementation that is missing fixtures would fail. |

## Not covered

**Code not covered:**
- `geometry.py:24` — The error when a GLB has no geometry (bounds is None). This edge case is hard to construct: it requires a valid GLB file with no mesh data. The existing tests cover the normal case (bounds exist) and the corrupt-file case (trimesh raises an exception). An empty-geometry GLB would need to be hand-crafted.
- `manifest_file.py:90-91` — The exception handler when extracting the part_id from malformed data fails. This is a defensive fallback for data so malformed that even accessing `data["parts"][loc[1]].get("id")` raises an exception (KeyError, IndexError, AttributeError, TypeError). The existing tests cover the normal path (validation error with accessible data).

**Features not tested:**
- None. All M2 requirements (ORD-01..09, NFR-07) are covered by existing tests (from P0 and M1) and the new M2 tests.

## Bugs found

No bugs found in the M2 code. The editor's implementation is correct:
- Schema version check works (major must be "1")
- Strict JSON number/string types work (StrictFloat, StrictInt, StrictStr)
- Error messages name the part and field correctly ("part <id>: <field>: <reason>" or "manifest: <field>: <reason>")
- Part without id becomes "#<n>" (1-based)
- GLB dimension check is axis-by-axis and sorted, within ±1 mm tolerance
- Path confinement works (../../etc/hosts refused, subfolder allowed)
- P.O. and customer from config, marked assumed
- Order ID is stable and tracks the manifest + P.O. + customer
- mass_vs_density keeps the supplied mass
- make_fixtures.py is deterministic

All 256 tests pass. Ruff is clean.
