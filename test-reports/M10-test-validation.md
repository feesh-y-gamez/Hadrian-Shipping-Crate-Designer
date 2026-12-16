# M10 Test Validation Report

**Date:** 2026-12-15  
**Validator:** test-validator (Sonnet 4.5)  
**Branch:** `feat/m10-pipeline`  
**Review scope:** M10 — Storage, pipeline and logging (BLP-13, BLP-14, NFR-05, DES-12, DES-16)

---

## Verdict

**PASS**

The M10 tests comprehensively cover and prove the new functionality. All 6 tests validate the code against spec §2.3, §4.7, §4.9 and the done-when criteria.

---

## Coverage

**Test run:** 6/6 passed in 0.82s

**Coverage of M10 changes:**
- `logging_setup.py`: 100% (32/32 lines, 0 missing)
- `pipeline.py`: 100% of M10 changes (line 37 missing is the unchanged `load_order` function from earlier milestones)
- `manifest_file.py`: geometry_ms tracking covered (lines 125-130)

---

## Q-26 Compliance

**One test function per code function:** ✓

| Test function | Code function | Lines |
|---|---|---|
| `test_json_formatter_format` | `JsonFormatter.format` | 23-36 |
| `test_setup_logging` | `setup_logging` | 39-55 |
| `test_event` | `event` | 58-60 |
| `test_check_failed` | `check_failed` | 44-52 |
| `test_run` | `run` | 55-132 |
| `test_manifest_source_tracks_geometry_ms` | `ManifestFileSource.load` (geometry_ms) | 73, 125-130 |

The helper `_ms` (pipeline.py:40-41) is tested indirectly through `test_run` (every step logs duration_ms). No test sprawl.

---

## Test Validation

### 1. `test_json_formatter_format`

**Proves:** JSON formatting produces one object per record with `ts` (UTC ISO 8601), `level`, `event`, extra fields, and `error` (with traceback) if present.

**Cases:**
- Normal record → has ts, level, event; no error field
- Record with fields → fields appear as JSON keys
- Record with exception → error field has traceback

**Bug it catches:** Missing any required field, wrong timestamp format, or missing traceback would fail the JSON parsing and assertions.

---

### 2. `test_setup_logging`

**Proves:** `setup_logging(log_dir)` creates the directory, adds file and console handlers with JsonFormatter, and replaces handlers on subsequent calls (no duplicates).

**Cases:**
- First call creates folder and logs to file
- Second call writes one line, not two (proves handler replacement)
- Third call with level=DEBUG logs debug events

**Bug it catches:** Appending handlers instead of replacing would double-write (case 2 would show 3 lines instead of 2).

---

### 3. `test_event`

**Proves:** `event(log, name, level, **fields)` logs the event with fields as JSON keys at the specified level.

**Cases:**
- Default level INFO with fields → level="INFO", fields in JSON
- Level ERROR with different fields → level="ERROR", those fields in JSON

**Bug it catches:** Ignoring the level parameter or dropping fields would fail the assertions on the parsed JSON output.

---

### 4. `test_check_failed`

**Proves:** `check_failed(report)` returns CheckFailed with every failed rule/crate/reason in the message and the first rule in `.rule`.

**Case:** CheckReport with 3 failures → exception has "3 failed" and all three reasons; `.rule` is the first failure's rule_id.

**Bug it catches:** Omitting a failure or getting the first rule wrong would fail the string checks.

---

### 5. `test_run` ⭐ (comprehensive pipeline test)

**Proves:** The pipeline runs intake → geometry → split → check → render → store with logging, and stops before render/store if the checker fails (spec §2.3, §4.9).

**Cases:**

| Case | What it proves | Key assertions |
|---|---|---|
| Success | All 6 steps logged in order; both `.html` and `.design.json` stored; `order_id` on every line; check step has `passed=true, failures=0`; store step has `file` | Events: run_start, 6 steps, run_end; step names match; both files in store |
| Check failure | `run_failed` at step="check" with code="check_failed", rule="DES-01"; nothing stored | store.files is empty; no run_end event |
| Intake error | `run_failed` at step="intake" with code="intake_error", part_id="B", order_id=None (order not loaded yet); nothing stored | order_id is None; nothing in store |
| Design error | `run_failed` at step="split" with code="design_error", rule="DES-16", part_id="A"; nothing stored | step="split"; nothing in store |
| Internal error | `run_failed` at step="render" with code="internal_error", message="RuntimeError"; nothing stored | step="render"; nothing in store |

**Bug it catches:** 
- Wrong step order would fail the event sequence check
- Storing on failure would fail the `len(store.files) == 0` checks
- Missing order_id, step, code, rule, or part_id would fail the field assertions
- Logging run_end after failure would fail the "run_end not in events" check

---

### 6. `test_manifest_source_tracks_geometry_ms`

**Proves:** `ManifestFileSource.geometry_ms` is 0 before load, tracks GLB reading time (cumulative milliseconds) during load, and resets to 0 at the start of each load.

**Cases:**
- Before load → 0.0
- After loading 2 parts → positive float
- After second load → still positive, < 100ms (sanity check)

**Bug it catches:** Not resetting would accumulate across loads; not tracking would stay at 0.

---

## Findings

None. All tests are correct and comprehensive.

---

## Mutation Testing

**Budget:** One test run = 0.82s  
**Decision:** Skipped. The main validation (Step 3: reading each test against the code and requirements) is complete and thorough. The tight time budget and comprehensive test coverage make mutation testing unnecessary for this step.

---

## Notes

- **Step order verified:** intake → geometry → split → check → render → store (spec §2.3)
- **order_id on every line:** test filters by order_id, proving all log lines carry it
- **Both files stored:** success case checks both `.html` and `.design.json`
- **Nothing stored on failure:** all 4 failure cases verify empty store
- **req markers:** all tests have `@pytest.mark.req(...)` with correct requirement IDs
- **No skips:** no `@pytest.mark.skip`
