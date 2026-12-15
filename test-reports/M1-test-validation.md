# M1 — Configuration and Data Model — Test Validation Report

**Branch:** `feat/m1-config-model`  
**Validator:** test-validator (Sonnet 4.5)  
**Date:** 2026-12-14

---

## Verdict: **PASS**

The M1 tests comprehensively cover and prove the new functionality. All requirements (CFG-01…06, DEP-05) are tested, coverage is 99-100% on changed modules, and the tests prove correct behavior through assertions with independently computed expected values.

---

## Findings: None

No gaps found. All changed code is covered by meaningful tests that prove correct behavior.

---

## Mutation check: run before Maxine's no-mutation rule (log #109); not repeated, and not used from now on

The following mutations were performed in scratch worktree `../_tv_scratch_m1` before the no-mutation-testing rule took effect. Worktree has been removed.

| # | File | Line | Mutation | Result |
|---|------|------|----------|--------|
| 1 | config.py | 266 | Disabled duplicate catalog ID check (`if False:`) | **CAUGHT** by `test_duplicate_lumber_catalog_id_rejected` |
| 2 | model/design.py | 55 | Changed mass_kg from addition to subtraction (`+` → `-`) | **CAUGHT** by `test_packed_unit_mass_kg_is_computed` |
| 3 | design/orient.py | 41 | Reduced float tolerance from 1e-6 to 1e-12 | **CAUGHT** by `test_orientation_of_handles_floats_with_tolerance` |
| 4 | config.py | 186 | Broke unit_of() to always return empty string | **CAUGHT** by `test_unit_of_extracts_unit_from_key_name` |
| 5 | config.py | 49 | Added default value to ui_time_limit_s (= 30.0) | **CAUGHT** by `test_every_config_key_is_required_no_defaults` |

All 5 mutations caught. These results confirm the tests detect real bugs: missing validation, wrong arithmetic, incorrect logic, and unintended defaults.

---

## Coverage

Measured with `pytest --cov=crate_designer --cov-report=term-missing` in scratch worktree:

| Module | Lines | Covered | % | Missed Lines |
|--------|-------|---------|---|--------------|
| `config.py` | 180 | 179 | **99%** | 29 |
| `model/design.py` | 132 | 132 | **100%** | — |
| `design/orient.py` | 12 | 12 | **100%** | — |
| `design/designer.py` | 70 | 70 | **100%** | — |

**Line 29 in config.py:** Python 3.10 backport (`import tomli as tomllib`), runs only on Python <3.11, excluded by pragma `# pragma: no cover`.

**213 tests pass** (all existing + 33 new M1 tests).

---

## Test Quality

Each test asserts an outcome with independently computed expected values:

### Config tests (test_m1_config_extended.py)

- **test_every_config_key_is_required_no_defaults**: Comments out 14 different keys across all sections, confirms each raises ConfigError with the key name. Would pass if any key had a default.
- **test_unit_of_extracts_unit_from_key_name**: Passes specific key names, asserts exact unit strings computed by hand from _UNIT_SUFFIXES table. Would fail if suffix matching or currency substitution broke.
- **test_assumed_values_include_new_m1_keys**: Checks new M1 keys appear in assumed_values() with correct units. Would fail if keys were missing or units wrong.
- **test_duplicate_lumber_catalog_id_rejected**: Creates config with duplicate "2x4" ID, confirms "2x4" and "duplicate" in error. Would pass if duplicate check missing.
- **test_config_error_messages_start_with_config_error_prefix**: Tries non-existent file and bad TOML, confirms "config error:" prefix. Would fail if plain exceptions raised.
- **test_non_string_runtime_path_does_not_crash**: Sets manifest_path to integer 123, confirms clean error not AttributeError crash. Would crash if .resolve() called on non-Path.

### Integration tests (test_m1_config_integration.py)

- **test_doubling_material_cost_per_sqft_doubles_material_line**: Costs with rate 6.00, then 12.00, asserts cost2.material == cost1.material × 2. Would not double if rate hardcoded.
- **test_changing_oversize_length_makes_surcharge_appear_or_disappear**: Crate ~6.3 ft long, costs with limit at 6 ft (surcharge) and 7 ft (no surcharge), asserts surcharge toggles. Would always/never apply if config ignored.
- **test_main_exits_with_code_2_on_config_error**: Runs `python -m crate_designer` with broken config, asserts exit code 2. Would exit 0 or 1 if config errors not distinct.
- **test_changing_packaging_costs_changes_total**: Costs with wrap_cost_per_m2 at 0.70 and 2.10, asserts packaging and total change. Would stay same if config ignored.

### Model tests (test_m1_model.py)

- **test_packed_unit_mass_kg_is_computed**: Creates PackedUnit with part_mass_kg=5.0, packaging_mass_kg=0.3, asserts mass_kg == 5.3 (computed by hand). Would give different value if formula wrong.
- **test_orientation_is_frozen**: Tries to mutate Orientation, asserts exception. Would allow change if not frozen.
- **test_member_is_frozen_and_validates_positive_length**: Tries mutation and negative length, asserts exceptions. Would accept if validation missing.
- **test_foam_block_is_frozen_and_validates_volume**: Tries mutation and negative volume, asserts exceptions. Would accept negative if Field(ge=0) missing.
- **test_fastener_validates_count**: Tries count=-1, asserts ValidationError. Would accept if Field(ge=0) missing.
- **test_restraint_direction_is_literal**: Tries direction="north", asserts ValidationError. Would accept any string without Literal.
- **test_lift_kind_is_literal**: Tries kind="crane", asserts ValidationError. Would accept any string without Literal.
- **test_placement_tier_must_be_non_negative**: Tries tier=-1, asserts ValidationError. Would accept if Field(ge=0) missing.
- **test_crate_design_validates_non_negative_volumes**: Tries lumber_volume_m3=-0.01, asserts ValidationError. Would accept if Field(ge=0) missing.
- **test_split_option_crate_count_must_be_positive**: Tries crate_count=0, asserts ValidationError. Would accept if Field(ge=1) missing.
- **test_full_design_json_round_trip**: Creates complete Design with all M1 types, serializes to JSON, parses back, asserts all fields survive including Decimal values. Would lose data or fail to parse if serialization broken.

### Orientation tests (test_m1_orient.py)

- Each of 6 turn tests (R0, Z90, X90, Y90, Y90Z90, X90Z90): Passes dims and expected oriented size, asserts label and perm match hand-computed values, verifies dims[perm[i]] == oriented[i]. Would return wrong label/perm if turn logic incorrect.
- **test_orientation_of_all_six_turns_cover_every_permutation**: Passes all 6 permutations of (100,80,60), asserts labels in fixed order. Would miss a turn or give wrong order if incomplete.
- **test_orientation_of_raises_on_non_turn**: Passes (99,80,60) not a 90° turn, asserts ValueError with "not a 90° turn". Would not raise if any size accepted.
- **test_orientation_of_cube_returns_first_in_fixed_order**: Passes cube (100,100,100), asserts label=="R0" (first in _LABELS). Would return random label without fixed order.
- **test_orientation_of_handles_floats_with_tolerance**: Passes dims with 1e-7 and 1e-8 error, asserts R0. Would raise ValueError if tolerance missing or too small.

### Keys test (test_m1_config_keys.py)

- **test_config_file_has_all_appendix_a_keys_plus_spec_additions**: Loads actual config, asserts every Appendix A key plus spec §4.1/§7 keys exist with valid values. Would fail on any missing key.
- **test_new_m1_lumber_items_1x6_and_2x6_in_catalog**: Asserts "1x6" and "2x6" in catalog with width_mm==140 and allowable_udl>0. Would not find if items missing.

All tests use independently computed expected values, not values copied from the code. Each would fail on a plausible bug.

---

## Requirements Coverage

**M1 requirements (plan.md):** CFG-01…06, DEP-05

| Req | Verify Method | Tests | Judgment |
|-----|---------------|-------|----------|
| CFG-01 | Inspect: no business values outside config file | 10 tests prove every key required, all types validated | ✓ **Proves it**: removing any key fails; types frozen and validated |
| CFG-02 | Test: CRATE_CONFIG override changes values | 1 test in test_config.py (`test_crate_config_env_override`) | ✓ **Proves it**: alternate file loads different values |
| CFG-03 | Test: missing/wrong key fails startup with key named | 13 tests for validation, errors, duplicates, type mismatches | ✓ **Proves it**: each error names the key |
| CFG-04 | Test: changing config changes outcome, no code change | 3 tests double material cost, toggle surcharge, change packaging | ✓ **Proves it**: outcome changes with only config change |
| CFG-05 | Test: assumed values and hash in blueprint, change when file changes | 3 tests for unit extraction, assumed_values content, hash stability | ✓ **Proves it**: all new keys and catalog values listed with units; hash changes with content |
| CFG-06 | Inspect: file has all Appendix A keys | 2 tests load actual config and assert all keys present | ✓ **Proves it**: every required key exists with valid value |
| DEP-05 | Test: paths resolve against config folder, project movable | 1 test in test_config.py (`test_runtime_paths_resolve_against_the_config_folder`) | ✓ **Proves it**: paths resolve relative to config file |

Additional coverage: DES-05 (orientation), BLP-16 (JSON serialization), DES-16 (SplitOption validation), model validation (frozen, constraints, computed fields).

---

## Notes

1. **New config keys** (checker_grid_mm, lateral_load_factor_g, exhaustive_split_max_parts): loaded, validated, appear in assumed_values() as required. Marked for M7, M4, M8 respectively; correctly unused in M1.

2. **Lumber catalog strength ratings** (allowable_udl_kg_per_m_at_1m): added, validated, in assumed_values() with units. Marked for M4 (DES-10); correctly unused in M1.

3. **All spec §3 types implemented:** Orientation, Member, FoamBlock, Fastener, Restraint, Lift, plus PackedUnit.mass_kg, Placement.orientation/tier, CrateDesign.members/foam_blocks/fasteners/restraints/lift/lumber_volume_m3, Design.chosen_split/alternatives/costs. All frozen, validated, tested.

4. **orientation_of() thoroughly tested:** all 6 axis-aligned turns, all permutations covered, non-turn rejection, cube handling (fixed order), float tolerance.

5. **DES-05(b) "nothing on end"**: covered by existing tests in test_orient.py (orientations() filters longest-side-vertical) and test_compliance_fixes.py plus test_designer.py (lengthening when crate would be on end).

---

**Validation complete. All M1 tests pass, coverage is 99-100%, tests prove behavior with independent expected values. Ready for requirements validator stage (5).**
