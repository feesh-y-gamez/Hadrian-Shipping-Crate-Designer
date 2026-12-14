# P0 test report (with M0 and the compliance fixes A1-A12)

## Section: 2026-12-14, test builder (stage 3)

### Scope

- **Plan step:** P0 (rough end-to-end prototype), together with M0 (skeleton) and the compliance fixes made on the branch since.
- **Branch / commit:** `feat/m0-skeleton`, HEAD `53c3131` plus uncommitted working-tree changes (A12 in `config.py`; DES-05(b) in `orient.py` and `packer.py`; baseline change in `designer.py`).
- **Diff covered:** `git diff main...HEAD` plus `git status` / `git diff`. Changed source modules: `config`, `errors`, `units`, `pipeline`, `intake/{manifest_file,geometry}`, `model/{order,design}`, `design/{packaging,orient,packer,structure,designer}`, `cost/calculator`, `blueprint/{renderer,svg_views}`, `storage/{base,local,memory}`, `web/{app,routes}`, plus the `__main__` entry point.
- **Existing tests kept as they were:** `tests/test_architecture.py` (12), `tests/test_prototype_smoke.py` (5), `tests/unit/test_compliance_fixes.py` (16). None were weakened or deleted.
- **New files:** one test file per module under `tests/unit/`, a `helpers.py` (builders: settings with text edits, order in code, GLB and manifest writers) and a `conftest.py` (session settings fixture).
- Expected values were worked by hand or by an independent brute-force in the test (never by calling the function under test); the working is in each test's docstring.

### Summary

| | |
|---|---|
| Tests collected (whole suite) | **171** (33 existing + 138 new; the 138 come from 126 new test functions, 12 extra from parametrization) |
| Result | **171 passed, 0 failed** |
| ruff | clean (`ruff check .`) |
| Line coverage, whole package | 97 % (878 statements, 29 missed) |
| Changed modules | `config` 100 %, `errors` 100 %, `units` 100 %, `pipeline` 100 %, `model/*` 100 %, `design/designer` 100 %, `design/orient` 100 %, `design/packaging` 100 %, `design/packer` 98 % (line 71: unreachable fallthrough guard `vol > limit`), `design/structure` 99 % (line 32: `qty <= 0` early return, never hit), `cost/calculator` 100 %, `blueprint/*` 100 %, `storage/*` 100 %, `web/app` 100 %, `web/routes` 100 %, `intake/manifest_file` 97 % (lines 56-57: the defensive `except` while looking up the part ID), `intake/geometry` 93 % (line 20: a mesh with no geometry), `intake/base` 0 % (a Protocol declaration only), `__main__` 0 % (starts uvicorn, a demo item: DEP-01) |
| Requirement IDs covered | BLP-01..04, 09, 11, 13..16; CFG-01..05; CST-01..08, 10, 11 (and 09 by the assumed-values row); DEP-04, 05, 06; DES-01, 03..09, 11, 13..17; ORD-01, 03..09; SPL-01; UI-01, 03..07 |

Mutation spot checks I ran on a scratch copy (source restored afterwards): `<=` for `<` in `orient`; `>` for `>=` in the packer's crate-on-end guard; `>=` for `>` on the oversize, overweight, heavy (15 kg) and box-rating (30 kg) rules; `<` for `<=` in the lift decision; `+1` removed from the cleat rule; the "0 means no cap" rule broken. All are caught by at least one test. The oversize and overweight `>=` mutations first survived (real float values never land on the limit exactly), so I added `test_surcharges_at_exactly_the_configured_limit_do_not_apply`, which sets the limits to exactly the crate's value.

## Tests, one row per test

Every test is tagged `@pytest.mark.req(...)`. The "Code under test" line gives the file. A wrong implementation fails each test as described in the "Would fail if" line of its table.

### tests/unit/test_config.py (15 tests)

Code under test: `src/crate_designer/config.py` (load_settings / Settings / DesignCfg validator).

Would fail if: a key stopped being validated or named in the error, the 0/"none" rule broke (e.g. true/negative accepted, or 0.5 turned into no-cap), the hash ignored content, or paths stopped resolving against the config folder.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_crate_config_env_var_overrides_default` | CFG-02 | Point CRATE_CONFIG at a file with person_lift_max_kg = 31; the value changes (default 23). |
| `test_missing_key_names_the_key` | CFG-03 | missing key names the key. |
| `test_negative_rate_names_the_key` | CFG-03 | negative rate names the key. |
| `test_wrong_type_and_out_of_range_rejected` | CFG-03 | wrong type and out of range rejected. |
| `test_unknown_key_is_rejected` | CFG-03 | unknown key is rejected. |
| `test_unreadable_and_invalid_toml` | CFG-03 | unreadable and invalid toml. |
| `test_structure_item_not_in_catalog_names_the_key` | CFG-03 | structure item not in catalog names the key. |
| `test_config_hash_is_stable_and_tracks_content` | CFG-05 | config hash is stable and tracks content. |
| `test_assumed_values_lists_every_value_flat` | CFG-05 | assumed values lists every value flat. |
| `test_changing_a_value_changes_the_loaded_setting` | CFG-04 | changing a value changes the loaded setting. |
| `test_runtime_paths_resolve_against_the_config_folder` | DEP-05 | runtime paths resolve against the config folder. |
| `test_lumber_lookup_and_unknown_item` | CFG-03 | lumber lookup and unknown item. |
| `test_max_crate_gross_values` | CFG-03, DES-16 | A12: 0 and the string "none" (any case) mean no cap; any positive number is the cap. |
| `test_max_crate_gross_rejects_negative_and_junk` | CFG-03, DES-16 | max crate gross rejects negative and junk. |
| `test_max_crate_gross_false_is_not_treated_as_zero` | CFG-03 | A boolean must not slip through the 0 -> None rule. |

### tests/unit/test_orient.py (6 tests)

Code under test: `src/crate_designer/design/orient.py` (orientations).

Would fail if: a longest-side-up orientation came back (DES-05b), a cube or equal-side case was dropped or duplicated, or a non-90-degree/resized box appeared.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_distinct_sides_leave_out_longest_up` | DES-05 | (1,2,3) has 6 permutations; the 2 with 3 vertical are dropped, 4 remain, sorted. |
| `test_input_order_does_not_matter` | DES-05 | input order does not matter. |
| `test_two_equal_longest_sides_only_lies_flat` | DES-05 | (3,3,1): both long sides must be horizontal, so only (3,3,1) is left. |
| `test_two_equal_shortest_sides` | DES-05 | (1,1,3): the long side must be horizontal: (1,3,1) and (3,1,1). |
| `test_cube_has_the_single_orientation` | DES-05 | cube has the single orientation. |
| `test_only_90_degree_turns` | DES-05 | Every orientation is a permutation of the sides, never a resized or skewed box. |

### tests/unit/test_packaging.py (3 tests)

Code under test: `src/crate_designer/design/packaging.py` (pack_part).

Would fail if: the 34 mm per-axis allowance, the area formulas or the 30 kg rating boundary (>) changed.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_packed_sizes_and_areas_by_hand` | DES-17 | wrap 10 mm/side, box wall 7 mm: inside 120x100x80, outer 134x114x94 (34 mm per axis). wrap area = 2 layers x 2(.12*.1 + .12*.08 + .1*.08) = 2 x 0.0592 = 0.1184 m2 box area = 2(.134*.114 + .134*.094 + .114*.094) = 0.077176 m2 mass = 0.1184*0.05 + 0.077176*0.75 = 0.063802 kg |
| `test_part_at_box_rating_is_accepted_and_over_is_rejected` | DES-17 | part at box rating is accepted and over is rejected. |
| `test_packaging_follows_configuration` | DES-17, CFG-04 | packaging follows configuration. |

### tests/unit/test_packer.py (12 tests)

Code under test: `src/crate_designer/design/packer.py` (best_grid / baseline_volume).

Would fail if: the baseline used the wrong orientation or forgot the gap or foam room, a layout larger than baseline was chosen, the smallest-surface tie-break changed, a crate taller than long (>=) was accepted, or DES-05 was not raised with rule and part.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_baseline_volume_single_box_by_hand` | DES-15 | Lowest height 94. Row of 1: (114+50) x (134+50) x (38+94+25) = 164*184*157 (both turns equal). |
| `test_baseline_volume_takes_the_smaller_of_two_row_turns` | DES-15 | n=2 side by side: lengthwise (b=114 along the row) vs (c=134 along the row). |
| `test_baseline_includes_blocking_gap_between_boxes` | DES-15, DES-07 | gap 19 adds (n-1)*19 along the row. |
| `test_single_box_picks_smallest_surface_and_stays_within_baseline` | DES-15, DES-04 | Candidates (unit z, interior): z=94 -> 184x164x157 surface 169,624; z=114 (134x94x114) -> 184x144x177 surface 169,104, volume 4,689,792 <= baseline 4,737,632. The smaller surface wins. |
| `test_four_cubes_go_two_by_two` | DES-15 | Cube 100: 2x2 interior (250,250,163) surface 288,000 beats a row of 4 (450,150,163) 330,600. |
| `test_gap_is_added_between_boxes_but_not_at_walls` | DES-15, DES-07 | Two cubes with gap 19 in a row: 2*100 + 19 + 2*25 = 269 long, 150 wide. |
| `test_crate_long_axis_is_x_and_no_whole_empty_row` | DES-15 | crate long axis is x and no whole empty row. |
| `test_chosen_layout_never_larger_than_independent_baseline` | DES-15 | Brute-force the DES-15(a) baseline independently for several part shapes and counts. |
| `test_layout_uses_only_allowed_orientations` | DES-05 | layout uses only allowed orientations. |
| `test_long_shaft_lies_flat` | DES-05 | A 1564 x 206 x 206 box can only lie with 1564 horizontal. |
| `test_crate_height_must_be_below_length_boundary` | DES-05, DES-16 | Cube 100, wall 25: interior is 150 x 150 x (base_h + 125). base_h 24 -> height 149 < 150 accepted; base_h 25 -> height 150 == length, rejected. |
| `test_grid_is_deterministic` | DES-05 | grid is deterministic. |

### tests/unit/test_structure.py (12 tests)

Code under test: `src/crate_designer/design/structure.py` (build / base_height / piece_volume_m3 / lumber_mass_kg).

Would fail if: a member size, quantity or the skid direction rule changed, blocking/hold-down counts drifted, handholds appeared with a forklift base, or a non-catalog item was used.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_light_crate_by_hand` | DES-09, DES-06, DES-01 | Interior 184x144x177. Panel 12 + cleat 19 = 31 per side -> outer 246 x 206. Height = runner 38 + deck 18 + 177 + lid 12 + cleat 19 = 264. Counts worked from the layout rules. |
| `test_handholds_on_both_end_panels_not_with_forklift` | DES-09 | handholds on both end panels not with forklift. |
| `test_forklift_skids_across_width_when_ends_too_narrow` | DES-08 | Interior 1000x600x300 -> outer 1062 x 662. 3 skids 89 thick: along-the-length skids would leave (662-267)/2 = 197.5 mm < 200, so skids run across the width and forks enter from the long sides ((1062-267)/2 = 397.5). Height = skid 140 + deck 18 + 300 + 12 + 19 = 489. |
| `test_forklift_skid_direction_boundary` | DES-08 | Opening along the length = (out_w - 267) / 2. out_w = 667 gives exactly 200 mm (accepted, forks from both ends); out_w = 666 gives 199.5 (rejected, falls back to the long sides). |
| `test_forklift_too_small_crate_gets_a_warning` | DES-08 | Neither direction gives 200 mm: the design text says so rather than silently passing. |
| `test_heavy_blocking_and_hold_downs_by_hand` | DES-07 | 2 x 1 heavy boxes, unit 300 x 200, gap 19: group length 2*300+19 = 619. Blocking: ny+1 = 2 end-strips of 619+2*19 = 657; (nx+1)*ny = 3 pieces of 200 (unit width); hold-downs: one per column (nx = 2) of interior-width length 400. |
| `test_bearers_scale_with_rows` | DES-06 | bearers_per_row = 2: 3 rows give 6 bearers, each as long as the interior. |
| `test_every_member_is_from_the_lumber_catalog` | DES-01 | every member is from the lumber catalog. |
| `test_cleat_labels_are_unique_and_sequential` | DES-01 | cleat labels are unique and sequential. |
| `test_cleat_spacing_boundary` | DES-01, CFG-04 | Wall length 610 -> ceil(610/610)+1 = 2 verticals; 611 -> ceil = 2 -> 3 verticals. |
| `test_lumber_mass_and_volume_by_hand` | DES-11 | 1000 x 100 x 20 mm x 2 of 2x4 (450 kg/m3): 0.002 m3 each -> 4e-3 m3, 1.8 kg. One ply12 piece 2000 x 1000 x 12 (550): 0.024 m3 -> 13.2 kg. |
| `test_base_height_by_lift_type` | DES-08, DES-09 | base height by lift type. |

### tests/unit/test_cost.py (11 tests)

Code under test: `src/crate_designer/cost/calculator.py` (cost_crate / money).

Would fail if: any cost line formula changed, freight picked the wrong weight, a surcharge used >= instead of > (checked with limits set exactly at the crate's value), or display rounding was applied before summing.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_single_crate_matches_hand_calculation` | CST-01, CST-02, CST-03, CST-04, CST-05, CST-06, CST-10, CST-11 | 2 pieces of 1000 x 500 mm (0.5 m2 each), 1 box unit, foam 0.01 m3 in 3 blocks, 100 kg. material = 2 x 0.5 m2 x 10.7639104167 sqft/m2 x $6.00 = 64.5834625002 fastener = 5 % of material = 3.22917312501 labor = 2 pieces x 6 min / 60 x $45 = 9 packaging = box 0.5 x 2.00 + 2.00 = 3.00; wrap 0.4 x 0.70 = 0.28; foam 0.01 x 360 = 3.60; pack labor (5 min x 1 part + 2 min x 3 blocks)/60 x 45 = 8.25 -> 15.13 freight = max(100 kg = 220.46226218 lb, 0.2 m3 = 12204.74 in3 / 139 = 87.8) x 0.45 = 99.208... oversize = 1000 mm = 3.28 ft, not > 6 ft = 0 overweight= 220.46 lb > 200 lb = 200 |
| `test_material_uses_area_of_each_piece_times_qty` | CST-02 | material uses area of each piece times qty. |
| `test_freight_uses_dimensional_weight_for_bulky_crate` | CST-05 | 10 kg = 22.05 lb but 1 m3 = 61023.74 in3 / 139 = 439.0 lb governs. |
| `test_freight_uses_actual_weight_for_dense_crate` | CST-05 | freight uses actual weight for dense crate. |
| `test_oversize_is_strictly_greater_than_six_feet` | CST-06 | 6 ft = 1828.8 mm. 1828 mm is under, 1829 mm is over. |
| `test_overweight_is_strictly_greater_than_200_lb` | CST-06 | 200 lb = 90.718 kg. 90.7 kg = 199.96 lb (no surcharge); 90.8 kg = 200.18 lb (surcharge). |
| `test_packaging_scales_with_units_and_foam` | CST-11 | 3 units: boxes 3 x 3.00 = 9.00, wrap 3 x 0.28 = 0.84, foam 0; pack labor (3 x 5 + 0)/60 x 45 = 11.25. |
| `test_costs_are_exact_decimals_and_display_rounding_is_half_up` | CST-08 | costs are exact decimals and display rounding is half up. |
| `test_many_small_lines_do_not_drift` | CST-08 | 100 pieces of 0.001 m2 each: the sum equals the exact decimal, not a float approximation. |
| `test_doubling_material_rate_doubles_material_line` | CFG-04, CST-02 | doubling material rate doubles material line. |
| `test_surcharges_at_exactly_the_configured_limit_do_not_apply` | CST-06, CFG-04 | Strictly greater than: 1524 mm is exactly 5 ft, 100 kg is exactly 220.46226218 lb. With the limits set to those exact values there is no surcharge; one step over, there is. |

### tests/unit/test_manifest_file.py (22 tests)

Code under test: `src/crate_designer/intake/manifest_file.py, intake/geometry.py` (ManifestFileSource.load / envelope).

Would fail if: a validation stopped naming the part or field, the 1 mm tolerance moved, path confinement broke, the default quantity or order ID changed, or mass were taken from the mesh.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_envelope_converts_metres_to_mm` | ORD-05 | envelope converts metres to mm. |
| `test_envelope_unreadable_model_names_part` | ORD-05, UI-07 | envelope unreadable model names part. |
| `test_valid_manifest_becomes_an_order` | ORD-03, ORD-06, ORD-07, ORD-08 | valid manifest becomes an order. |
| `test_missing_or_empty_quantities_give_one_line_of_default` | ORD-06 | missing or empty quantities give one line of default. |
| `test_default_quantity_comes_from_config` | ORD-06, CFG-04 | default quantity comes from config. |
| `test_quantity_below_one_is_rejected` | ORD-06, UI-07 | quantity below one is rejected. |
| `test_po_and_customer_come_from_config` | ORD-07, CFG-04 | po and customer come from config. |
| `test_order_id_is_stable_and_tracks_inputs` | ORD-08 | order id is stable and tracks inputs. |
| `test_mass_is_the_supplied_mass_not_volume_times_density` | ORD-09 | Box 100x80x60 mm in steel would be 0.00048 m3 x 7850 = 3.768 kg; the manifest says 12.5. |
| `test_dimension_tolerance_boundary` | ORD-05 | GLB is 100 mm; declared 101.0 is within 1 mm; declared 101.5 is not. |
| `test_dimension_mismatch_names_the_axis` | ORD-05 | dimension mismatch names the axis. |
| `test_model_path_outside_manifest_folder_refused` | ORD-04, UI-07 | model path outside manifest folder refused. |
| `test_model_in_subfolder_loads` | ORD-04 | model in subfolder loads. |
| `test_missing_model_file` | ORD-03, UI-07 | missing model file. |
| `test_duplicate_part_id` | ORD-03, UI-07 | duplicate part id. |
| `test_invalid_field_names_part_and_field` | ORD-03, UI-07 | invalid field names part and field. |
| `test_missing_required_field` | ORD-03, UI-07 | missing required field. |
| `test_empty_parts_list_and_bad_json_and_missing_file` | ORD-03, UI-07 | empty parts list and bad json and missing file. |
| `test_top_level_must_be_an_object` | ORD-03 | top level must be an object. |
| `test_corrupt_glb_reports_part` | ORD-05, UI-07 | corrupt glb reports part. |
| `test_sample_manifest_gives_nine_lines` | ORD-01, ORD-06, ORD-03 | sample manifest gives nine lines. |
| `test_manifest_location_comes_from_config` | ORD-01 | manifest location comes from config. |

### tests/unit/test_designer.py (12 tests)

Code under test: `src/crate_designer/design/designer.py` (design_order).

Would fail if: instances were lost or duplicated, wall/lid clearance or bearer seating changed, the lift decision used < instead of <=, the heavy threshold moved, or DES-05 / DES-17 errors lost their rule or part.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_single_light_part_end_to_end_by_hand` | DES-11, DES-09, DES-17, DES-15 | 100 x 80 x 60 mm, 2 kg, qty 1. Box 134 x 114 x 94 -> unit 134 x 94 x 114, interior 184 x 144 x 177 (see test_packer); outer 246 x 206 x 264 (see test_structure). foam = interior 4,689,792 - unit 1,435,944 - bearers 2 x (184 x 89 x 38) = 1,244,576 mm3 -> 0.002009 m3 fasteners = 0.15 x 2 x (.246*.206 + .246*.264 + .206*.264) = 0.0510 kg lumber = sum of the cut list (hand-listed below) x density. |
| `test_lift_decision_boundary_at_person_lift_limit` | DES-09, DES-08 | Gross is compared with <=: limit == gross -> handholds; limit just below -> skids. |
| `test_blocking_threshold_is_strictly_above_foam_only_limit` | DES-07, CFG-04 | foam_only_max_kg = 15: a 15 kg part is foam-only, 15.01 kg gets blocking. |
| `test_every_instance_placed_once_with_line_numbers` | SPL-01, ORD-10 | Part A on two lines (qty 3 and 2) + part B qty 1: 6 placements, crates sorted by part ID. |
| `test_line_with_zero_quantity_makes_no_crate` | SPL-01 | line with zero quantity makes no crate. |
| `test_placements_fit_with_wall_clearance_and_no_overlap` | DES-03, DES-04, DES-15 | placements fit with wall clearance and no overlap. |
| `test_part_that_cannot_be_laid_lower_than_long_is_rejected_with_rule_and_part` | DES-05, DES-16 | A cube part: its crate would be taller than long. DesignError names DES-05 and the part. |
| `test_part_over_box_rating_is_rejected` | DES-17, DES-16 | part over box rating is rejected. |
| `test_crate_grows_with_the_part` | DES-13 | A part 10 mm longer gives an interior longer by at least 10 mm (no fixed sizes). |
| `test_deterministic_for_code_built_order` | DES-14, ORD-10 | deterministic for code built order. |
| `test_all_crates_compact_and_not_on_end_for_varied_orders` | DES-15, DES-05 | all crates compact and not on end for varied orders. |
| `test_totals_and_notes` | DES-11 | totals and notes. |

### tests/unit/test_blueprint.py (13 tests)

Code under test: `src/crate_designer/blueprint/renderer.py, svg_views.py` (render / plan_view / side_view / cents).

Would fail if: header, size, cost or assumed-value rows disappeared, markup were not escaped, the page pulled an external resource, or re-rendering a serialised design differed.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_cents_rounds_half_up_for_display` | CST-08, CST-07 | cents rounds half up for display. |
| `test_header_identifies_the_order` | BLP-02, CFG-05 | header identifies the order. |
| `test_crate_sizes_in_metric_and_imperial` | BLP-03 | crate sizes in metric and imperial. |
| `test_packing_list_and_manifest_show_each_part` | BLP-11 | packing list and manifest show each part. |
| `test_cost_lines_and_assumed_values_are_listed` | CST-07, CST-09 | cost lines and assumed values are listed. |
| `test_views_label_every_box_with_part_id_and_dimensions` | BLP-04 | views label every box with part id and dimensions. |
| `test_side_view_draws_only_the_front_row` | BLP-04 | Placements in the same x-column are shown once in the side view. |
| `test_tiny_boxes_get_no_label_but_are_drawn` | BLP-04 | tiny boxes get no label but are drawn. |
| `test_part_ids_are_escaped_in_svg` | BLP-04 | part ids are escaped in svg. |
| `test_part_names_are_escaped_in_the_page` | BLP-01, UI-07 | part names are escaped in the page. |
| `test_page_is_self_contained` | BLP-01 | page is self contained. |
| `test_render_from_serialised_design_is_identical` | BLP-16 | render from serialised design is identical. |
| `test_blocking_step_only_for_heavy_crates` | BLP-09, DES-07 | blocking step only for heavy crates. |

### tests/unit/test_storage.py (9 tests)

Code under test: `src/crate_designer/storage/local.py, memory.py, base.py` (LocalFolderStore / InMemoryStore / SAFE_NAME).

Would fail if: a save overwrote, the newest file were mis-picked (collision suffix order), an unsafe name could be opened, or writable() lied.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_save_creates_missing_folder_and_both_files` | BLP-13 | save creates missing folder and both files. |
| `test_save_never_overwrites` | BLP-14 | save never overwrites. |
| `test_same_timestamp_collision_gets_a_suffix` | BLP-14 | same timestamp collision gets a suffix. |
| `test_latest_returns_newest_for_that_order_only` | BLP-13, DEP-06 | latest returns newest for that order only. |
| `test_open_serves_only_safe_names` | BLP-13 | open serves only safe names. |
| `test_writable_true_and_false` | DEP-04 | writable true and false. |
| `test_in_memory_store_behaves_like_local_store` | BLP-15 | in memory store behaves like local store. |
| `test_safe_name_pattern` | BLP-13 | safe name pattern. |
| `test_latest_orders_collision_suffixes_numerically` | BLP-13, BLP-14 | Same-millisecond files are ...Z.html, ...Z-2.html ... ...Z-10.html; the newest is -10. Plain string sorting would put 'Z-10' before 'Z-2' and 'Z-2' before 'Z.html' (bug fixed in P0). |

### tests/unit/test_web.py (11 tests)

Code under test: `src/crate_designer/web/app.py, routes.py` (create_app routes / error handlers).

Would fail if: a route changed shape, a domain error stopped giving 422 with part/field/rule, a trace leaked into a 500, a failed design still stored a file, or /blueprints/ served an unsafe name.

| Test | Req | What it proves and why (hand-worked values) |
|---|---|---|
| `test_index_page_served` | UI-01 | index page served. |
| `test_healthz_ok_and_not_writable` | DEP-04 | healthz ok and not writable. |
| `test_current_order_summary_for_sample` | UI-03, ORD-01 | current order summary for sample. |
| `test_design_response_matches_blueprint_and_store` | UI-05, UI-06, CST-07 | design response matches blueprint and store. |
| `test_two_runs_make_two_blueprints` | BLP-14 | two runs make two blueprints. |
| `test_domain_error_is_422_with_field_and_part` | UI-07, ORD-03 | domain error is 422 with field and part. |
| `test_design_error_is_422_with_rule` | UI-07, DES-16 | design error is 422 with rule. |
| `test_unexpected_error_is_500_without_trace` | UI-07 | unexpected error is 500 without trace. |
| `test_blueprint_route_404_for_unsafe_or_missing` | BLP-13 | blueprint route 404 for unsafe or missing. |
| `test_blueprint_served_as_html` | BLP-15 | blueprint served as html. |
| `test_page_has_no_quantity_controls_or_model_viewer` | UI-04 | page has no quantity controls or model viewer. |

## Not covered

Items the P0 plan declares as shortcuts for a later milestone are listed here and were deliberately not tested (the tests would only lock in the shortcut):

| Item | Why not | Later step |
|---|---|---|
| Foam cut list, foam gaps, rounding to 5 mm + 3 mm (DES-18, DES-07 gaps) | P0 estimates foam as a volume and a block count only. Only the volume, the estimated block count and the density-based mass are tested (in `test_designer` and `test_cost`). | M5 |
| Tiers, MaxRects, candidate floor widths (DES-06 tiers, DES-15 full search) | P0 packs one tier in a regular grid. Compactness against the baseline, no-crate-on-end and no-box-on-end ARE tested. | M3 |
| Strength check (DES-10), simple beam rule | Not in P0 (`design/strength.py` is empty). | M4 |
| Independent checker (DES-12, DES-03/04/06 re-checks) | Not wired in; `checker/` is empty. Fit and clearance are checked directly from the design data in `test_designer`. | M7 |
| Cost-based splitter, alternatives, SPL-02..07 | P0 makes one crate per part ID. SPL-01 (every part placed once) is tested. | M8 |
| Fastener schedule, securing table, assembly steps, foam cut list, packing list columns, split rationale (BLP-05..08, 10, 12) | P0 blueprint is marked PROTOTYPE and has a reduced content set; only what exists is tested. | M9 |
| Logging file, "nothing published if the check fails" via the checker, timing log (NFR-05) | No logging file; pipeline logs a line only. Failure writes nothing is tested at the web level for DesignError. | M10 |
| Full data model (orientation labels, restraints, fasteners; spec §3) | Declared subset (log #37, A10). | M1 |
| Per-key config tests and the remaining spec §4.1 keys | P0: "all Appendix A keys load; no tests per key yet". Tested: the generic validation behaviour, a handful of keys by name, A12. | M1 |
| Bad-input fixtures file (`scripts/make_fixtures.py`) | Not built yet; the intake tests build GLBs and manifests in `tmp_path` instead. | M2 |
| `__main__.py` start-up (DEP-01, DEP-02 refusal from a non-loopback address) | Starts a real server; Demo/Test belongs to M11/M12. | M11, M12 |
| Browser behaviour of the page (UI-02 table timing, UI-09 progress, UI-10) | Needs a browser; only the static markers (hidden manifest, no controls) are tested. | M11 |
| UI-08 30 s limit, NFR-02 end-to-end through a real server | `tests/e2e/` does not exist yet. | M12 |
| `max_crate_gross_kg` as a **hard limit in the designer** (DES-16 cap) | The setting loads and validates (A12), but no design code reads it yet (`grep` finds it only in `config.py`). So "a fixture part with a mass above `max_crate_gross_kg`" cannot be tested. Not listed as a P0 shortcut in `plan.md`: **please confirm it is meant for M8 (splitter/hard limits)**. | M8 (assumed) |

## Bugs found

Both were found by new tests and are clear bugs in P0's own code. Both are fixed, with a regression test each.

1. **`src/crate_designer/intake/manifest_file.py`, `ManifestFileSource.load`.** A manifest whose top level is not an object (for example `[1, 2]`) made pydantic return an empty error location, and `str(loc[-1])` raised an uncaught `IndexError`. Through the web app that is an HTTP 500 "internal error" instead of the 422 with a field that UI-07 and ORD-03 ask for. Fix: `field = str(loc[-1]) if loc else "manifest"`. Test: `test_top_level_must_be_an_object`.
2. **`src/crate_designer/storage/local.py`, `LocalFolderStore.latest`.** It picked the newest blueprint by plain string sort. When two runs land in the same millisecond the second file is named `...Z-2.html`, and `-` sorts before `.`, so `...Z-2.html` sorted *before* `...Z.html` and `latest()` returned the older file; `-10` also sorted before `-2`. Fix: sort with a key `(timestamp, collision number)` (new helper `_age_key`). Tests: `test_latest_returns_newest_for_that_order_only`, `test_latest_orders_collision_suffixes_numerically`.

## Observations (no change made)

- `max_crate_gross_kg` is not used by any design code yet (see "Not covered").
- `structure.build` with `forklift=True` on a very small crate gives skid openings narrower than 200 mm and only appends a WARNING to the lift text (tested in `test_forklift_too_small_crate_gets_a_warning`). In P0 the designer decides forklift only by weight, so a light-but-over-23-kg small crate could carry that warning into a blueprint. Whether DES-08 should fail the design (checker, M7) is for the requirements stage.
- `Settings.assumed_values()` omits `runtime` and `lumber_catalog` rows; the blueprint's assumed-values table therefore does not list the lumber catalog (CFG-05 says "the configuration values it used"). Left for M9.

## Commands run

```
.venv/bin/python -m pytest -q                       -> 171 passed
.venv/bin/python -m ruff check .                    -> All checks passed
.venv/bin/python -m pytest --cov=crate_designer --cov-report=term-missing -q   -> TOTAL 97 %
.venv/bin/python scripts/trace_report.py            -> 79/94 covered; 15 without a test (all later milestones)
.venv/bin/python scripts/compliance_check.py        -> "all measurements pass"
```

Requirements still without a test after P0: 15 "Test"-method items (and several Demo/Inspect items) are listed as gaps in `reports/traceability.md`; they belong to later milestones (see "Not covered").

---

## Section: 2026-12-14, test builder re-run after A13 / Q-18 (log #53)

**Re-run after A13 / Q-18 (log #53).** Branch `feat/m0-skeleton`, uncommitted changes. Change under test: DES-05(b) now lengthens a crate with foam at both ends instead of rejecting it; DES-15(a) does not count the added length; `best_grid` no longer raises and prefers not-on-end candidates; `_crate` loops until outer and interior are longer than high; `CrateDesign.lengthened_mm`; compliance_check measures DES-15a without the lengthened part and adds a DES-05(b) column; PROTOTYPE note Q-19.

### Summary
- **180 tests, 180 passed** (was 171, with 5 failing on the old "reject" rule). Net +9: 8 new in `test_designer.py`, 1 new in `test_packer.py`; 5 old tests updated in place (none deleted, none weakened).
- `ruff check .`: all checks passed. (`ruff format --check` only flags `spec.md:298`, a markdown file; not touched here.)
- Coverage, whole package 97 % (883 statements, 28 missed; unchanged missed lines are the same ones listed in the first section). Changed modules: `design/designer.py` 100 %, `design/packer.py` 100 % (the dead empty-row guard is gone, so the old missed line 71 no longer exists), `design/orient.py` 100 %, `model/design.py` 100 %, `config.py` 100 %.
- `scripts/trace_report.py`: 79/94 covered, 15 without a test (all later milestones, as before).
- `scripts/compliance_check.py`: **all measurements pass** (3 crates, all "Not on end (DES-05b)" = yes, DES-15a measured without the lengthened part).
- Mutation spot check by the builder on the new tests, each caught: foam ignores blocking volume; `foam_blocks_per_unit * n` made constant; transposed cell enumeration; `on_end` removed from the sort key; x shift `extra / 2` removed. (Removing the `foam_cut_increment_mm` from the step makes the lengthening loop never end, so it hangs; it cannot pass silently, but it is an infinite loop rather than a test failure.)

### Correction of an earlier claim
The first section said the missed line `design/packer.py:71` was an "unreachable fallthrough guard `vol > limit`". That was wrong. Line 71 was the whole-empty-row guard `if (ny - 1) * nx >= n: continue`, which is provably dead (`ny = ceil(n / nx)` gives `(ny - 1) * nx < n`). The `vol > limit` filter is live (caught by `test_every_crate_is_no_larger_than_the_baseline`). The editor removed the dead guard in this change.

### Updated tests (requirement changed; rewritten to the new rule, not weakened)
| Test | Why it changed | New check (worked by hand) |
|---|---|---|
| `test_compliance_fixes.py::test_crate_that_would_stand_on_end_is_returned_for_lengthening_not_rejected` (was `..._is_rejected`) | `best_grid` no longer raises DesignError DES-05. | Cube 100, wall 25, base_h 200: returns interior 150 x 150 x (200 + 100 + 25 = 325), unit 100^3, with no error. |
| `test_designer.py::test_single_light_part_end_to_end_by_hand` | The 100 x 80 x 60 part's best fit has outer 246 x 206 x 264 (264 > 246), so it is now lengthened. | Shortfall 264 - 246 = 18, + 5 = 23 mm. Interior 207 x 144 x 177, outer 269 x 206 x 264, lengthened_mm 23, x = 25 + 11.5 = 36.5. Foam 207*144*177 - 1,435,944 - 2 x 207*89*38 = 2,439,924 mm3 = 0.0024 m3. Lumber re-listed with the new lengths (runners/deck/lid 269, bearers 207, side walls and cleats 231). Gross and fastener mass re-derived the same way as before. |
| `test_designer.py::test_cube_part_is_lengthened_not_rejected` (was `test_part_that_cannot_be_laid_lower_than_long_is_rejected_with_rule_and_part`) | A cube part is no longer rejected. | Box 134 cube, interior 184 x 184 x 197, outer 246 x 246 x 284: shortfall 38 + 5 = 43. Interior 227, outer 289 > 284, lengthened 43 mm, x = 25 + 21.5 = 46.5; right-end foam (227 - (46.5 + 134) = 46.5) equals left-end foam. |
| `test_packer.py::test_crate_height_equal_to_length_is_returned_not_rejected_boundary` (was `test_crate_height_must_be_below_length_boundary`) | Height == length no longer raises. | base_h 24 -> interior 150 x 150 x 149 (not on end); base_h 25 -> 150 x 150 x 150, returned as is (the designer lengthens it). |
| `test_web.py::test_design_error_is_422_with_rule` | A cube no longer triggers a DesignError, so it cannot give the 422. | Uses another real trigger: a 31 kg part (> `box_max_part_kg` 30) gives HTTP 422 with `rule == "DES-17"`, `part_id == "A"`, and nothing published. Now tagged DES-17 as well. |

Two further existing tests were adjusted only to drop dead code for the old behaviour (both still assert what they did): in `test_packer.py`, `test_chosen_layout_never_larger_than_independent_baseline` lost its `try/except DesignError: continue` (the cases it skipped are now checked too), and `test_crate_long_axis_is_x_and_no_whole_empty_row` now covers n = 1 (`range(1, 10)`).

### New tests
| Test | Code under test | Req | What it proves (hand-worked) and what would fail it |
|---|---|---|---|
| `test_packer.py::test_packer_prefers_a_not_on_end_candidate_within_the_baseline` | `packer.py:best_grid` sort key `on_end` | DES-05, DES-15 | Box 300 x 200 x 100, base_h 150: on-end candidate 350 x 150 x 375 (surface 480,000) vs not-on-end 350 x 250 x 275 (505,000), both within baseline 24,062,500. Asserts the larger not-on-end one wins. Fails if the key sorts by surface alone. |
| `test_designer.py::test_near_cube_is_lengthened_and_foam_includes_the_extra_length` | `designer._crate` | DES-05, DES-15 | 100 x 100 x 90 part: shortfall 28 + 5 = 33, interior 217 x 184 x 187, outer 279 x 246 x 274, x = 41.5, foam 3,772,204 mm3 = 0.0038 m3 (without the extra: 0.0029). Fails if the extra length is not foam, or the shift is wrong. |
| `test_designer.py::test_heavy_crate_lengthening_centres_parts_and_foam_excludes_blocking` | `designer._crate`, foam volume | DES-05, DES-15, DES-07 | **Gap (a)** of the validator. Heavy 20 kg x 2: lengthened 45, interior 429 x 337 x 297, parts at x = 47.5 (y 25 and 178). Foam = 42,938,181 - 20,945,808 - 5,803,512 - 2,793,532 (blocking) = 13,395,329 mm3 = 0.0134 m3 (0.0162 if blocking were not subtracted; mutation caught). The un-lengthened size 384*337*297 = 38,434,176 is within the baseline 40,622,976. The blocking volume is summed from the cut list (item sizes hand-listed). |
| `test_designer.py::test_crate_that_needs_no_lengthening_has_zero_lengthened_mm` | `designer._crate` | DES-05, DES-15 | 100 x 80 x 60 qty 3: interior 332 x 184 x 177, outer 394 x 246 x 264; lengthened_mm 0, parts at x = 25, 119, 213 (no shift). Fails if lengthening is applied unconditionally. |
| `test_designer.py::test_every_crate_is_lower_than_long_inside_and_outside` | `designer._crate` | DES-05 | Six part shapes (tiny, cube, near-cube, long) x quantities 1, 2, 3, 6: interior and outer height below length; lengthened is 0 or at least one 5 mm increment. |
| `test_designer.py::test_lengthened_crate_stays_within_baseline_when_end_foam_is_not_counted` | `designer._crate`, `CrateDesign.lengthened_mm` | DES-15, DES-05 | Single part: full interior 5,276,016 mm3 is above the baseline 4,737,632, but (207 - 23) * 144 * 177 = 4,689,792 is within it. Fails if the added length were counted against, or the field mis-recorded. |
| `test_designer.py::test_foam_blocks_estimate_scales_with_quantity_and_drives_pack_labour` | `designer._crate`, `cost/calculator.py` pack labour | DES-07, DES-11 | **Gap (b).** qty 1 -> 10 blocks, qty 3 -> 18 = 4*3 + 6. Setting `foam_minutes_per_block` to 0 lowers the packaging cost by 2 x blocks x 45/60 = $15.00 (qty 1) and $27.00 (qty 3); the total moves by the same amount only. Constant block count would fail (mutation caught). |
| `test_designer.py::test_placement_order_three_boxes_in_a_two_by_two_grid` | `designer.design_order` placement loop | DES-06, DES-15 | **Gap (c).** 4x4 bearer (89 mm), part 66 x 46 x 6 (box 100 x 80 x 40) qty 3 gives a 2 x 2 grid, interior 250 x 130 x 194; instances 1, 2, 3 at (25, 25), (125, 25), (25, 65), z 89. Transposed cell order fails (mutation caught). |
| `test_designer.py::test_gross_cap_note_says_positive_cap_is_not_enforced_yet` | `designer.PROTOTYPE_NOTES` | DES-14, DES-15 | Q-19: a note naming `max_crate_gross_kg` and M8 is in `Design.notes`. |

### Not covered (additions)
- `max_crate_gross_kg` positive cap: still not enforced (Q-19, M8); only the note is tested.
- Lengthening loop with more than one pass: single pass is enough for every real part/config tried; a second pass would need an unusual config (not reachable with the default one).

### Bugs found
None in this re-run. No change under `src/` by the test builder. (An accidental `git stash` / `pop` during checking restored all files; the suite and `git status` are unchanged.)

### Commands run
```
.venv/bin/python -m pytest -q                       -> 180 passed
.venv/bin/python -m ruff check .                    -> All checks passed
.venv/bin/python -m pytest --cov=crate_designer --cov-report=term-missing -q   -> TOTAL 97 %
.venv/bin/python scripts/trace_report.py            -> 79/94 covered; 15 without a test (later milestones)
.venv/bin/python scripts/compliance_check.py        -> "all measurements pass"
```
