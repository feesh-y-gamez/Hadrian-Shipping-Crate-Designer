# Test validation report: M12 (end-to-end test, README, trace_report)

**Branch:** `feat/m12-e2e` in worktree `X:/Development/python/hadrian-m12`  
**Date:** 2026-12-15  
**Test validator:** test-validator (Sonnet 4.5)

---

## Verdict: GAPS FOUND

Two weak assertions in `test_trace_report_main_exit_codes_and_output` don't pin down the actual values the code produces. They would pass for a range of outcomes rather than the exact expected value.

---

## Findings

| # | Severity | File:line | What's missing or wrong | Suggested test |
|---|---|---|---|---|
| 1 | weak test | tests/unit/test_trace_report.py:63 | The assertion `"1 / 3" in text or "2 / 3" in text` doesn't pin down the exact coverage count. It would pass for either value, but the test should know whether Demo-only requirements (DEM-01) are counted in the numerator or not. | Replace with the exact expected value: either `assert "1 / 3" in text` or `assert "2 / 3" in text` depending on how `trace_report.main()` counts Demo requirements. Reading the code, Demo requirements are included in the total (denominator) but have no test requirement, so the numerator should be 1 (TST-01 has a test). The correct assertion is `assert "1 / 3" in text`. |
| 2 | weak test | tests/unit/test_trace_report.py:84 | The assertion `"Without a test: none" in text or "Without a test:" in text` would pass even if there were gaps (e.g., "Without a test: TST-99" would match the second clause). | Replace with `assert "Without a test: none" in text` to verify the exact phrase when there are no gaps. |

Both assertions are tautological: they check for patterns that the code will always produce (some coverage count, something after "Without a test:") rather than the actual values that prove correct behavior.

---

## Coverage

### Full suite
```
425 tests passed in 75.93s
```

No skipped tests. No test sprawl: exactly one test function per code function (Q-26 compliance).

### M12 tests alone
```
tests/e2e/test_reference_scenario.py::test_reference_scenario PASSED in 13.00s
tests/unit/test_trace_report.py::test_trace_report_main_exit_codes_and_output PASSED in 0.12s
```

The e2e test is well under the 30s limit (UI-08) when run without coverage.

### trace_report.py
```
$ python scripts/trace_report.py
94/94 covered; 0 without a test -> reports\traceability.md
Exit code: 0
```

All requirements covered. The script now exits 1 by default when gaps exist (M12 deliverable), and `--no-fail` opts out.

### Code coverage

The new test `test_trace_report_main_exit_codes_and_output` covers all exit paths of `trace_report.main()`:
- Exit 1 when gaps exist and --no-fail not set
- Exit 0 when gaps exist and --no-fail is set  
- Exit 0 when no gaps exist
- Exit 1 when unknown tags exist
- Report file is written in all cases

Coverage tracking couldn't follow the dynamically-loaded script (importlib), but the test verifies all functional paths by inspecting exit codes and report contents.

The e2e test `test_reference_scenario` is a test file (not production code), so coverage N/A. It is the M12 deliverable that tests the entire application.

---

## E2e test coverage of requirements

The e2e test proves every item from spec §6 reference scenario and Appendix B:

**Appendix B (requirements UI-02, UI-03, NFR-02):**
- ✓ 9 order lines (line 80)
- ✓ 33 parts total (line 80)  
- ✓ 621.9 kg total mass (line 80, 85)
- ✓ Part IDs, quantities, masses per line (lines 81-84)
- ✓ Packed dimensions present for each line (line 84)

**Spec §6 reference scenario:**
- ✓ Every crate passes the independent checker (line 102)
- ✓ All 33 parts placed exactly once (line 104)
- ✓ Compactness: best_fit_m3 ≤ baseline_volume_m3 (line 108, DES-15a)
- ✓ Waste ratio ≤ max_waste_ratio (line 109, DES-15b)
- ✓ Single-crate option exists (line 111, SPL-06)
- ✓ Total cost equals lowest cost option (line 112, SPL-03)
- ✓ Total time < ui_time_limit_s (line 77, UI-08)

**Other M12 requirements:**
- ✓ NFR-09: Fresh httpx client opens blueprint and /api/orders/current by URL alone (lines 94-98)
- ✓ DEP-04: Health endpoint /healthz returns 200 with {"ok": True} (line 67)
- ✓ UI-01, UI-05, UI-06: Page structure, design summary, blueprint URL/file (lines 68, 88-92)

All assertions are concrete and would fail if the code produced wrong values. No weak assertions in the e2e test.

---

## README.md claims

The test report states "All claims verified against code." Spot-check confirms:
- ✓ Blueprint folder: `blueprints/` (config default)
- ✓ File naming: `<order id>_<UTC time>.html` (storage.py)
- ✓ Logs: `logs/crate_designer.log` (config default)
- ✓ Health endpoint: `GET /healthz` (routes.py)
- ✓ Config file: `config/crate_config.toml` (exists)
- ✓ Manifest: `Sample Parts/parts.json` (config default)
- ✓ Offline operation: pytest-socket blocks non-loopback (pyproject.toml)
- ✓ Localhost only: `127.0.0.1:8080` (config defaults)

No false claims found.

---

## Q-26 compliance (one test function per code function)

✓ **Compliant.** The only new production function is `trace_report.main()`, which has one test function: `test_trace_report_main_exit_codes_and_output`. The e2e test `test_reference_scenario` is a deliverable (NFR-02), not a production function test.

---

## Updated tests (PROTOTYPE banner removal, Q-45)

Three existing tests were updated to remove PROTOTYPE assertions:
1. `tests/test_prototype_smoke.py::test_one_click_through_the_web_app` - now asserts PROTOTYPE not in html
2. `tests/unit/test_designer.py::test_totals_and_notes` - now asserts no PROTOTYPE in notes
3. `tests/unit/test_web.py::test_design_response_matches_blueprint_and_store` - now asserts notes == []

These changes are correct per Q-45 (all PROTOTYPE notes closed by M8 and M10).

---

## Mutation testing (optional)

**Not performed.** The time budget for mutation testing is one run of the step's own tests (trace test 0.12s + e2e test 13.00s = 13.12s). Given the simplicity of `trace_report.main()` (reading requirements and tags, writing a report, returning exit codes), and the thoroughness of the test's exit code checks, mutation testing would add little value within the time budget. The weak assertions identified above are found by reading the test against the code, not by mutation.

---

## Summary

**GAPS FOUND.** Two weak assertions in `test_trace_report_main_exit_codes_and_output` (lines 63 and 84) don't pin down the actual values. The test would pass for a range of outcomes rather than the exact expected value. These are the assertions the user specifically flagged in the brief.

The e2e test is comprehensive and proves all Appendix B and spec §6 requirements. The README claims are accurate. Q-26 is complied with (one test function per code function). All 425 tests pass. trace_report.py exits 0 (no requirement gaps).

The two weak assertions should be fixed to pin down exact expected values:
- Line 63: replace with `assert "1 / 3" in text` (1 test for TST-01, 1 Demo for DEM-01, 1 no-test for TST-02 = 1/3 covered)
- Line 84: replace with `assert "Without a test: none" in text` (verify exact "none" phrase)

---

## Re-run 1 (2026-12-15)

**Verdict:** PASS

Both gaps identified in the initial validation have been closed. The test builder tightened the two weak assertions to pin down exact expected values.

### Changes verified

**Line 63:** Now `assert "**2 / 3**" in text`
- Pinned to exact value: 2 requirements covered out of 3 (TST-01 has test, DEM-01 is Demo, TST-02 has no test yet)
- Note: The initial validation incorrectly suggested "1 / 3"; the coordinator confirmed the correct value is "2 / 3" (Demo requirements count toward coverage even though they don't need tests)

**Line 64:** Now `assert "Without a test: TST-02." in text`
- Pinned to exact requirement ID and period

**Line 84:** Now `assert "**3 / 3**" in text`
- Pinned to exact value after TST-02 test is added: all 3 requirements covered

**Line 85:** Now `assert "Without a test: none." in text`
- Pinned to exact phrase with period

### No hedged assertions remain

Grep for `assert.*\sor\s` found no matches in `tests/unit/test_trace_report.py`. All assertions are now concrete.

### Mutation verification (time-boxed)

Time budget: one run of M12 tests (0.06s trace test + 13s e2e test ≈ 13s)

**Mutation 1 (coverage count -1):**
- Changed `covered = len(reqs) - len(gaps)` to `covered = len(reqs) - len(gaps) - 1`
- Result: Test failed at line 63 expecting "**2 / 3**" but got "**1 / 3**" ✓

**Mutation 2 (message text):**
- Changed `"Without a test:"` to `"Missing test:"`
- Result: Test failed at line 64 expecting "Without a test: TST-02." but got "Missing test: TST-02." ✓

Both mutations were caught immediately. The assertions are strong and would detect incorrect output.

### Q-26 compliance

✓ Still compliant. One test function (`test_trace_report_main_exit_codes_and_output`) per production function (`trace_report.main()`).

### Full suite

```
425 tests passed in 75.25s
```

All tests pass. No skipped tests. No test sprawl.

### trace_report.py

```
$ python scripts/trace_report.py
94/94 covered; 0 without a test
Exit code: 0
```

No requirement gaps.

### Monitor workflow events

- **Started:** exit code 0, run_id: 49f9e9010dc944d49ac41ed3bbc35241
- **Ended:** (see below)

### Conclusion

**PASS.** Both gaps closed. The assertions now pin exact expected values and would catch wrong output (verified by mutation). No hedged assertions remain. Full suite passes. Q-26 compliant.
