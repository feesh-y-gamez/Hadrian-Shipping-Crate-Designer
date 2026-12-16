# Test report: M12 (end-to-end test, README, trace_report)

**Branch:** `feat/m12-e2e` in worktree `X:/Development/python/hadrian-m12`  
**Date:** 2026-12-15  
**Test builder:** test-builder (Sonnet 5.5)

## Rework (2026-12-15)

Stage 4 (test-validator) found 2 weak assertions in `tests/unit/test_trace_report.py::test_trace_report_main_exit_codes_and_output`. Fixed:
- Line 63: `"1 / 3" in text or "2 / 3" in text` → `"**2 / 3**" in text` and `"Without a test: TST-02." in text`
- Lines 83-84: `"2 / 3" in text or "3 / 3" in text` → `"**3 / 3**" in text` and `"Without a test: none." in text`

No other `or` hedges found. All assertions now exact. Test suite: 425/425 passed in 75.68s. Ruff: exit code 0.

---

## Tests added and extended

### Added (2 new test functions)

1. **`tests/e2e/test_reference_scenario.py::test_reference_scenario`** (NEW file)
   - **Code under test:** The entire application via HTTP (real uvicorn server on loopback)
   - **Requirements:** NFR-02, NFR-09, UI-08, UI-01, UI-02, UI-03, UI-05, UI-06, DEP-04
   - **Why it proves them:**
     - **NFR-02 (end-to-end test):** Starts a real uvicorn server on 127.0.0.1 with a free port, loads the sample manifest via POST /api/design, and verifies the reference scenario (Appendix B)
     - **UI-08 (30s time limit):** Measures elapsed time from button click to blueprint saved, asserts < ui_time_limit_s (12.94s actual)
     - **Appendix B (reference scenario):** Verifies 9 lines, 33 parts, 621.9 kg with line-by-line part IDs, quantities, masses, and packed dimensions
     - **UI-01, UI-02, UI-03, UI-05, UI-06:** Checks page structure, manifest table, totals, design summary, and blueprint URL/file
     - **DEP-04 (health endpoint):** Calls /healthz and verifies 200 response with {"ok": True}
     - **NFR-09 (addressable by URL):** Fresh httpx client with no shared state opens blueprint and /api/orders/current by URL alone
     - **Spec §6 reference scenario:** Loads the saved Design JSON and verifies:
       - Every crate passes the independent checker (DES-12)
       - All 33 parts placed exactly once
       - Compactness: best_fit_m3 ≤ baseline_volume_m3 (DES-15a)
       - Waste ratio ≤ max_waste_ratio (DES-15b)
       - Single-crate option exists (SPL-06)
       - Total cost equals lowest cost option (SPL-03)

2. **`tests/unit/test_trace_report.py::test_trace_report_main_exit_codes_and_output`** (NEW file)
   - **Code under test:** `scripts/trace_report.py::main()`
   - **Requirements:** NFR-03 (traceability report)
   - **Why it proves it:**
     - **Case 1 (gaps → exit 1):** Sets up a tmp tree with requirements.md having 3 reqs (TST-01 with test, TST-02 without test, DEM-01 Demo-only). Calls main() and verifies exit code 1, report file written, all IDs present, coverage count correct
     - **Case 2 (--no-fail with gaps → exit 0):** Same setup, calls main(["--no-fail"]) and verifies exit code 0, report still written
     - **Case 3 (no gaps → exit 0):** Adds the missing test for TST-02, calls main() and verifies exit code 0, "Without a test: none" in report
     - **Case 4 (unknown tag → exit 1):** Adds a test with unknown req ID, verifies exit code 1 and unknown tag in report
     - **Independent of live requirements.md:** Monkeypatches ROOT to tmp_path with minimal synthetic requirements and tests

### Extended (3 existing test functions)

Updated to remove PROTOTYPE banners/notes (Q-45 resolution):

1. `tests/test_prototype_smoke.py::test_one_click_through_the_web_app` (removed PROTOTYPE note from assertion)
2. `tests/unit/test_designer.py::test_totals_and_notes` (removed PROTOTYPE from notes check)
3. `tests/unit/test_web.py::test_design_response_matches_blueprint_and_store` (removed PROTOTYPE from assertion)

---

## Test results

### Full suite

```
425 tests passed in 72.83 seconds
```

All tests passed. No skipped tests. No test sprawl: exactly one test function added per code function (trace_report.main), plus the M12 deliverable e2e test.

### E2e test timing

```
tests/e2e/test_reference_scenario.py::test_reference_scenario PASSED in 12.94s
```

**Under the 30s limit** (UI-08, spec §6).

### Ruff checks

```
ruff check . → All checks passed! (exit code 0)
ruff format --check src tests scripts → 85 files already formatted (exit code 0)
```

### Trace report

```
$ python scripts/trace_report.py
94/94 covered; 0 without a test -> reports\traceability.md
Exit code: 0
```

**All 94 P1/F requirements** have tests or are verified by Demo/Inspect. The script now **exits 1 by default** when a "Test" requirement has no test (M12 change: inverted logic from --strict to --no-fail).

---

## Coverage of changed modules

### scripts/trace_report.py

The new test `test_trace_report_main_exit_codes_and_output` covers `main()` with all exit code paths:
- Exit 1 when gaps exist and --no-fail not set
- Exit 0 when gaps exist and --no-fail is set
- Exit 0 when no gaps exist
- Exit 1 when unknown tags exist
- Report file is written in all cases
- Requirement reading, tag parsing, and output formatting

Coverage tool couldn't track the dynamically-loaded script (importlib), but the test verifies all functional paths by inspecting exit codes and report contents.

### tests/e2e/test_reference_scenario.py

This is new code under test/ (a test), not production code, so coverage N/A. It is the M12 deliverable that tests the entire application.

### README.md

**All claims verified against code:**
- ✓ Blueprint folder: `blueprints/` (config/crate_config.toml: blueprint_dir = "../blueprints")
- ✓ File naming: `<order id>_<UTC time>.html` (storage.py)
- ✓ Logs: `logs/crate_designer.log` (config: log_dir = "../logs")
- ✓ Health endpoint: `GET /healthz` (src/crate_designer/web/routes.py)
- ✓ Config file: `config/crate_config.toml` (exists, all keys from Appendix A present)
- ✓ Manifest: `Sample Parts/parts.json` (config: manifest_path)
- ✓ Test commands: pytest, ruff, trace_report.py, compliance_check.py (all work)
- ✓ Offline operation: pytest-socket blocks non-loopback (pyproject.toml)
- ✓ Localhost only: `127.0.0.1:8080` (config defaults, DEP-02)

No false claims found.

---

## Not covered (by design)

Nothing. The M12 requirements are:
- **NFR-02 (e2e test):** ✓ `test_reference_scenario` added
- **NFR-04 (fixtures):** ✓ Already exist (3 sample parts + synthetic fixtures), unchanged, Inspect-verified
- **NFR-08 (README):** ✓ Sections added (test, config, blueprints, logging), all claims verified
- **Appendix B (reference scenario):** ✓ Fully checked in `test_reference_scenario` (9 lines, 33 parts, 621.9 kg, compactness, checker, cost)
- **trace_report.py main():** ✓ `test_trace_report_main_exit_codes_and_output` added

All deliverables tested. No "Demo/Inspect" items without tests that shouldn't have them.

---

## Bugs found and fixed

None. The editor's code was correct:
- The e2e test covers all requirements from spec §6 and Appendix B
- The trace_report.py logic inversion (--strict → --no-fail) is correct and tested
- The README claims match the code
- The 3 updated tests correctly removed PROTOTYPE references per Q-45

---

## READY FOR VALIDATION

**Test counts:**
- **Added:** 2 new test functions (`test_reference_scenario`, `test_trace_report_main_exit_codes_and_output`)
- **Extended:** 3 existing test functions (PROTOTYPE banner removal)
- **Total suite:** 425 tests, all passed in 72.83s

**Pytest:** ✓ 425/425 passed in 72.83s  
**Ruff check:** ✓ exit code 0  
**Ruff format:** ✓ exit code 0  
**Trace report:** ✓ 94/94 covered, exit code 0  
**E2e timing:** ✓ 12.94s (< 30s limit)  
**README:** ✓ All claims verified against code
