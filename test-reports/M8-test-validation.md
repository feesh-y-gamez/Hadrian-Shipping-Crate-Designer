# M8 Test Validation Report

**Date:** 2026-12-15  
**Validator:** test-validator (Sonnet 4.5)  
**Scope:** tests/unit/test_splitter.py (14 functions), tests/unit/test_designer.py (3 new functions), 5 adapted tests, 1 extended test

## Verdict

**GAPS FOUND**

## Findings

| # | Severity | File:Line | Issue | Suggested Test |
|---|---|---|---|---|
| 1 | weak test | test_splitter.py:346 | SPL-03 lowest_cost test uses `all_splits` (part of code under test) for "independent" enumeration. While `all_splits` is separately tested, true independence requires a different algorithm. | Enumerate small cases manually (e.g., {A:2, B:1} → 4 partitions listed by hand) or use a different partition algorithm, then compare chosen split's cost to minimum. |
| 2 | gap | test_splitter.py:380-399 | SPL-05 split_to_avoid_surcharge doesn't verify: (a) one crate WOULD trigger surcharges, (b) split avoids them, (c) split was chosen because total cost is lower. Assertion `len >= 2 or oversize == 0` allows no-surcharge case. | Design single-crate separately and assert `cost.oversize > 0 or cost.overweight > 0`; design split separately and assert both are zero; assert split.total_cost < single.total_cost; assert split was chosen. |
| 3 | gap | test_splitter.py:401-413 | SPL-05 keep_one_when_split_costs_more assumes small parts keep one crate but doesn't prove splitting was evaluated and rejected (could be splitter never tried it). | Check `result.alternatives` includes at least one split with more crates and higher total_cost than the chosen single-crate, proving split was evaluated and rejected. |
| 4 | gap | test_splitter.py:447-476 | SPL-06 alternatives_when_not_chosen checks notes when single-crate is infeasible, but doesn't test the case where single-crate IS feasible but not chosen (should appear in alternatives with cost). | Use split_to_avoid_surcharge fixture (after fixing #2). Assert single-crate is in `result.alternatives` with its cost shown, proving SPL-06's "at least one alternative (the single-crate option)". |

## Coverage

**Measured with pytest --cov:**
- `splitter.py`: 189 statements, 7 missed, **96%**
- `designer.py`: 109 statements, 2 missed, **98%**

**Missed lines (9 total):**
- designer.py:132, 199 — defensive ValueError for empty keys; DesignError for no strong layout
- splitter.py:248, 250, 296 — defensive errors (empty order, invalid cap, no feasible split)
- splitter.py:300-303 — local search improvement path (integration-only)

All critical paths covered. Missed lines are defensive or integration branches.

## Q-26 Compliance

**✓ PASS** — One test function per code function:
- `test_splitter.py`: 14 test functions for 12 module functions + 2 `_Crates` methods
- `test_designer.py`: 3 new test functions for 3 new public functions (contents_label, design_crate, finish)
- Parametrized scenarios kept within single test functions (Q-26: "cases inside")

## Test Quality by Requirement

| Req | Test | Bug It Would Catch | Status |
|---|---|---|---|
| SPL-01 | test_instances, test__give_out, test_every_instance_placed_once | Off-by-one in instance numbering; lost part; wrong line_no assignment | OK |
| SPL-03 | test_all_splits, test__Crates_score, test_split[lowest_cost] | Wrong partition enumeration (Bell number check); wrong cost comparison (but see Finding #1) | weak |
| SPL-04 | test_signature, test_canonical, test_split[mixed_ids] | Rejecting mixed-ID crates; wrong signature sort | OK |
| SPL-05 | test_first_fit, test_split[split_to_avoid_surcharge], test_split[keep_one] | Wrong FFD order; but surcharge logic not fully proven (see Findings #2, #3) | gap |
| SPL-06 | test__option, test_split[alternatives_when_not_chosen] | Wrong SplitOption format; but feasible-not-chosen case missing (see Finding #4) | gap |
| SPL-07 | test_size, test__Crates_get, test_split[parts_per_package_cap] | Off-by-one in cap; not enforcing cap | OK |
| DES-16 | test__Crates_get, test_split[part_over_cap], test_design_crate[over_cap] | Wrong rule name; missing part_id; wrong error type | OK |
| DES-14 | test_design_is_deterministic (10 runs) | Non-deterministic hash/dict iteration | OK |

## Adapted Tests

All 5 adapted tests are meaningful and correct:
1. `test_boxes_fit_inside_and_do_not_overlap` — now checks 3D (z-axis) for multi-tier crates
2. `_baseline_m3` — handles mixed units per crate (each in its lowest orientation)
3. `test_views_label_every_box` — finds largest crate dynamically (split varies)
4. `test_every_instance_placed_once` — counts across all crates (not assuming one per ID)
5. `test_gross_cap_note` — asserts PROTOTYPE note is gone (M8 enforces cap now)

## Other Checks

- **No skips:** ✓
- **Req markers present:** ✓ (all 17 new + 3 updated tests have `@pytest.mark.req`)
- **Extended test (DES-14):** ✓ test_design_is_deterministic now runs 10 times for small order
- **Independent expected values:** Most tests use hand-built fixtures or stubs with known costs. Finding #1 notes one exception.

## Conclusion

The tests prove most M8 functionality but have **4 gaps** in SPL-03 (weak) and SPL-05/06 (missing proof that splits are chosen by cost and that alternatives are recorded). Coverage is excellent (96-98%). Q-26 compliance is perfect. The adapted tests correctly handle the new multi-ID, multi-tier behavior.

**Recommendation:** Re-run test-builder with the 4 findings, or Maxine may accept the gaps if the remaining validation (requirements-validator) passes.

---

## Re-run: 2026-12-15 (after test-builder fixes)

**Validator:** test-validator (Sonnet 4.5)  
**Checked:** Four specific fixes in `test_split` scenarios (test_splitter.py)

### Verdict

**GAPS FOUND** — 2 of 4 original gaps remain.

### Status of Original Findings

| # | Original Issue | Status | Detail |
|---|---|---|---|
| 1 | SPL-03 `lowest_cost` weak test | **REMAINS** | test_splitter.py:344-351: Stub cost is 100 per crate regardless of signature. Single-crate (100) always beats multi-crate (200/300). Test does NOT prove splitter chooses lowest-cost multi-crate when that's minimum. Would pass for "never split" splitter. |
| 2 | SPL-05 `split_to_avoid_surcharge` conditional proof | **REMAINS** | test_splitter.py:412-426: Single-crate surcharge check is conditional. If `single_crate_opt` is in alternatives (lines 423-426), test just passes without asserting surcharges. Only proven when NOT in alternatives. |
| 3 | SPL-05 `keep_one_when_split_costs_more` missing proof | **FIXED** | test_splitter.py:456-464: Now checks `result.alternatives` includes splits with more crates and higher costs. Proves splitting was evaluated and rejected. ✓ |
| 4 | SPL-06 `alternatives_when_not_chosen` missing case | **FIXED** | test_splitter.py:498-534: New scenario using split_to_avoid_surcharge fixture. Asserts single-crate is in alternatives (lines 520-525) with cost shown (lines 532-533) when feasible but not chosen. ✓ |

### Remaining Gaps (2)

**Gap 1 (test_splitter.py:344-351):** SPL-03 stub costs favor single-crate unconditionally. Every crate costs 100, so 1 crate (100) < 2 crates (200) < 3 crates (300). Minimum is always single-crate. Need a case where a 2-crate split is hand-computed minimum and chosen (e.g., crate costs vary by signature: `{"A":2,"B":1}` = 300, `{"A":2}` = 100, `{"B":1}` = 50, so split (100+50=150) < single (300)).

**Gap 2 (test_splitter.py:412-426):** SPL-05 surcharge proof is conditional. When single-crate option is in alternatives (line 414+), test doesn't assert it has surcharges (just `pass`, line 426). Need unconditional proof: design single-crate explicitly (even if in alternatives) and assert `cost.oversize > 0 or cost.overweight > 0`.

### Coverage & Compliance

**Coverage (pytest --cov, 45 tests, 8.66s):**
- splitter.py: 189 statements, 7 missed, **96%** (unchanged)
- designer.py: 109 statements, 6 missed, **94%** (was 98%, 2 missed)
  - **Regression:** Lines 176-178, 183 newly missed (original: only 132, 199)

**Q-26 compliance:** ✓ PASS — 14 test functions in test_splitter.py (unchanged)

**No skips:** ✓

### Recommendation

Re-run test-builder to fix Gaps 1-2, or consult Maxine if the coverage regression is acceptable (designer.py 94% vs 98%).

---

## Re-run 2: 2026-12-15 (third pass, final)

**Validator:** test-validator (Sonnet 4.5)  
**Scope:** Verify the 2 remaining gaps from Re-run 1 are closed

### Verdict

**PASS** — Both gaps are closed.

### Gap Resolution

| Gap | Original Issue | Status | Detail |
|---|---|---|---|
| 1 | SPL-03 `lowest_cost` weak test (lines 332-411) | **CLOSED** | Per-signature costs now make AA\|B (140) the hand-computed minimum vs AAB (300), AB\|A (210), A\|A\|B (160). Test asserts split() chooses AA\|B with 2 crates (lines 384-388). Also tests single-crate minimum case (lines 390-410). ✓ |
| 2 | SPL-05 `split_to_avoid_surcharge` conditional (lines 429-466) | **CLOSED** | Single-crate is now designed explicitly (lines 449-450) and surcharges are asserted unconditionally (lines 451-453), independent of alternatives. Also asserts chosen split has no surcharges (lines 456-458), split was chosen (line 461), and single-crate costs more (lines 464-466). ✓ |

### Coverage & Compliance

**Coverage (pytest --cov, 305 tests, 105s):**
- splitter.py: 189 statements, 7 missed, **96%** (unchanged)
- designer.py: 109 statements, 2 missed, **98%** (back to baseline, regression fixed)

**Q-26 compliance:** ✓ PASS — 14 test functions in test_splitter.py (unchanged)

**No skips:** ✓

### Conclusion

Both gaps are closed. The tests now fully prove SPL-03 (lowest-cost split chosen, including when multi-crate is minimum) and SPL-05 (surcharge avoidance proven unconditionally). Coverage is at baseline (96-98%). No regressions.
