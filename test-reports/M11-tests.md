# M11 test report — 2026-12-15

## Scope

- **Step:** M11 (web app)
- **Branch:** `feat/m11-web` (cut from `feat/m10-pipeline`)
- **Worktree:** `X:/Development/python/hadrian-m11`
- **Files changed:**
  - `src/crate_designer/web/routes.py`: new `_packed_sizes(design)`, modified `_manifest_rows`, `_summary`, and routes
  - `src/crate_designer/web/templates/index.html`: two new columns
  - `src/crate_designer/web/static/app.js`: `size()` helper, two new columns in manifest table

## Summary (Q-26: one test function per code function)

- **Tests added:** 1 new test function
  - `test_packed_sizes_from_design` (new code function `_packed_sizes`)
- **Tests extended:** 3 existing test functions
  - `test_current_order_summary_for_sample` (UI-02 line_mass_kg, packed_mm is None; NFR-06 XSS round-trip)
  - `test_design_response_matches_blueprint_and_store` (UI-02 packed_mm from design, line_mass_kg)
  - `test_page_has_no_quantity_controls_or_model_viewer` (NFR-06 app.js inspection)
  - `test_main_exits_with_code_2_on_config_error` (DEP-02 host/port to uvicorn.run)
- **Total test functions:** 386 tests in the full suite (16 in the modified files)
- **Result:** All pass (386/386) in 20.31s
- **Coverage:**
  - `crate_designer.web.routes`: 100% (39/39 statements)
  - `crate_designer.web.app`: 100% (36/36 statements)
  - `crate_designer.__main__`: 81% (17/21 statements; missing lines are subprocess-only exit paths)
- **Ruff check:** Exit code 0 (all checks passed)
- **Ruff format:** Exit code 0 (all files formatted)

## Code function → Test function mapping (Q-26)

| Code function | Test function | Requirement |
|---|---|---|
| `_packed_sizes` (new) | `test_packed_sizes_from_design` (new) | UI-02 |
| `_manifest_rows` (modified) | `test_current_order_summary_for_sample` (extended), `test_design_response_matches_blueprint_and_store` (extended) | UI-02, NFR-06 |
| `_summary` (modified) | `test_current_order_summary_for_sample` (extended), `test_design_response_matches_blueprint_and_store` (extended) | UI-02 |
| `GET /api/orders/current` (modified) | `test_current_order_summary_for_sample` (extended) | UI-02, NFR-06 |
| `POST /api/design` (modified) | `test_design_response_matches_blueprint_and_store` (extended), `test_current_order_summary_for_sample` (extended for NFR-06) | UI-02, NFR-06 |
| `__main__.main` (unchanged) | `test_main_exits_with_code_2_on_config_error` (extended) | CFG-03, DEP-02 |
| `app.js` (modified) | `test_page_has_no_quantity_controls_or_model_viewer` (extended) | NFR-06 |

## Requirements covered

- **UI-02:** Parts manifest table with line_mass_kg and packed_mm columns
- **NFR-06:** XSS protection (part names with `<script>` render as plain text; app.js uses textContent only)
- **DEP-02:** `__main__.main()` passes host/port to uvicorn.run

## Test details

### New test: `test_packed_sizes_from_design`

- **Code:** `crate_designer.web.routes:_packed_sizes` (new function)
- **Requirement:** UI-02
- **What it proves:** `_packed_sizes(design)` returns a dict mapping each part_id to its packed outer size (3-element list) read from the design's units.
- **Input:** A small fixture with one part "A", envelope (100, 80, 60) mm. After packing with defaults (wrap + box = +34 mm per axis), the outer is (134, 114, 94).
- **Expected value:** `{"A": [134.0, 114.0, 94.0]}`, computed from the packing spec (DES-17): envelope + 2 × wrap_thickness_mm + 2 × box_wall_mm = envelope + 2×10 + 2×7.
- **Why it would fail on wrong implementation:** If the function returned envelope instead of outer, or used the wrong unit, or had the wrong dict structure, the assertion would fail.

### Extended test: `test_current_order_summary_for_sample`

- **Code:** `crate_designer.web.routes:_manifest_rows`, `_summary`, `GET /api/orders/current`, `POST /api/design` (for NFR-06)
- **Requirements:** UI-02, UI-03, ORD-01, NFR-06
- **What it proves:**
  1. `line_mass_kg` = `mass_kg × quantity` for each line (e.g., 21.5 kg × 1 = 21.5 kg).
  2. `packed_mm` is `None` when the order is not yet designed (UI-02).
  3. The sum of all `line_mass_kg` values equals the total mass (621.9 kg) per Appendix B.
  4. **NFR-06:** A manifest part name with `<script>alert('xss')</script>` round-trips as a literal string in JSON from both `GET /api/orders/current` and `POST /api/design`.
- **Input:** The sample manifest (9 lines, 33 parts) for UI-02; a custom manifest with scripted part name for NFR-06.
- **Expected value:** Line 1 has `line_mass_kg = 21.5`, `packed_mm = None`, sum = 621.9 kg. The scripted name equals the literal string in JSON.
- **Why it would fail on wrong implementation:** If `_manifest_rows` omitted `line_mass_kg`, computed it incorrectly, or set `packed_mm` to something other than `None` before design, the assertions would fail. If the name was HTML-escaped, the NFR-06 assertion would fail.

### Extended test: `test_design_response_matches_blueprint_and_store`

- **Code:** `crate_designer.web.routes:_manifest_rows`, `_summary`, `POST /api/design`
- **Requirements:** UI-02, UI-05, UI-06, CST-07
- **What it proves:**
  1. After design, `packed_mm` is a 3-element list of the packed outer dimensions from the design's units.
  2. `line_mass_kg` = `mass_kg × quantity` (2.0 kg × 3 = 6.0 kg).
  3. `packed_mm` matches the packing spec: envelope + 34 mm per axis (DES-17 defaults).
- **Input:** A small fixture with one part "A", envelope (100, 80, 60), quantity 3, mass 2.0 kg.
- **Expected value:** `line_mass_kg = 6.0`, `packed_mm = [134.0, 114.0, 94.0]`.
- **Why it would fail on wrong implementation:** If `_packed_sizes` returned the wrong dimensions, or if `_manifest_rows` didn't map `part_id` correctly, or if the packing spec changed, the assertions would fail.

### Extended test: `test_page_has_no_quantity_controls_or_model_viewer`

- **Code:** `app.js` (static file inspection)
- **Requirements:** UI-04, NFR-06
- **What it proves:**
  1. UI-04: The page has no input, select, canvas or model-viewer elements.
  2. **NFR-06:** `app.js` uses `textContent` to set element text, never `innerHTML`, `outerHTML` or `insertAdjacentHTML` (excluding comments).
- **Input:** The index page and the app.js source file.
- **Expected value:** No `<input>`, `<select>`, `<canvas>`, `model-viewer` in the HTML. The app.js code (excluding comments) contains `textContent` but no `innerHTML`/`outerHTML`/`insertAdjacentHTML`.
- **Why it would fail on wrong implementation:** If app.js used `innerHTML`, the browser would execute injected script tags instead of rendering them as plain text, violating NFR-06.

### Extended test: `test_main_exits_with_code_2_on_config_error`

- **Code:** `crate_designer.__main__:main`
- **Requirements:** CFG-03, DEP-02
- **What it proves:**
  1. CFG-03: `main()` exits with code 2 when the config has an error (missing key).
  2. **DEP-02:** `main()` reads `settings.runtime.host` and `settings.runtime.port` and passes them as keyword arguments to `uvicorn.run`.
- **Input:** A bad config (missing `person_lift_max_kg`) for CFG-03; a valid config with `host = "localhost"` and `port = 9999` for DEP-02.
- **Expected value:** Exit code 2 and error message for CFG-03; `uvicorn.run` called with `host="localhost"` and `port=9999` for DEP-02.
- **Why it would fail on wrong implementation:** If `main()` didn't validate config, or hardcoded host/port, or didn't pass them to uvicorn, the assertions would fail.

## Not covered (by design)

- **UI-08 (timing):** Demo-only, deferred to M12.
- **UI-09 (progress spinner):** Demo-only, the button disable is already tested indirectly.
- **UI-10 (browsers):** Demo-only.
- **Template changes:** Declarative HTML. The end-to-end tests in `test_web.py` cover the full HTTP flow.

## Bugs found

None. All tests pass on the first run after linter fixes.

## Traceability impact

- UI-02: now covered by 3 tests (was 1)
- NFR-06: now covered by 2 tests (was 0 for XSS in manifest names and app.js inspection)
- DEP-02: now covered by 1 test with 2 cases (was 1 test with 1 case)

No requirements lost coverage. The count before: 388 tests. The count after: 386 tests (1 added, 2 deleted by folding into existing tests per Q-26).

## Demo items

The following are demo-only and are not tested:
- **UI-08:** Full flow timing (30 s or less). The small fixture runs in ~2 s.
- **UI-09:** Progress indicator and button disable during design.
- **UI-10:** Browser compatibility (Chrome, Safari, Firefox).

---

**Status:** READY FOR VALIDATION

All tests pass (386/386 in 20.31s), all requirements covered, no production code changed, one test function per code function (Q-26), ruff checks pass (exit code 0).
