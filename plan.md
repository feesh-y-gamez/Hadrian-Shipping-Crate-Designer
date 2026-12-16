# Phase 1 — implementation plan

Derived from [spec.md](spec.md), which is derived from [requirements.md](requirements.md). Written in [Log #26](Planning_Build_LOG.md#entry-26).

**How to use it.** Build the milestones in order. Each one ends with `pytest` and `ruff` green, and goes through the **editor workflow** in CLAUDE.md (log #37). It's one branch and one PR per step: editor → `test-builder` → `test-validator` → `validate-intent-requirements-spec`. Any failure stops the work and goes to Maxine. Every test carries `@pytest.mark.req(...)` with the requirement IDs it proves, so `scripts/trace_report.py` can show coverage as we go (NFR-03). The **requirements validator** ticks the box (☑) when it finds the step compliant (Maxine, log #109); the PR is merged after that.

**Order of work.** The pipeline is built from the inside out: data types → intake → design → cost → checker → blueprint → storage → web. Each step can be tested on its own, with no server, before the next one needs it. The checker is built **after** the design code but from the requirements, not by reading `design/`, so it stays independent (DES-12).

---

## M0 — Project skeleton ☑ *(built in [Log #30](Phase_1_BUILD_LOG.md#entry-30); ☑ = built, merge pending)*

- `pyproject.toml` (Python ≥ 3.10; FastAPI, Uvicorn, Jinja2, Pydantic v2, trimesh, numpy, tomli; dev: pytest, httpx, pytest-socket, ruff). Use a venv and pip.
- The `src/crate_designer/` package tree from spec §5, with empty modules.
- `tests/conftest.py`: the `req` marker, network blocked by pytest-socket, and settings/store fixtures.
- `tests/test_architecture.py`: the import rules from spec §2.2 (fails if `checker/` imports `design/`, etc.).
- `scripts/trace_report.py`: requirement ID → tests matrix. It reports gaps; in M12 it is switched to fail on gaps.
- `.gitignore`: `blueprints/`, `logs/`, `.venv/`, `reports/`.

**Done when:** `pip install -e .[dev]` works on Windows, `pytest` runs (architecture test passes), `ruff check` is clean.
**Requirements:** NFR-01, NFR-03, DEP-03 (no network).

## P0 — Rough end-to-end prototype ☑ *(built in [Log #32](Phase_1_BUILD_LOG.md#entry-32); Maxine chose "prototype first" in log #31)*

A thin version of every stage, joined up behind the one-button page, so the whole flow can be seen early. The milestones below now **replace each rough piece with the real one** instead of building from nothing.

| Stage | Prototype shortcut | Replaced in |
|---|---|---|
| Config | all Appendix A keys load and validate; no tests per key yet | M1 |
| Data model | M1 adds every spec §3 type. Still prototype until the milestone that fills it: ~~the cut list is `CutPiece` (no positions) and `members[]`, `fasteners[]`, `restraints[]` are empty (M4)~~ M4: positioned members, the cut list grouped from them, fasteners, restraints, strength checks; ~~`foam_blocks[]` is empty, foam is an estimate (M5)~~ M5: labelled foam blocks; `alternatives[]` is empty (M8). Every placement is tier 0 (M3). | M1 (types), M3, M4, M5, M8 |
| Intake | ~~real parts.json + GLB check; no bad-input fixtures yet~~ M2: schema version, strict types, messages naming part and field, sorted + axis GLB check; fixtures in `tests/fixtures/` from `scripts/make_fixtures.py` | M2 (done) |
| Packing | ~~one tier, a regular grid with the smallest crate surface~~ M3: tiers on intermediate decks, MaxRects per tier over candidate floor widths, the baseline always a candidate, at most `max_waste_ratio` waste beyond padding (DES-15b), the cheapest crate kept (spec §4.3); crates that would be on end are lengthened with end foam (log #53, Q-18). ~~Still prototype: **one crate per part ID**~~ M8 (done): cost-based splitter with candidates (a)–(e), exhaustive search, local search, alternatives recorded | M3 (done), M8 (done) |
| Weight cap | ~~`max_crate_gross_kg` is loaded and validated (0 = no cap), but a **positive cap is not enforced** yet; the blueprint's PROTOTYPE notes say so (Q-19, log #53)~~ M8 (done): DES-16 enforced | M8 (done) |
| Structure | ~~fixed member choices, blocking round the group, no strength check~~ M4: positioned catalog members (sheets and boards cut to stock size), bearers under every unit, blocking round every heavy unit, hold-downs, the fastener schedule, the six-direction restraint table (foam named `foam` until M5), simple-beam strength checks with stronger item or extra member, else DES-10 | M4 (done) |
| Foam | ~~an estimated volume and block count, no cut list~~ M5: grid decomposition, greedy merge, cut sizes, F1…Fn foam cut list on the blueprint, restraint table names the blocks | M5 (done) |
| Cost | ~~the full formula, not yet checked against a hand calculation~~ M6: every line per crate and in total on the blueprint and the page, shown lines add up to the shown total (CST-07); hand calculation in the M6 tests | M6 (done) |
| Checker | ~~not wired in~~ M7: re-checks phase 1 rules (DES-01…09, 17, 18), stops run before render/store if any fail | M7 (done) |
| Blueprint | views, packing list, cut list, steps, cost, assumed values; marked PROTOTYPE | M9 |
| Storage, web | ~~working; no logging file, minimal error tests~~ M10: JSON-lines logging (run_start, steps with duration_ms, run_end/run_failed), checker wired into pipeline, storage interface (local and in-memory); M11: web routes, error handling | M10 (done), M11 |

Run it: `.venv/Scripts/python -m crate_designer`, then open http://127.0.0.1:8080. Sample result: 3 crates, ≈ 1,114 kg gross, ≈ $6,104 at placeholder prices. After the compliance fixes (log #36): ≈ 978 kg, ≈ $5,812.

## M1 — Configuration and data model ☑ *(validated in run 7, 2026-12-14)*

- `config/crate_config.toml` with every key from requirements Appendix A and the spec §4.1 extras, including `[packaging]` and `lumber_catalog`.
- `config.py`: load and validate (pydantic), `CRATE_CONFIG` override, paths relative to the config file, `config_hash`, `assumed_values()`.
- `units.py`, `errors.py`, `model/order.py`, `model/design.py` (all types in spec §3, frozen).

**Done when:** a bad key or value stops start-up with `config error: <key>: <reason>`; the hash is stable.
**Requirements:** CFG-01…06, DEP-05.

## M2 — Order intake and geometry ☑ *(validated in run 8, 2026-12-15)*

- `scripts/make_fixtures.py`: synthetic GLBs and manifests (long, heavy, tiny, cube, wrong scale, missing list, bad fields, `../` path, `<script>` name).
- `intake/manifest_file.py`: parts.json → `Order`; validation errors name the part and field; path confinement; order lines; stable `order_id`.
- `intake/geometry.py`: GLB → envelope in mm, checked against `dimensions_mm`.

**Done when:** the sample manifest loads as **9 lines, 33 parts, 621.9 kg**, and every bad fixture fails with a clear error.
**Requirements:** ORD-01…09, NFR-07 (clear errors).

## M3 — Packaging and packing one crate ☑ *(validated in run 9, 2026-12-15)*

- `design/packaging.py`: part → `PackedUnit` (envelope + 34 mm per axis); parts over 30 kg are rejected.
- `design/orient.py`: the 6 axis-aligned orientations.
- `design/packer.py`: tiers, MaxRects in 2D, candidate floor widths, the baseline layout always included, interior = extent + 25 mm of foam room.

**Done when:** each sample part's packed size is correct; no overlaps; the chosen layout is never larger than the baseline; the same input gives the same layout.
**Requirements:** DES-03, DES-04, DES-05, DES-06 (tiers), DES-15, DES-17.

## M4 — Crate structure, strength and weight ☑ *(validated in run 10, 2026-12-15)*

- `design/structure.py`: skids or runners and handholds, floor deck and bearers, walls, ends, lid, intermediate decks, **wooden blocking and hold-downs for units over 15 kg** (Q-11, Q-13), fasteners.
- `design/strength.py`: the simple beam rule; stronger member or extra member on failure; infeasible otherwise.
- Gross weight: lumber + fasteners + packaging.

**Done when:** a heavy crate gets fork openings and a light one gets handholds; every member comes from the catalog; the sample brackets and shafts get blocking.
**Requirements:** DES-01, DES-02, DES-06, DES-07 (blocking part), DES-08, DES-09, DES-10, DES-11.

## M5 — Foam fill ☑ *(validated in run 11, 2026-12-15)*

- `design/foam.py`: grid decomposition of the empty space, greedy merge into blocks, rounding to 5 mm + 3 mm oversize, labels F1…Fn, volume and mass.

**Done when:** every unit face has a gap of ≤ 3 mm to a unit, member or foam block; same input gives the same blocks.
**Requirements:** DES-07 (gaps), DES-18.

## M6 — Cost ☑ *(validated in run 12, 2026-12-15)*

- `cost/calculator.py`: material, fastener allowance, labor, freight (dimensional weight), packaging, oversize and overweight surcharges, all in `Decimal`.

**Done when:** a hand-computed single-part crate matches to the cent.
**Requirements:** CST-01…09, CST-10, CST-11.

## M7 — Independent checker ☑ *(validated in run 13, 2026-12-15)*

- `checker/geometry.py` and `checker/rules.py`: every rule in spec §4.5, re-implemented from the requirements, with its own voxel grid for foam gaps.
- One hand-built bad design per rule, each caught with its rule ID.

**Done when:** all M3–M5 designs pass, and every negative design fails with the right rule; the architecture test still shows no `design/` import.
**Requirements:** DES-12 (and re-checks of DES-01…09, DES-17, DES-18). The checker's re-checks of strength (DES-10) and weight (DES-11) move to phase 2 (Maxine, monitor log #133).

## M8 — Splitting the order and the full design ☑ *(validated in run 14, 2026-12-15)*

- `design/splitter.py`: candidate splits (a)–(e), exhaustive search for ≤ 8 parts, lowest total cost wins with fixed tie-breaks, alternatives recorded.
- `design/designer.py`: `design_order(order, settings) → Design`.

**Done when:** every part is in exactly one crate; the chosen split costs no more than one crate; designing the sample 10 times gives identical JSON; a part over the hard limits fails with the rule named.
**Requirements:** SPL-01…06, DES-13, DES-14, DES-16.

## M9 — Blueprint ☑

- `blueprint/renderer.py`, `svg_views.py`, `templates/blueprint.html.j2`: header, summary, split rationale, per-crate pages (views, cut list, **packing list**, **foam cut list**, fasteners, securing table, lifting, assembly steps), costs, wood spec (ISPM-15), assumed values.

**Done when:** the file is self-contained (no external links), labels in the views match the cut lists, and it prints on Letter and A4 (manual check, Q-5).
**Requirements:** BLP-01…12, SPL-06 (shown), CST-07, CST-09.

## M10 — Storage, pipeline and logging ☑ *(validated in run 16, 2026-12-15)*

- `storage/local.py` and `memory.py`: timestamped names, never overwrite, safe file names only.
- `pipeline.py`: intake → design → check → render → store; nothing is published if the check fails.
- `logging_setup.py`: JSON lines with a step and duration for each stage.

**Done when:** a run from code (no server) writes a blueprint and its `.design.json`; a failing check writes nothing.
**Requirements:** BLP-13, BLP-14, NFR-05.

## M11 — Web app ☑ *(validated in run 17, 2026-12-15)*

- `web/app.py`, `routes.py`, `index.html.j2`, `static/app.js`, `app.css`: the one-button page, progress indicator, manifest table, totals, crate summary, cost, blueprint link, error panel; `/healthz`; errors as 422 with the rule or field.
- `__main__.py`: `python -m crate_designer` on `127.0.0.1:8080`.

**Done when:** one click on the sample order shows the results and opens the blueprint; a restart still finds the last blueprint; manifest text can't inject markup.
**Requirements:** UI-01…10, DEP-01, DEP-02, DEP-04, DEP-06, NFR-06, NFR-07.

## M12 — End-to-end test, README and demo ☑ *(validated in run 18, 2026-12-15)*

- `tests/e2e/test_reference_scenario.py`: real server on loopback + the sample manifest (requirements Appendix B), under the 30 s time limit.
- `README.md`: setup, start, test, config, where blueprints go.
- `trace_report.py` now fails on any P1 or F requirement without a test.
- Demo to Maxine; record feedback as new questions.

**Done when:** `pytest` is green, the traceability report has no gaps, and Maxine has seen a real blueprint.
**Requirements:** NFR-02, NFR-04, NFR-08, Appendix B.

---

## Notes

- **Placeholders.** All prices, strength ratings and packaging rates are placeholders (Q-3, Q-12). They are in the config file, so real values need no code change.
- **Open questions that don't block the build:** Q-2…Q-8 keep their defaults. Q-5 (PDF print test) is decided before M9 is closed.
- **Risk to watch:** packer and foam run time on the 33-part sample (M3, M5). If it gets near the 30 s limit, cut down the candidate layouts first.
- **Not in phase 1:** see [phase-2-intent-considerations.md](phase-2-intent-considerations.md) and requirements §11 and §13.
