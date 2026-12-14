# Compliance check: phase 1 build vs intent, requirements and spec

**Latest run:** 2026-12-13, run 3. Commit `adc22dc` + uncommitted changes (the approved fixes from logs #36 and #37). Step checked: P0 prototype + M0, after the fix of conflicts A10–A11.
**Against:** [intent.md](intent.md), [requirements.md](requirements.md) (P1 and F rows), [spec.md](spec.md).
**How:** the skill [validate-intent-requirements-spec](.claude/skills/validate-intent-requirements-spec/SKILL.md): read the docs and every module, run `scripts/compliance_check.py` (pytest 29 passed, ruff clean, traceability 44/94, 0 hardcoded numbers), check the intent's hard constraints.

Maxine's rule (log #34): **gaps are OK; going against intent, requirements or spec is NOT OK.**

| Group | Meaning | Action |
|---|---|---|
| **A. Conflict** | The code does something the docs forbid, computes a defined value differently, or differs from the spec without the spec being updated. | Fix, after Maxine approves. |
| **B. Declared prototype shortcut** | A P0 simplification listed in plan.md and on the blueprint's PROTOTYPE banner that breaks a "shall" until its milestone. | Fix in the named milestone. |
| **C. Gap** | Not built yet, and nothing contradicts the docs. | Build in the named milestone. |

## Summary (run 3)

- **A10 and A11 from run 2 are fixed** (table below).
- **1 new conflict, caused by the A11 fix:**
  - **A12:** spec §7 says `max_crate_gross_kg = 0` means no cap; the code expects `"none"` and rejects 0.
- **No intent hard constraint is broken.** All measurements pass.
- **Still open for Maxine: Q-15.** Following DES-15(a) exactly makes long single-row crates, and the shafts stand on end in a crate 1.6 m tall and 0.32 m wide.

## A. Conflicts open after run 3

| # | Rule | What the docs say | What the code does | Fix |
|---|---|---|---|---|
| A12 | **Spec §7** config sketch | `max_crate_gross_kg = 0  # 0 = no cap` | The config file uses `max_crate_gross_kg = "none"`. The loader accepts `"none"` or a positive number, and **rejects 0** (log #37). | Make the code follow the spec: accept `0` as no cap, and write `0` in the config file. Keep `"none"` as an alias. No doc change. |

## A. Conflicts from run 2 — fixed (log #37)

| # | Rule | Fix | Proof |
|---|---|---|---|
| A10 | Spec §3 data model | "Data model" row added to plan.md's P0 table (replaced in M1); a note added to the blueprint's PROTOTYPE banner; `baseline_volume_m3` added to spec §3. | plan.md P0 table; banner text; spec.md §3 |
| A11 | CFG-06 Appendix A keys | `orders_dir` and `max_crate_gross_kg` added to the config and loaded. | `test_config_has_every_appendix_a_key` (parses Appendix A); `test_max_crate_gross_none_means_no_cap` |

## A. Conflicts from run 1 — fixed (log #36)

| # | Rule | Fix | Proof |
|---|---|---|---|
| A1 | DES-15(a) compactness | The packer tries all 6 orientations and every grid, and rejects any layout larger than the baseline. The baseline is itself a candidate. | `test_every_crate_is_no_larger_than_the_baseline`; measured: interior = baseline for all 3 crates |
| A2 | CFG-01 hardcoded rules | New `[structure]` config section (member items, skid count, bearers per row, cleat spacing, handhold length, foam estimate). Items are validated against the catalog. | `test_no_hardcoded_numbers_in_design_or_cost` (0 found); `test_structure_item_must_be_in_catalog` |
| A3 | CST-08 exact decimals | `CrateCost` keeps exact values. Rounding happens only in the blueprint and the API (`cents`). | `test_costs_stay_exact_until_display`; measured "exact: yes" |
| A4 | DES-11 fastener mass | `fastener_mass_kg_per_crate_m2` × outer surface is added to the gross weight. | `test_gross_weight_includes_fasteners`; measured Δ ≤ 0.04 kg |
| A5 | DES-08/09 lift rule | The light version is built first and kept only if its **finished gross weight** is at or under the limit. | `test_lift_rule_uses_gross_weight` (a 2 kg part gets handholds, a 25 kg part gets skids) |
| A6 | DES-07 blocking | Heavy boxes are spaced by the blocking thickness. Blocking runs on all four sides of every heavy box. | `test_every_heavy_box_has_blocking_on_four_sides` |
| A7 | BLP-04 labels | Boxes in the plan and side views are labelled with the part ID and instance. | `test_views_label_boxes_with_part_id` |
| A8 | UI-02 manifest after the click | The manifest section is hidden until the button is clicked. On page load the page only looks up the latest blueprint. | `test_manifest_is_hidden_until_the_click` |
| A9 | Spec §5 template name | Spec updated to the static `web/templates/index.html` (Maxine approved fixing the conflicts with this fix). | spec.md §4.8, §5 |

**Found and fixed during the fix:** A1 made the crates narrow, so lengthwise skids gave fork openings of only 26–157 mm (DES-08 needs ≥ 200). Skids now run across the width when that's what gives the opening (spec §4.3 allows entry from the ends or from the long sides). Proof: `test_fork_openings_meet_the_minimum`, and openings of 700–1794 mm measured.

## B. Declared prototype shortcuts (unchanged)

| # | Rule | Shortcut | Fixed in |
|---|---|---|---|
| B1 | SPL-03…06 | One crate per part ID; no cost-based split, no alternatives. | M8 |
| B2 | DES-12 | No independent checker; blueprints are published unchecked. | M7, M10 |
| B3 | Spec §4.3 tiers | One tier only. | M3 |
| B4 | DES-18, BLP-05 | Foam is an estimate; there is no foam cut list. | M5 |

## C. Gaps (not built yet, no contradiction)

| Area | Missing | Milestone |
|---|---|---|
| Config | per-key tests for CFG-02/04/05; strength ratings (DES-10); `ui_time_limit_s`, `lateral_load_factor_g`, `exhaustive_split_max_parts` | M1 |
| Intake | `schema_version` check (ORD-03); bad-input fixtures (NFR-04); intake tests | M2 |
| Design | strength check (DES-10); `max_crate_gross_kg` hard limit (DES-16); DES-13 test; rotation label (DES-05) | M3, M4, M8 |
| Cost | hand-calculated tests (CST-01…11); per-line costs on the page (CST-07) | M6, M11 |
| Blueprint | front view (BLP-04); fastener schedule (BLP-07); six-direction securing table (BLP-09); PDF print test (BLP-01); re-render from JSON (BLP-16) | M9 |
| Logging | JSON-lines run log (NFR-05) | M10 |
| Web | line mass and packed-size columns (UI-02); error fixture tests (UI-07); other browsers (UI-10) | M11 |
| Tests and docs | e2e through a real HTTP server (NFR-02); README start command (DEP-01, NFR-08); Dockerfile (DEP-07) | M12 |

## D. Verified compliant

| Rule | Evidence |
|---|---|
| Intent hard constraints | Wood with nails and screws only (catalog plus `fastener_types`); always a wooden outer crate; one part per box (DES-17 test); foam fills the gaps (estimated, B4); packaging modeled in size, weight and cost; nothing hardcoded (0 literals); meshes never shown; local only (DEP-03). |
| DEP-02…06 | Config host and port (default loopback); no network; `/healthz`; no absolute paths; stateless. |
| CFG-01, 03, 05 | One config file, 0 hardcoded numbers; validation names the key; the blueprint lists the values and the hash. |
| ORD-01, 04, 05, 06, 08, 09, 10 | As run 1 (manifest from config, path confinement, GLB check, 9 lines / 33 parts, stable ID, `mass_kg` used, order built in code works). |
| DES-01…04, 07, 08, 09, 11, 14, 15, 17 | Tests listed above, plus the smoke tests; measurements below. |
| SPL-01, 02 | Every part placed once; no parts-per-package input. |
| CST-01…06, 08, 10, 11 | Formulas as specified; exact sums; surcharges strict `>`; a separate cost component. |
| UI-02 (timing), 03…09 | Manifest after the click; totals; no 3D and no quantity controls; crate summary; blueprint link; readable errors; 15 ms; busy state. |
| BLP-02, 03, 04 (labels), 08, 11…15 | Header; metric and imperial; part-ID labels; build-order steps; contents; ISPM-15; timestamped, never overwritten; storage interface. |
| NFR-01, 06 | One-command suite; escaping and path safety. |
| Spec §2.2 | Import rules test passes. |

## Measurements (run 2, sample order)

| Crate | Interior (mm) | Interior m³ | Baseline m³ | Void | Foam room | Lift | Fork opening | Gross | Surcharges |
|---|---|---|---|---|---|---|---|---|---|
| 1 — 13 brackets | 3580 × 342 × 457 | 0.560 | 0.560 | 0.32 | 25 mm | forklift, from the long sides | 1688 mm | 395.5 kg | oversize, overweight |
| 2 — 7 shafts (on end) | 1606 × 256 × 1627 | 0.669 | 0.669 | 0.31 | 25 mm | forklift, from the long sides | 700 mm | 292.7 kg | overweight |
| 3 — 13 housings | 3794 × 519 × 542 | 1.067 | 1.067 | 0.21 | 25 mm | forklift, from the long sides | 1794 mm | 289.4 kg | oversize, overweight |

Total: 3 crates, 977.5 kg, USD 5,811.67 at placeholder prices (run 1: 1,114 kg, USD 6,104). Design time 15 ms.

Note for M4: with skids 1.7 m apart, the deck span between skids is long. The strength check (DES-10, a gap) will have to add a skid or a stronger deck.

## Run history

| Run | Date | Step checked | Conflicts | Outcome |
|---|---|---|---|---|
| 1 | 2026-12-13 | P0 + M0 (commit `adc22dc`), [log #34](Phase_1_BUILD_LOG.md#entry-34) | 9 (A1–A9) | Reported. Maxine approved fixing. |
| 2 | 2026-12-13 | After fixing A1–A9, [log #36](Phase_1_BUILD_LOG.md#entry-36) | 2 new (A10, A11); A1–A9 fixed | Maxine approved fixing A10–A11 (log #37). |
| 3 | 2026-12-13 | After fixing A10–A11, [log #37](Phase_1_BUILD_LOG.md#entry-37) | 1 new (A12); A10–A11 fixed | Awaiting Maxine's approval to fix A12. Q-15 still needs a decision. |
