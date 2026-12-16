# Phase 1 — requirements analysis

**Date:** 2026-12-15. **For:** Maxine (product owner).
**What was checked:** the whole phase 1 build (M0–M12, branch `feat/m12-e2e`, commit `b916ec0` plus the M12 work, since committed as `6ce3c5b` with no code changes beyond what was checked).
**Sources:** [requirements.md](requirements.md) (every row, all priorities), [intent.md](intent.md), [spec.md](spec.md), [plan.md](plan.md), [reports/traceability.md](reports/traceability.md) (regenerated today: 94 of 94 P1 and F rows have a tag), [intent-requirements-spec-check-phase1.md](intent-requirements-spec-check-phase1.md) (runs 1–18), [test-reports/](test-reports/), the code in `src/crate_designer/`, the tests in `tests/`, and the newest `Questions for Maxine.md` (up to Q-46).

**How.** For every requirement I looked for real proof, not just a tag. The traceability report only shows that a test *carries* the requirement's ID. So for every P1 and F row I read the tagged test and asked: does it really do what the Verify line says? I also ran the full test suite (425 passed), the compliance script, and some extra orders of my own (one part alone, the synthetic test parts) through the designer and the independent checker. I searched the code for TODO, FIXME, XXX, "phase 2", "not yet" and "PROTOTYPE".

**Status words used below**

| Status | Meaning |
|---|---|
| **Done** | Built, and there is proof (a test, a check run or an inspection). |
| **Done with a default** | Built, but it rests on the default answer to an open question (Q-n). |
| **Partly done** | Built, but some cases do not work yet. What's missing is written next to it. |
| **Demo pending** | Built. It needs you to see or do something before it counts as proven. |
| **Not done** | Not built. Expected for the phase 2 (P2) rows. |

All prices, rates, strength ratings and limits in the configuration are **placeholders** (requirements Appendix A and C). That is how the requirements were written, so it does not change a row's status on its own. But it means every cost and weight on the blueprint is an estimate until Hadrian gives real values (see [T-30](#t-30)).

---

## 1. Summary

### Counts

| Status | P1 | F | P2 | Total |
|---|---|---|---|---|
| Done | 67 | 7 | 0 | **74** |
| Done with a default | 8 | 1 | 0 | **9** |
| Partly done | 2 | 0 | 0 | **2** |
| Demo pending | 8 | 0 | 0 | **8** |
| Not done | 0 | 1 | 9 | **10** |
| **Total** | **85** | **9** | **9** | **103** |

**P1 or F rows that are not fully done:**

- **DES-08 (P1), partly done.** A crate with one heavy-ish part gets fork openings that are too narrow. The checker rightly refuses it, so no bad blueprint is published, but the order cannot be designed at all. This happens with **one sample bracket alone** (openings 122 mm, 200 mm needed) and **one sample housing alone** (162 mm). Q-40 is about this problem but says the sample order is not affected. That is true for the full 33-part order, not for these one-part orders. See [T-01](#t-01).
- **DES-18 (P1), partly done.** This is a new bug, and no Q-n covers it yet. For a small crate, the designer stores the total foam volume rounded to 4 decimals. The checker compares that number with the sum of the foam blocks to within 1 %, so the rounding alone makes it fail. **Every crate with less than about 0.005 m³ of foam is rejected.** That includes the "tiny" test part, and any single part up to about 80 × 60 × 40 mm. See [T-02](#t-02).
- **DEP-07 (F), not done.** There is no container image (no Dockerfile). Nothing in the design stops one from being added. See [T-41](#t-41).
- **Eight P1 rows are waiting for a demo** (setup from the README, the one-click walk-through, the three browsers, the print test and the assembly-step review). See [T-16](#t-16) to [T-21](#t-21).

### Headline risks

1. **Some small orders cannot be designed** ([T-01](#t-01), [T-02](#t-02)). Intent says the crates "range from a single part to a mixed batch". Today a single bracket, a single housing or a tiny part on its own fails with an error. The full sample order works.
2. **A very long part cannot be crated** ([T-03](#t-03)). The "very long" test part (2.4 m, 28 kg) fails the strength rule (DES-10). Its side blocking is a 1x6 board along 2.4 m, and with the placeholder ratings no stronger board fits. The 1.5 m sample shaft is fine.
3. **The sample order is now one crate of about 1 tonne** (Q-42). The cheapest split is one crate, 2081 × 1676 × 1194 mm outside, 1,011 kg, USD 5,399.98, against USD 6,210.58 for three crates. Nothing limits the crate weight, because `max_crate_gross_kg` is 0 (no cap). Your shipper may not accept a crate that heavy ([T-22](#t-22)).
4. **All numbers are placeholders** ([T-30](#t-30)). Prices, strength ratings and packaging rates are estimates. The blueprint labels them "assumed placeholder" (CST-09, Q-45). The web page still shows a small "prototype" tag in its header ([T-35](#t-35)).
5. **The latest compliance run (run 18) says there are no phase 1 gaps.** That is too strong. It does not cover risks 1 and 2 above, the missing container image (DEP-07) or the demos still owed. It also says the fixtures (NFR-04) are "all tested", but the tiny and long test parts are never run through the designer in any test ([T-12](#t-12)).
6. **Some tests carry a requirement tag without really testing it** (section 3). The 94/94 traceability figure is real for tags, but about a dozen requirements are proven less strongly than the figure suggests.

---

## 2. Requirement by requirement

### Deployment and runtime (DEP)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| DEP-01 | P1 | Demo pending | One command, `python -m crate_designer`, and the setup are in the README. Still owed: a run on a clean checkout ([T-16](#t-16)). Only Windows has been used. Q-4 (macOS and Linux too?) is still open. |
| DEP-02 | P1 | Done | The config default is `127.0.0.1:8080`. `test_main_exits_with_code_2_on_config_error` proves that the configured host and port reach the server. **Weak test:** nothing checks that a connection from another machine is refused, or that a changed port answers ([T-04](#t-04)). |
| DEP-03 | P1 | Done | The whole test suite runs with outbound network blocked, including the end-to-end test of the sample order. No network code was found in `src/`. The tagged test (`test_network_is_blocked_except_loopback`) only proves that the block works ([T-05](#t-05)). |
| DEP-04 | P1 | Done | `GET /healthz` returns 200, or 503 with a reason (`test_healthz_ok_and_not_writable`, e2e). The configuration is read once at start-up, and the server does not start without it, so only the "folder not writable" state is tested ([T-13](#t-13)). |
| DEP-05 | F | Done | Paths come from config and resolve against the config folder (`test_runtime_paths_resolve_against_the_config_folder`). Tests run from temporary folders. |
| DEP-06 | F | Done | No order state is held in memory. A rebuilt app with the same folder still finds the blueprint (`test_design_response_matches_blueprint_and_store`, `test_latest_returns_newest_for_that_order_only`). |
| DEP-07 | F | Not done | There is no container image and no Dockerfile. Configuration already comes only from the config file and `CRATE_CONFIG`, so nothing blocks adding one ([T-41](#t-41)). |

### Configuration (CFG)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| CFG-01 | P1 | Done | One file, `config/crate_config.toml`. `test_no_hardcoded_numbers_in_design_or_cost` finds 0 business numbers in the code, and the compliance script agrees. **Two notes:** the scan covers only `design/` and `cost/`; and about 20 tests tagged CFG-01 test the data model or rotations, not configuration ([T-08](#t-08)). |
| CFG-02 | P1 | Done | `test_crate_config_env_var_overrides_default`. |
| CFG-03 | P1 | Done | A missing key or a bad value stops start-up with a message that names the key (`test_missing_key_names_the_key`, `test_negative_rate_names_the_key`, and `test_main_exits_with_code_2_on_config_error` as a real start-up). |
| CFG-04 | P1 | Done | Doubling the material rate doubles the material line, and a changed length limit makes the surcharge appear or disappear (`test_doubling_material_cost_per_sqft_doubles_material_line`, `test_changing_oversize_length_makes_surcharge_appear_or_disappear`). |
| CFG-05 | P1 | Done | The blueprint lists every assumed value and the config hash (`test_header_identifies_the_order`, `test_config_hash_is_stable_and_tracks_content`). |
| CFG-06 | P1 | Done | Every Appendix A key is in the file (`test_config_has_every_appendix_a_key`). |

### Order intake (ORD)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| ORD-01 | P1 | Done | The manifest comes from `manifest_path`. Tests switch it to other manifests, and the button loads them (`test_manifest_location_comes_from_config` and the web tests). |
| ORD-02 | P1 | Demo pending | One click (`POST /api/design`) gives the manifest and the blueprint in the end-to-end test. Still owed: seeing it in a browser ([T-17](#t-17)). |
| ORD-03 | P1 | Done with a default | Each bad field has a fixture, and each is rejected with the part and field named (`test_bad_fixture_rejected_with_expected_part_and_field`). It rests on **Q-3**: `material` is required, and `density_kg_m3` is optional and unused. |
| ORD-04 | P1 | Done | `../../etc/hosts` is refused, and a model in a sub-folder loads (`test_model_path_outside_manifest_folder_refused`, `test_model_in_subfolder_loads`). |
| ORD-05 | P1 | Done | The GLB size is checked to ±1 mm, including the boundary, a wrong scale and swapped axes (`test_m2_glb_matching.py`). |
| ORD-06 | P1 | Done | The sample gives 9 lines, and a part with no list gives one line of 1 (`test_sample_manifest_gives_nine_lines`, `test_missing_or_empty_quantities_give_one_line_of_default`). |
| ORD-07 | P1 | Done | P.O. and customer come from config and are labelled assumed (`test_po_and_customer_come_from_config`). |
| ORD-08 | P1 | Done | The order ID is stable (`test_order_id_is_stable_and_tracks_inputs`). |
| ORD-09 | P1 | Done | The supplied `mass_kg` is used, not volume × density (`test_mass_is_the_supplied_mass_not_volume_times_density`). |
| ORD-10 | F | Done | The designer depends only on the order model (the import-rule test), and orders built in code design fine. **Weak test:** no test compares the blueprint of an order built in code with the blueprint of the same order loaded from file, which is what the Verify line asks ([T-09](#t-09)). |

### User interface (UI)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| UI-01 | P1 | Done | One page at `/` (`test_index_page_served`, e2e). It will also be seen in the demo. |
| UI-02 | P1 | Done | The table has all 9 columns, including line mass and packed size. It is checked against Appendix B line by line in the e2e test, and the packed size (+34 mm per side) in `test_design_response_matches_blueprint_and_store`. |
| UI-03 | P1 | Done | 33 parts, 621.9 kg, P.O. and customer (`test_current_order_summary_for_sample`, e2e). |
| UI-04 | P1 | Done | No 3D view and no quantity controls (`test_page_has_no_quantity_controls_or_model_viewer`). |
| UI-05 | P1 | Done | Crate count, outer size, weight and cost per crate, and the total. **Weak test:** only the cost figures are compared with the blueprint. The outer size and weight are not ([T-14](#t-14)). |
| UI-06 | P1 | Demo pending | The link, folder and file name are returned and the file exists there (e2e, web test). Still owed: opening the link in a browser and finding the file ([T-17](#t-17)). |
| UI-07 | P1 | Done | Intake and design errors come back as readable messages with the part, field or rule, and there is never a stack trace (`test_domain_error_is_422_with_field_and_part`, `test_design_error_is_422_with_rule`, `test_unexpected_error_is_500_without_trace`). **Note:** when the checker rejects a design, the message is technical ("the independent checker rejected the design … DES-08 crate 1: 0 fork opening(s) …") and names no part ([T-36](#t-36)). |
| UI-08 | P1 | Done | The sample takes about 5–8 s against the 30 s limit (e2e asserts the limit). It was 0.2 s before M8. The 30 s value itself is still a placeholder (Appendix C #4). |
| UI-09 | P1 | Demo pending | The code disables the button and shows "busy" while it runs (`app.js`). This needs a browser to see ([T-17](#t-17)). |
| UI-10 | P1 | Demo pending | Only standard browser features are used. It needs a try in Chrome, Safari and Firefox ([T-18](#t-18)). |

### Crate design (DES)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| DES-01 | P1 | Done | Every member comes from the lumber catalog. The checker re-checks it, with a bad design per rule (`test_check_materials_*`). |
| DES-02 | P1 | Done | Nails and screws only (`test_fasteners`, `test_check_fasteners_*`). |
| DES-03 | P1 | Done | Every part lies inside the crate. The checker confirms it on the sample (`test_check_fit_*`, e2e). |
| DES-04 | P1 | Done with a default | 25 mm of foam to the walls and lid, re-checked by the checker (`test_check_clearance_*`). It rests on **Q-2**: support and restraint members are exempt. |
| DES-05 | P1 | Done | No box and no crate stands on end. Crates that would are lengthened (`test_no_box_stands_on_end`, `test_cube_part_is_lengthened_not_rejected`, `test_check_rotation_*`). Q-15, Q-17 and Q-18 are answered. |
| DES-06 | P1 | Done | Every box rests on crate structure (`test_check_support_*`). |
| DES-07 | P1 | Done with a default | Gaps of 3 mm or less, blocking on heavy boxes, and the six-direction restraint table (`test_check_secure_*`, `test_every_heavy_box_has_blocking_on_four_sides`). It rests on **Q-16** (every heavy box gets its own blocking, even inside a group) and **Q-27** (1x4 hold-downs that fit in the 25 mm foam room). |
| DES-08 | P1 | **Partly done** | Fine on the sample: 704 mm openings, and the checker passes. **Missing:** small crates over 23 kg get openings under 200 mm and are rejected by the checker. A lone bracket gets 122 mm, a lone housing 162 mm, and a 300 mm cube of 10 kg 162 mm. Q-40 is still open, and the designer even writes "WARNING: openings are narrower than the configured minimum" (`design/structure.py:208`). No test runs the checker on such a crate ([T-01](#t-01)). |
| DES-09 | P1 | Done | Crates of 23 kg or less get handholds (`test_lift_decision_boundary_at_person_lift_limit`, `test_check_handholds_*`). The 23 kg value is a placeholder (Appendix C #6). |
| DES-10 | P1 | Done with a default | Simple beam rules. A failing member is upgraded or doubled, or else the layout is refused (`test_m4_strength.py`). The sample passes 131 strength checks. It rests on **Q-28** (skid span 1220 mm), **Q-29** (the simple rules) and placeholder ratings (Appendix C #3). **Risk:** the "very long" test part (2.4 m, 28 kg) cannot be crated at all ([T-03](#t-03)). The checker's own re-check of strength is moved to phase 2 (log #133). |
| DES-11 | P1 | Done | Gross weight = parts + lumber + fasteners + packaging. The compliance script differs by only +0.08 kg on the sample. `test_single_light_part_end_to_end_by_hand` checks the sum against the design's own figures, and `test_lumber_mass_kg` checks volume × density. The checker's own re-check is moved to phase 2. |
| DES-12 | P1 | Done | An independent checker (it imports nothing from the designer, which the import-rule test enforces). There is one bad design per rule for DES-01–09, 17 and 18 (`test_m7_checker.py`), and nothing is published when it fails (`test_check_failed`, `test_run`). The re-checks of DES-10 and DES-11 are phase 2, as you decided (log #133). |
| DES-13 | P1 | Done | A part 10 mm longer gives a crate at least 10 mm longer (`test_crate_grows_with_the_part`). |
| DES-14 | P1 | Done | The same input gives the same design. **Note:** the sample is designed twice, not 10 times as spec §6 says (10 times is done on a small order), and one tagged test does not test this at all ([T-10](#t-10)). |
| DES-15 | P1 | Done | Never bigger than the baseline, and waste beyond padding ≤ 0.15 (the sample has 0.10). Checked in the e2e test, `test_every_crate_is_no_larger_than_the_baseline` and the compliance script. Q-15 and Q-22 are answered. |
| DES-16 | P1 | Done with a default | A part over a limit fails with the part and rule named, and nothing is published (`test_split` "part_over_cap", `test_part_over_box_rating_is_rejected`). It rests on **Q-42**: `max_crate_gross_kg = 0`, so there is no weight cap today ([T-22](#t-22)). |
| DES-17 | P1 | Done | Two layers of wrap and its own box, so +34 mm per side. A part over 30 kg fails (`test_packed_sizes_and_areas_by_hand`, `test_part_at_box_rating_is_accepted_and_over_is_rejected`). The packaging values are the Q-12 suggested defaults. |
| DES-18 | P1 | **Partly done** | Foam blocks fill every gap on the sample (196 blocks, the checker passes). **Missing:** any crate with less than about 0.005 m³ of foam is rejected by the checker under DES-18. The designer stores the foam volume rounded to 4 decimals (`design/designer.py:102`), and the checker allows only 1 % difference (`checker/rules.py:458`). Reproduced with the "tiny" test part and with single parts of 5, 20, 50 × 40 × 30 and 80 × 60 × 40 mm. No question covers this yet ([T-02](#t-02)). |

### Splitting an order into crates (SPL)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| SPL-01 | P1 | Done | Every part is placed exactly once (`test_instances`, `test__give_out`, e2e: 33 placed). |
| SPL-02 | P1 | Done | No parts-per-package input exists on the page or in the run. The cap is test-only. |
| SPL-03 | P1 | Done with a default | A hand enumeration confirms the lowest-cost split (`test_split` "lowest_cost"). Ties go to fewer crates, then to lower weight. On the sample, 5 options are compared and the single crate is cheapest. It rests on **Q-42** (no weight cap, so the 1-tonne crate wins). |
| SPL-04 | P1 | Done | Two different part IDs share one crate when that is cheaper (`test_split` "mixed_ids"). The sample crate holds all three IDs. |
| SPL-05 | P1 | Done | A split that avoids a surcharge wins only when it is cheaper overall, and one crate is kept when splitting costs more (`test_split`). **Weak test:** the Verify line asks for a crate that triggers *both* surcharges, but the fixture checks "oversize or overweight" ([T-11](#t-11)). |
| SPL-06 | P1 | Done | The blueprint shows "Why 1 crate" with 5 options and their costs, e.g. one crate per part ID at USD 6,210.58 (+810.60). Checked by rendering the sample blueprint today, and in `test_split_rationale`. |
| SPL-07 | F | Done | A test-only cap of 4 gives crates of at most 4 parts (`test_split` "parts_per_package_cap"). |

### Cost (CST)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| CST-01 | P1 | Done | A hand-calculated crate matches to the cent: USD 389.71 (`test_cost_crate`). |
| CST-02 | P1 | Done | Material from the cut-list area (`test_cost_crate`). |
| CST-03 | P1 | Done | Fasteners at 5 % of material (`test_cost_crate`). |
| CST-04 | P1 | Done | Labor (`test_cost_crate`). |
| CST-05 | P1 | Done | A dense crate and a bulky crate are both tested (`test_cost_crate`). |
| CST-06 | P1 | Done | Tested at the limit, just under, just over, and both together (`test_cost_crate`). |
| CST-07 | P1 | Done with a default | Every line, per crate and in total, on the blueprint and the page (`test_display_lines`, `test_render_includes_cost_lines_per_crate`). It rests on **Q-30**: each column adds up exactly, but a row can be a cent off. |
| CST-08 | P1 | Done | Exact decimals, rounded only for display (`test_money`, `test_costs_stay_exact_until_display`). |
| CST-09 | P1 | Done | "Assumed placeholder" labels on the blueprint (`test_cost_lines_and_assumed_values_are_listed`). Q-45 is answered (keep the placeholders labelled). |
| CST-10 | F | Done | Cost is its own component, called directly with a crate (`test_cost_crate`). |
| CST-11 | P1 | Done | The packaging line matches a hand calculation, USD 13.69 (`test_cost_crate`). The rates are the Q-12 suggested defaults. |

### Blueprint (BLP)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| BLP-01 | P1 | Demo pending | One self-contained file with no outside links (`test_page_is_self_contained`), and a print style sheet. **Not tested:** printing to PDF on US Letter and A4. Q-5 (default: a manual print check) is still open ([T-19](#t-19)). |
| BLP-02 | P1 | Done | Order ID, P.O., customer, time, config hash and manifest (`test_header_identifies_the_order`). |
| BLP-03 | P1 | Done | Metric and imperial sizes and weights (`test_crate_sizes_in_metric_and_imperial`). |
| BLP-04 | P1 | Done | Plan, front and side views with box outlines labelled with the part ID, and no mesh data (`test_crate_views`, `test_every_view_draws_every_box`). |
| BLP-05 | P1 | Done with a default | Cut list, packing list and foam cut list. The labels in the views equal the labels in the lists (`test_crate_views`). It rests on **Q-44**: the design data still writes cut-list labels as ranges (e.g. "B1–B26"), and the blueprint works around this by listing the real labels. |
| BLP-06 | P1 | Done | Lumber and foam volumes agree within 1 % on the sample (compliance script). **Weak test:** the tagged test (`test_cut_list`) only checks grouping. The 1 % check lives only in `scripts/compliance_check.py`, not in the test suite ([T-07](#t-07)). Small crates would also fail it, for the same reason as DES-18. |
| BLP-07 | P1 | Done | Fastener schedule, nails and screws only (`test_fasteners`). |
| BLP-08 | P1 | Demo pending | Numbered steps in build order, in the order you approved in Q-43 (`test_assembly_steps`). The Verify line needs a person to follow the steps for a single-part crate ([T-20](#t-20)). |
| BLP-09 | P1 | Done | How each part is held, and how the crate is lifted (`test_securing_rows`, `test_lifting`). |
| BLP-10 | P1 | Done | Cost breakdown, split reasoning and assumptions (`test_render_includes_cost_lines_per_crate`, `test_split_rationale`). |
| BLP-11 | P1 | Done | Parts per crate, with packed sizes (`test_packing_list_and_manifest_show_each_part`, `test_packing_rows`). |
| BLP-12 | P1 | Done | The wood specification with ISPM-15 (`test_wood_rows`, and seen in the rendered sample). |
| BLP-13 | P1 | Done | Written to `blueprints/<order-id>_<time>.html` through the storage interface, with the folder created if missing (`test_save_creates_missing_folder_and_both_files`, e2e). |
| BLP-14 | P1 | Done | Never overwritten: two runs give two files (`test_two_runs_make_two_blueprints`, `test_save_never_overwrites`). |
| BLP-15 | F | Done | Storage sits behind an interface, with a folder version and an in-memory version, and the app works with either. **Weak test:** nothing compares the page and blueprint content between the two ([T-09](#t-09)). |
| BLP-16 | F | Done | Saving the design data and rendering it again gives the same blueprint (`test_render_from_serialised_design_is_identical`). |

### Phase 2 — many orders (MUL)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| MUL-01 | P2 | Not done | `orders_dir` is in the config but unused (`config.py:48`, `crate_config.toml:12`). |
| MUL-02 | P2 | Not done | No `/orders` page. |
| MUL-03 | P2 | Not done | No `/orders/<id>` page. |
| MUL-04 | P2 | Not done | No batch processing. |
| MUL-05 | P2 | Not done | — |
| MUL-06 | P2 | Not done | — |
| MUL-07 | P2 | Not done | — |
| MUL-08 | P2 | Not done | The latest blueprint is already found again after a restart (DEP-06), which helps. |
| MUL-09 | P2 | Not done | The sample takes about 5–8 s, so five orders should fit in 150 s. Not measured. |

### Non-functional (NFR)

| ID | Pri | Status | Evidence / what's missing |
|---|---|---|---|
| NFR-01 | P1 | Done | `pytest` runs the whole suite with network blocked, and nothing is manual (425 passed today). **Weak test:** the tagged test is the import-rule test, which proves nothing about this ([T-06](#t-06)). |
| NFR-02 | P1 | Done | `tests/e2e/test_reference_scenario.py`: a real server on loopback, the sample order, Appendix B checked line by line, under 30 s. |
| NFR-03 | P1 | Done | `scripts/trace_report.py` maps all 94 P1 and F rows to tests, and now fails on a gap (`test_trace_report_main_exit_codes_and_output`). Some tags are noise (section 3). |
| NFR-04 | P1 | Done | Fixtures exist for the sample parts and for long, heavy, tiny, cube, wrong scale and missing list (`tests/fixtures/`). **But** the long and tiny fixtures fail when designed ([T-02](#t-02), [T-03](#t-03)), and no test designs them ([T-12](#t-12)). |
| NFR-05 | P1 | Done | JSON-lines log with run start, six steps with timings, and run end or failure (`test_run`, `test_m10_logging.py`). |
| NFR-06 | P1 | Done | Paths are confined (ORD-04). A `<script>` part name stays plain text on the page (`app.js` uses `textContent` only) and in the blueprint (`test_part_names_are_escaped_in_the_page`). `../` requests are refused (`test_blueprint_route_404_for_unsafe_or_missing`). |
| NFR-07 | P1 | Done | Errors name the file, part, field or key (`test_m2_error_messages.py`, the config tests). See the note on checker messages under UI-07. |
| NFR-08 | P1 | Demo pending | The README covers setup, start, test, configuration and where blueprints go. Still owed: following it on a clean checkout ([T-16](#t-16)). |
| NFR-09 | F | Done with a default | A fresh client opens the blueprint and the current order by URL alone (e2e). It rests on **Q-46**: the `/orders/<id>` check waits for phase 2 ([T-28](#t-28)). |

---

## 3. Tagged tests that don't really test their requirement

The traceability report counts a requirement as covered as soon as one test carries its tag. These tags are weaker than they look:

| Requirement | Tagged test | Problem |
|---|---|---|
| DEP-02 | `test_main_exits_with_code_2_on_config_error` | It replaces the server with a fake and checks the host and port it would get. It never tries a real connection. |
| DEP-03 | `test_network_is_blocked_except_loopback` | It proves only that the test tool blocks the network. The real proof is the e2e test, which runs under that block but is not tagged DEP-03. |
| NFR-01 | `test_package_obeys_import_rules` | It checks import rules between modules, which has nothing to do with "one command, no network". |
| BLP-06 | `test_cut_list` | It checks that identical boards are grouped. It does not compare volumes. |
| CFG-01 | about 20 tests in `test_m1_model.py` and `test_m1_orient.py` | They test data types and rotations, not configuration. The real test scans only `design/` and `cost/`. |
| DES-14, DES-15 | `test_gross_cap_note_says_positive_cap_is_not_enforced_yet` | Its name is out of date (the cap is enforced now), and it only checks that no cap note exists. It tests neither rule. |
| ORD-10 | `test_deterministic_for_code_built_order`, `test_design_order` | They use orders built in code, but never compare them with the same order loaded from file. |
| BLP-15 | `test_in_memory_store_behaves_like_local_store` | It tests only the store's save and find. It does not run the scenario on both stores and compare the results. |
| BLP-01 | `test_page_is_self_contained`, `test_part_names_are_escaped_in_the_page` | They check "no outside links" and escaping. Nothing tests printing (Q-5). |
| SPL-05 | `test_split` "split_to_avoid_surcharge" | It accepts "oversize **or** overweight", but the Verify line asks for both. |
| DES-08 | `test_lift_decision_boundary_at_person_lift_limit`, `test_opening_mm` | The designer's own tests never run the checker on small heavy crates. That is why the Q-40 problem is not caught by any failing test. |
| NFR-04 | (Inspect) `test_good_fixtures_cover_key_scenarios` | It only checks that the fixture folders exist. The tiny and long parts are never designed. |

---

## 4. Open questions that affect the status

| Q | Affects | Default in use | Why it matters |
|---|---|---|---|
| [Q-40](Questions%20for%20Maxine.md#q-40) | DES-08 | Designer not fixed; the checker rejects | It is wider than the question says: one sample bracket alone, or one housing alone, also fails. |
| [Q-42](Questions%20for%20Maxine.md#q-42) | DES-16, SPL-03 | No weight cap, so the sample is one 1,011 kg crate | Whether the shipper accepts it. |
| [Q-2](Questions%20for%20Maxine.md#q-2) | DES-04 | Support and restraint members exempt from the 25 mm foam room | Change already made; needs your OK. |
| [Q-3](Questions%20for%20Maxine.md#q-3) | ORD-03, ORD-09 | `material` required, density unused | Change already made; needs your OK. |
| [Q-4](Questions%20for%20Maxine.md#q-4) | DEP-01 | Windows, macOS and Linux | Only Windows has been tried. |
| [Q-5](Questions%20for%20Maxine.md#q-5) | BLP-01 | A manual print check | The print test has not been done. |
| [Q-16](Questions%20for%20Maxine.md#q-16) | DES-07 | Blocking on all four sides of every heavy box | It makes the crate larger. |
| [Q-27](Questions%20for%20Maxine.md#q-27) | DES-07, DES-10 | 1x4 hold-downs in the 25 mm foam room | — |
| [Q-28](Questions%20for%20Maxine.md#q-28) | DES-10 | Skid span 1220 mm | — |
| [Q-29](Questions%20for%20Maxine.md#q-29) | DES-10 | The simple strength rules in spec §4.3 | Together with the placeholder ratings, this is why the 2.4 m part fails. |
| [Q-30](Questions%20for%20Maxine.md#q-30) | CST-07 | Columns add up exactly; rows may be a cent off | — |
| [Q-44](Questions%20for%20Maxine.md#q-44) | BLP-05 | Ranged labels kept in the design data; the blueprint shows the real labels | — |
| [Q-46](Questions%20for%20Maxine.md#q-46) | NFR-09 | Phase 1 routes tested; `/orders/<id>` waits for phase 2 | — |
| [Q-31](Questions%20for%20Maxine.md#q-31) | DES-10, UI-08, DES-18 | Phase 2 candidates kept out of the phase 2 file | Your request today ("anything TODO should go into the scratch plan") covers this, so the five items are now added to the phase 2 file. |
| [Q-12](Questions%20for%20Maxine.md#q-12), Appendix C | CST-*, DES-07/09/10/16/17, UI-08 | Placeholder prices, ratings and limits | Every number is an estimate. |
| [Q-8](Questions%20for%20Maxine.md#q-8) | intent ("approve it") | Review only, no approve button | Later phase. |

**Open, but they don't change any requirement's status:** Q-6 (check against the PDF brief), Q-7 (the old snapshot folder), Q-14 (log numbering), Q-26 follow-up (M1/M2 tests written before the one-test-per-function rule), and Q-33, Q-35 and Q-38 (monitor process).

**New issue that needs a question:** the DES-18 small-crate rounding bug ([T-02](#t-02)). It is not in the Questions file yet.

---

## 5. TODO list

<a id="todo-list"></a>
Each item has its source and a one-line action. "Code" means a file and line in this worktree.

### A. Designer problems (P1 rows not fully done)

| # | Source | What | Action |
|---|---|---|---|
| <a id="t-01"></a>T-01 | DES-08, [Q-40](Questions%20for%20Maxine.md#q-40), code `design/structure.py:189-208` | Small crates over 23 kg get fork openings under 200 mm. A lone bracket gets 122 mm, a lone housing 162 mm; the checker rejects them and no blueprint is made. | Decide on Q-40. Then fix the skid layout for small heavy crates and add a test that designs and checks one bracket alone. |
| <a id="t-02"></a>T-02 | DES-18, BLP-06, code `design/designer.py:102` and `checker/rules.py:458` | Foam volume stored rounded to 4 decimals, so the checker's 1 % check fails every crate with less than about 0.005 m³ of foam (tiny parts). | Raise a new question. Then store the exact volume (or compare with an absolute tolerance) and add a test that designs the tiny fixture end to end. |
| <a id="t-03"></a>T-03 | DES-10, [Q-29](Questions%20for%20Maxine.md#q-29), NFR-04 fixture `tests/fixtures/good/long` | A 2.4 m, 28 kg part cannot be crated. The 1x6 side blocking along 2.4 m is overloaded and no stronger board fits. | Decide whether parts this long must ship. If so, allow stronger blocking or mid-length supports, or wait for real ratings, and add a test. |

### B. Test gaps

| # | Source | What | Action |
|---|---|---|---|
| <a id="t-04"></a>T-04 | DEP-02 | No real check of "local only" or of a changed port. | Add a test that starts the server and checks the bound address and the override port. |
| <a id="t-05"></a>T-05 | DEP-03 | The proof rests on the untagged e2e test. | Tag the e2e test DEP-03, or compare a blocked and an unblocked run. |
| <a id="t-06"></a>T-06 | NFR-01 | The tag is on the wrong test. | Move the tag to a test that really shows it, or mark NFR-01 as Inspect. |
| <a id="t-07"></a>T-07 | BLP-06 | The 1 % volume check lives only in `scripts/compliance_check.py`. | Add it to the test suite. |
| <a id="t-08"></a>T-08 | CFG-01 | About 20 unrelated tags, and the number scan covers only `design/` and `cost/`. | Remove the stray tags. Extend the scan to `checker/`, `blueprint/` and `web/`. |
| <a id="t-09"></a>T-09 | ORD-10, BLP-15 | No "same result" comparison: code-built order vs file, in-memory store vs folder. | Add the two comparisons the Verify lines ask for. |
| <a id="t-10"></a>T-10 | DES-14, spec §6, `tests/unit/test_designer.py:263` | The sample is designed 2 times, not 10. One test has an old name and wrong tags. | Rename or re-tag the test. Decide whether the sample needs 10 runs (about 5 s each). |
| <a id="t-11"></a>T-11 | SPL-05 | The fixture needs only one surcharge. | Add a fixture that triggers both. |
| <a id="t-12"></a>T-12 | NFR-04 | The tiny, long and cube fixtures are never designed. | Design and check every good fixture in one test. This would have caught T-02 and T-03. |
| <a id="t-13"></a>T-13 | DEP-04 | Only the "folder not writable" state is tested. | Accept this (the config is read at start-up), or have the health check re-read the config. |
| <a id="t-14"></a>T-14 | UI-05 | Only the cost is compared between the page and the blueprint. | Also compare the outer size and weight per crate. |
| <a id="t-15"></a>T-15 | [Q-26](Questions%20for%20Maxine.md#q-26) | M1/M2 tests predate the one-test-per-function rule. | Leave them, as with M7 (Q-41), unless you want them folded. |

### C. Demos and checks owed to you (phase 1 closure)

| # | Source | What | Action |
|---|---|---|---|
| <a id="t-16"></a>T-16 | DEP-01, NFR-08, [Q-4](Questions%20for%20Maxine.md#q-4) | Setup from the README on a clean checkout. | Follow the README on Windows; also on macOS and Linux if Q-4 says so. |
| <a id="t-17"></a>T-17 | ORD-02, UI-06, UI-09 | The one-click walk-through in a browser. | Click once; watch the busy sign and the disabled button; open the link; find the file. |
| <a id="t-18"></a>T-18 | UI-10 | Browsers. | Try the page in Chrome, Safari and Firefox. |
| <a id="t-19"></a>T-19 | BLP-01, [Q-5](Questions%20for%20Maxine.md#q-5) | The print test. | Print the sample blueprint to PDF on US Letter and A4 and check nothing is cut off. |
| <a id="t-20"></a>T-20 | BLP-08 | Assembly steps. | A reviewer follows the steps for a single-part crate (needs T-01 or T-02 fixed first, or a light part). |
| <a id="t-21"></a>T-21 | plan.md M12 "Done when" | M12's "Done when" includes "Maxine has seen a real blueprint". plan.md now ticks M12 ☑ (run 18, commit `6ce3c5b`), but the demo has not happened yet. | Hold the M12 demo and record your feedback as new questions. |

### D. Decisions waiting on open questions

| # | Source | What | Action |
|---|---|---|---|
| <a id="t-22"></a>T-22 | DES-16, SPL-03, [Q-42](Questions%20for%20Maxine.md#q-42), Appendix C #2 | One crate of 1,011 kg is chosen. | Ask the shipper for a weight limit and set `max_crate_gross_kg`. |
| <a id="t-23"></a>T-23 | DES-04, [Q-2](Questions%20for%20Maxine.md#q-2) | The clearance wording was changed. | Confirm. |
| <a id="t-24"></a>T-24 | ORD-03, ORD-09, [Q-3](Questions%20for%20Maxine.md#q-3) | `material` required, density unused. | Confirm. |
| <a id="t-25"></a>T-25 | DES-07, [Q-16](Questions%20for%20Maxine.md#q-16) | Blocking for heavy boxes inside a group. | Decide. |
| <a id="t-26"></a>T-26 | DES-07, DES-10, [Q-27](Questions%20for%20Maxine.md#q-27), [Q-31](Questions%20for%20Maxine.md#q-31) #3 | Hold-downs limited to the 25 mm foam room. | Decide whether crates may be taller for thicker hold-downs. |
| <a id="t-27"></a>T-27 | DES-10, [Q-28](Questions%20for%20Maxine.md#q-28), [Q-31](Questions%20for%20Maxine.md#q-31) #2 | Skid span 1220 mm assumed. | Get the real fork or dunnage spacing. |
| <a id="t-28"></a>T-28 | NFR-09, [Q-46](Questions%20for%20Maxine.md#q-46) | `/orders/<id>` in a fresh session. | Test it when MUL-03 is built (phase 2). |
| <a id="t-29"></a>T-29 | CST-07, [Q-30](Questions%20for%20Maxine.md#q-30); BLP-05, [Q-44](Questions%20for%20Maxine.md#q-44) | A cent across rows; ranged cut-list labels in the design data. | Decide both. If Q-44 is "fix it", correct `CutPiece.label` in `design/structure.py`. |
| <a id="t-30"></a>T-30 | Appendix C #1–#8, [Q-12](Questions%20for%20Maxine.md#q-12), [Q-29](Questions%20for%20Maxine.md#q-29), [Q-31](Questions%20for%20Maxine.md#q-31) #1 | Every price, rate, strength rating and limit is a placeholder (including 23 kg lift, 15 kg blocking, 30 s, lumber ratings). | Get real values from Hadrian and its shipper and put them in `config/crate_config.toml` (no code change needed). |
| <a id="t-31"></a>T-31 | [Q-31](Questions%20for%20Maxine.md#q-31) #4 | Foam blocks can be any size. | Decide whether to limit blocks to stock plank sizes. |
| <a id="t-32"></a>T-32 | UI-08, MUL-09, [Q-31](Questions%20for%20Maxine.md#q-31) #5 | The sample design now takes about 5–8 s (was 0.2 s before M8). | Measure larger orders and batches before phase 2 relies on the 30 s per order. |
| <a id="t-33"></a>T-33 | intent "trust it, approve it", [Q-8](Questions%20for%20Maxine.md#q-8) | No approve action. | Decide whether approval belongs in phase 2 or with the build-team loop. |
| <a id="t-34"></a>T-34 | [Q-31](Questions%20for%20Maxine.md#q-31) | The question's default said the phase 2 file would not be changed. | Your request today supersedes it. The main session should mark Q-31 answered. |

### E. Leftovers found in the code (grep for TODO, FIXME, XXX, "phase 2", "not yet", "PROTOTYPE")

| # | Source (code) | What | Action |
|---|---|---|---|
| <a id="t-35"></a>T-35 | `web/templates/index.html:10` | The page header still shows a "prototype" tag, while the blueprint no longer has a banner (Q-45). | Decide whether to keep it while prices are placeholders, or remove it. |
| <a id="t-36"></a>T-36 | UI-07, `pipeline.py:44-53` | Checker rejections reach the page as technical text with no part named. | Write a plain-language message that names the part. |
| <a id="t-37"></a>T-37 | `blueprint/renderer.py:353`, `blueprint/templates/blueprint.html.j2:38`, `design/designer.py:25-27` | The PROTOTYPE banner code is kept, but `PROTOTYPE_NOTES` is empty, so it never shows. | Keep it for future warnings or remove it. |
| <a id="t-38"></a>T-38 | `design/packer.py:60-61, 83-89` | `rows`/`cols` "for the prototype bearer count" are now used only by tests. | Remove them, or update the comment. |
| <a id="t-39"></a>T-39 | `model/design.py:3-5` | The docstring still says some fields stay empty "until M4/M5/M8". | Update the docstring. |
| <a id="t-40"></a>T-40 | `checker/rules.py:8-11` | The checker's own re-checks of strength (DES-10) and weight (DES-11) are not built. | Phase 2: already in [phase 2 file §4](phase-2-intent-considerations.md#4-independent-checker-strength-and-weight-from-monitor-log-133). |
| — | `config.py:48`, `config/crate_config.toml:12` | `orders_dir` is unused in phase 1. | Used by MUL-01 (T-42). |
| — | `design/structure.py:208` | "WARNING: openings are narrower…" | Same as T-01. |
| — | `scripts/chunk_start.py:136`, `config/monitor.json:14` | "todo" is a branch-name prefix for the monitor, not unfinished work. | None. |

No TODO, FIXME or XXX comments were found in `src/`, `scripts/` or `config/`.

### G. Found in the M12 demo (added by the editor, log #184)

| # | Source | What | Action |
|---|---|---|---|
| <a id="t-45"></a>T-45 | `web/static/app.js` (`showDesign`), UI-05 | The page total reads "1 crates"; the blueprint's "Total (1 crates)" row too. | Use the singular for one crate. |
| <a id="t-46"></a>T-46 | blueprint plan view, BLP-04 | With 3 tiers in one crate (the sample), the "Plan, lid off" view draws every tier on top of each other, so the boxes and labels overlap and are hard to read. | One plan view per tier, or a tier filter. |

### F. Not built (F and P2 rows, later phases)

| # | Source | What | Action |
|---|---|---|---|
| <a id="t-41"></a>T-41 | DEP-07 (F) | No container image. | Add a Dockerfile; build and run it; repeat DEP-01 and the sample order. |
| <a id="t-42"></a>T-42 | MUL-01…MUL-09 (P2) | Many orders: order list, order pages, batch runs, isolation, live folder, timing. | Phase 2 build. Already the theme of [phase 2 file §3](phase-2-intent-considerations.md#3-orders-and-packing). |
| <a id="t-43"></a>T-43 | intent "Deferred to phase 2", CST-10 | The cost alert threshold ("what total is too much?"). | Decide the threshold in phase 2 planning. |
| <a id="t-44"></a>T-44 | requirements §13 | Later phases: API intake, cloud hosting and accounts, build-team accept/flag, text and email alerts, delivery beyond local files, other blueprint formats (including the three sample formats), customer parts-per-package. | Direction only. Plan these after phase 2. |

**TODO count: 46** (T-01 to T-46; T-45 and T-46 added from the M12 demo). The three rows marked "—" are covered by other items or need no action.

---

## 6. Notes

- **How the tests were run.** In this worktree, `pytest` must be run with `PYTHONPATH=src`. The shared virtual environment in the main folder is installed from the main folder's `src/`, not this one. On a normal checkout (README setup) plain `pytest` works.
- **Numbers seen today (sample order):** 9 lines, 33 parts, 621.9 kg → 1 crate, inside 2019 × 1614 × 1005 mm, outside 2081 × 1676 × 1194 mm, 1,011.3 kg, USD 5,399.98 at placeholder prices, waste beyond padding 0.10, design time 4.8 s (compliance script) to 8.3 s (full run with rendering).
- **The four extra orders I ran** (designer, then checker): one bracket and one housing alone fail DES-08; one 300 × 200 × 150 mm part of 12 kg fails DES-08 (openings 90 mm); single parts up to 80 × 60 × 40 mm fail DES-18; the "long" fixture fails DES-10 in the designer. These pass: two housings, four brackets, one shaft, a bracket with a housing, one 200 × 150 × 100 mm part of 8 kg, and the cube, no-list, `<script>` name and sub-folder fixtures.
