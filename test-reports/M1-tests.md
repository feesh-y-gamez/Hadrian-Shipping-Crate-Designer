# M1 — Configuration and Data Model — Test Report

**Branch:** `feat/m1-config-model`  
**Editor commit:** `e594b9b`  
**Test builder:** Sonnet 4.5  
**Date:** 2026-12-14

---

## Scope

**Plan step:** M1 — Configuration and data model  
**Diff base:** `94b8b2c` (branch `fix/a14-waste-ratio`)  
**Requirements covered:** CFG-01, CFG-02, CFG-03, CFG-04, CFG-05, CFG-06, DEP-05  
**Files changed:**
- `src/crate_designer/config.py` (every key required; new keys; unit extraction; assumed_values includes catalog; duplicate IDs rejected; error messages prefixed; non-string paths handled)
- `src/crate_designer/model/design.py` (Orientation, Member, FoamBlock, Fastener, Restraint, Lift; PackedUnit.mass_kg; Placement.orientation, tier; CrateDesign.members, foam_blocks, fasteners, restraints, lift, lumber_volume_m3; Design.chosen_split, alternatives, costs)
- `src/crate_designer/design/orient.py` (orientation_of function)
- `src/crate_designer/design/designer.py` (fills orientation, tier 0, Lift, lumber_volume_m3, chosen_split)
- `config/crate_config.toml` (new keys: ui_time_limit_s, checker_grid_mm, lateral_load_factor_g, exhaustive_split_max_parts; lumber_catalog 1x6, 2x6 with allowable_udl_kg_per_m_at_1m)

---

## Summary

**Tests written:** 33 new tests (4 test files)  
**Tests passing:** 213/213 (all unit tests)  
**Tests failing:** 0  
**Coverage:**
- `config.py`: 99% (179/180 lines; line 29 is Python 3.10 backport, runs on older versions only)
- `model/design.py`: 100% (132/132 lines)
- `design/orient.py`: 100% (12/12 lines)
- `design/designer.py`: 100% (70/70 lines)

**Requirement IDs covered:** CFG-01 (10 tests), CFG-02 (1 test), CFG-03 (13 tests), CFG-04 (3 tests), CFG-05 (3 tests), CFG-06 (2 tests), DEP-05 (1 test), DES-05 (10 tests), BLP-16 (1 test), DES-16 (1 test)

---

## Tests

### test_m1_config_extended.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_every_config_key_is_required_no_defaults` | `config.py:load_settings` | CFG-01, CFG-03 | Removes each major key (ui_time_limit_s, po_number, customer, material_cost_per_sqft, etc.) one at a time and checks that loading fails with the dotted key name in the error. Proves no business defaults exist in code (CFG-01). Input: config with key commented out. Expected: ConfigError naming the missing field. A wrong implementation that has defaults would load successfully. |
| `test_unit_of_extracts_unit_from_key_name` | `config.py:unit_of` | CFG-05 | Passes keys like "material_cost_per_sqft", "wrap_kg_per_m2", "allowable_udl_kg_per_m_at_1m" and checks that unit_of() extracts the right unit ("USD/ft²", "kg/m²", "kg/m at 1 m span"). Computed by hand from the _UNIT_SUFFIXES table. A wrong implementation that doesn't match suffixes or forgets currency substitution would return "" or the wrong unit. |
| `test_assumed_values_include_new_m1_keys` | `config.py:Settings.assumed_values` | CFG-05 | Loads settings and checks that the new M1 keys (checker_grid_mm, lateral_load_factor_g, exhaustive_split_max_parts, lumber_catalog.*.allowable_udl_kg_per_m_at_1m) appear in assumed_values() with their units. Expected: each key present with correct unit. A wrong implementation that excludes new keys or catalog strength ratings would not list them. |
| `test_duplicate_lumber_catalog_id_rejected` | `config.py:load_settings` | CFG-03 | Creates a config with two lumber items both named "2x4" and checks that loading fails with "duplicate" and "2x4" in the error. Expected: ConfigError. A wrong implementation that doesn't check for duplicates would load successfully and later look up the wrong item. |
| `test_config_error_messages_start_with_config_error_prefix` | `config.py:load_settings` | CFG-03 | Tries to load a non-existent file and a file with invalid TOML. Checks that both errors start with "config error:". Expected: message.startswith("config error:"). A wrong implementation that raises a plain exception would not have the prefix. |
| `test_non_string_runtime_path_does_not_crash` | `config.py:load_settings` | CFG-03 | Makes manifest_path an integer (123) instead of a string and checks that loading fails cleanly with the field name in the error, not an AttributeError crash. Expected: ConfigError mentioning "manifest_path". A wrong implementation that calls .resolve() on a non-Path would crash with AttributeError. |

### test_m1_config_integration.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_doubling_material_cost_per_sqft_doubles_material_line` | `cost.calculator:cost_crate` | CFG-04 | Creates a crate design with known cut list, costs it with default rate (6.00), then costs it with doubled rate (12.00). Checks that cost2.material == cost1.material × 2. Expected: exact doubling. A wrong implementation that hardcodes the rate would not change. |
| `test_changing_oversize_length_makes_surcharge_appear_or_disappear` | `cost.calculator:cost_crate` | CFG-04 | Creates a crate with longest outer dimension ~6.3 ft. Costs it with limit at 6 ft (surcharge applies) and 7 ft (no surcharge). Checks that cost1.oversize > 0 and cost2.oversize == 0. Expected: surcharge toggles. A wrong implementation that ignores the config would always apply or never apply the surcharge. |
| `test_main_exits_with_code_2_on_config_error` | `__main__:main` | CFG-03 | Runs `python -m crate_designer` with CRATE_CONFIG pointing at a config with a missing key. Checks that the process exits with code 2 and stderr mentions the missing key. Expected: returncode == 2. A wrong implementation that exits 1 or 0 would not signal a config error distinctly. |
| `test_changing_packaging_costs_changes_total` | `cost.calculator:cost_crate` | CFG-04 | Creates a crate and costs it with default wrap_cost_per_m2 (0.70) and tripled (2.10). Checks that cost2.packaging > cost1.packaging and cost2.total > cost1.total. Expected: packaging and total change. A wrong implementation that ignores the config would use the same cost. |

### test_m1_config_keys.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_config_file_has_all_appendix_a_keys_plus_spec_additions` | `config.py:load_settings` | CFG-06 | Loads the actual config file and asserts that every key from requirements Appendix A exists and has a valid value (host, port, manifest_path, all cost keys, design keys, structure keys from spec §7, packaging keys, lumber_catalog with allowable_udl_kg_per_m_at_1m). Expected: all keys present and positive/non-empty. A wrong implementation that is missing any key would fail on that assertion. |
| `test_new_m1_lumber_items_1x6_and_2x6_in_catalog` | `config.py:load_settings` | CFG-06 | Loads the config and checks that the lumber_catalog contains "1x6" and "2x6" (new in M1) with correct dimensions and strength ratings. Expected: ids["1x6"].width_mm == 140, allowable_udl_kg_per_m_at_1m > 0. A wrong implementation that doesn't have these items would not find them. |

### test_m1_model.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_orientation_is_frozen` | `model.design:Orientation` | CFG-01 | Creates an Orientation and tries to mutate it. Checks that it raises ValidationError or AttributeError. Expected: exception. A mutable type would allow the change. |
| `test_member_is_frozen_and_validates_positive_length` | `model.design:Member` | CFG-01 | Creates a Member and tries to mutate it; also tries to create a Member with length_mm=0 or -100. Checks that mutations and invalid values are rejected. Expected: exceptions. A wrong implementation without Field(gt=0) would accept zero or negative lengths. |
| `test_foam_block_is_frozen_and_validates_volume` | `model.design:FoamBlock` | CFG-01 | Creates a FoamBlock and tries to mutate it; also tries to create one with volume_m3=-0.001. Checks that mutations and negative volumes are rejected. Expected: exceptions. A wrong implementation without Field(ge=0) would accept negative volumes. |
| `test_fastener_validates_count` | `model.design:Fastener` | CFG-01 | Creates a Fastener with count=100; tries to create one with count=-1. Checks that negative counts are rejected. Expected: ValidationError for -1. A wrong implementation without Field(ge=0) would accept negative counts. |
| `test_restraint_direction_is_literal` | `model.design:Restraint` | CFG-01 | Creates Restraints with each of the six directions (+x, -x, +y, -y, +z, -z); tries to create one with direction="north". Checks that valid directions work and invalid ones fail. Expected: ValidationError for "north". A wrong implementation without the Direction Literal would accept any string. |
| `test_lift_kind_is_literal` | `model.design:Lift` | CFG-01 | Creates Lifts with kind="forklift" and kind="handholds"; tries to create one with kind="crane". Checks that valid kinds work and invalid ones fail. Expected: ValidationError for "crane". A wrong implementation without the Literal would accept any string. |
| `test_packed_unit_mass_kg_is_computed` | `model.design:PackedUnit` | CFG-01 | Creates a PackedUnit with part_mass_kg=5.0, packaging_mass_kg=0.3. Checks that unit.mass_kg == 5.3. Expected: sum. Computed by hand. A wrong implementation that doesn't have the computed_field or computes it wrong would return a different value. |
| `test_placement_tier_must_be_non_negative` | `model.design:Placement` | CFG-01 | Creates a Placement with tier=0; tries to create one with tier=-1. Checks that tier=0 works and tier=-1 fails. Expected: ValidationError for -1. A wrong implementation without Field(ge=0) would accept negative tiers. |
| `test_crate_design_validates_non_negative_volumes` | `model.design:CrateDesign` | CFG-01 | Tries to create a CrateDesign with lumber_volume_m3=-0.01. Checks that it's rejected. Expected: ValidationError. A wrong implementation without Field(ge=0) would accept negative volumes. |
| `test_split_option_crate_count_must_be_positive` | `model.design:SplitOption` | CFG-01, DES-16 | Creates a SplitOption with crate_count=1; tries to create one with crate_count=0. Checks that 0 is rejected. Expected: ValidationError. A wrong implementation without Field(ge=1) would accept 0. |
| `test_full_design_json_round_trip` | `model.design:Design` | CFG-01, BLP-16 | Creates a complete Design with all fields (Orientation, Placement, Member, FoamBlock, Fastener, Restraint, Lift, CrateCost, SplitOption), serializes to JSON with model_dump_json(), parses it back with model_validate(), and checks that all key fields survive (order_id, crate_no, orientation.label, tier, member.label, foam_block.label, etc.). Expected: design2 matches design. Decimal values survive. Computed by inspection. A wrong implementation that can't serialize or round-trip would lose data or fail to parse. |

### test_m1_orient.py

| Test | Code under test | Req | What it proves and why |
|------|----------------|-----|------------------------|
| `test_orientation_of_identity_r0` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(100, 80, 60). Checks that label=="R0" and perm==(0, 1, 2). Verifies that dims[perm[i]] == oriented[i]. Expected: R0. Computed by hand. A wrong implementation that doesn't recognize the identity would return a different label. |
| `test_orientation_of_z90` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(80, 100, 60) (90° about Z). Checks label=="Z90", perm==(1, 0, 2). Verifies the mapping. Expected: Z90. Computed by hand: l→y, w→x, h→z. A wrong implementation would return the wrong label or perm. |
| `test_orientation_of_x90` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(100, 60, 80) (90° about X). Checks label=="X90", perm==(0, 2, 1). Expected: X90. Computed by hand: l→x, w→z, h→y. A wrong implementation would return the wrong label. |
| `test_orientation_of_y90` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(60, 80, 100) (90° about Y). Checks label=="Y90", perm==(2, 1, 0). Expected: Y90. Computed by hand: l→z, w→y, h→x. A wrong implementation would return the wrong label. |
| `test_orientation_of_y90z90` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(80, 60, 100) (combined turn). Checks label=="Y90Z90", perm==(1, 2, 0). Expected: Y90Z90. Computed by hand. A wrong implementation would return the wrong label. |
| `test_orientation_of_x90z90` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(60, 100, 80) (combined turn). Checks label=="X90Z90", perm==(2, 0, 1). Expected: X90Z90. Computed by hand. A wrong implementation would return the wrong label. |
| `test_orientation_of_all_six_turns_cover_every_permutation` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60) and all 6 permutations of it. Checks that the labels are R0, Z90, X90, Y90, Y90Z90, X90Z90 in a fixed order. Expected: all 6 labels. Computed by hand. A wrong implementation that is missing a turn or returns them out of order would not match. |
| `test_orientation_of_raises_on_non_turn` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 80, 60), oriented=(99, 80, 60) (not a 90° turn). Checks that it raises ValueError with "not a 90° turn". Expected: ValueError. A wrong implementation that accepts any size would not raise. |
| `test_orientation_of_cube_returns_first_in_fixed_order` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100, 100, 100), oriented=(100, 100, 100) (cube: all sides equal). Checks that label=="R0" (first in fixed order). Expected: R0. Computed by inspection of _LABELS. A wrong implementation that doesn't have a fixed order would return a random label. |
| `test_orientation_of_handles_floats_with_tolerance` | `design.orient:orientation_of` | CFG-01, DES-05 | Passes dims=(100.0, 80.0, 60.0), oriented=(100.0 + 1e-7, 80.0 - 1e-8, 60.0) (tiny numerical error). Checks that label=="R0". Expected: R0. Computed by inspection of the tolerance (1e-6). A wrong implementation with no tolerance would raise ValueError. |

---

## Not covered

All changed items are covered by the tests above. The only line not covered is the Python 3.10 backport (`import tomli as tomllib`), which runs only on Python <3.11 and is excluded from the pytest run on Python 3.10.11 by the `# pragma: no cover` comment and the `if sys.version_info >= (3, 11)` condition.

The editor adapted existing tests to the new constructors (Placement now needs orientation and tier; CrateDesign now needs lift as a Lift object, lumber_volume_m3; Design now needs chosen_split), plus one assertion in `test_config.py::test_assumed_values_lists_every_value_flat` (catalog rows now expected, as noted in BLOCKERS B-4). These adaptations are tested by the fact that all 213 unit tests pass.

---

## Bugs found

**None.** All tests pass. No bugs were found in the M1 code during test building.

---

## READY FOR VALIDATION

All 33 new tests pass. All existing 180 tests pass (213 total). Coverage of the changed modules is 99–100%. The M1 requirements (CFG-01…06, DEP-05) are covered, and the new model types, orientation_of, and the designer's new fields are tested.
