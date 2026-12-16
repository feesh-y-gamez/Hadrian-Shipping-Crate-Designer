# Shipping Crate Designer — Technical Specification

Derived from `requirements.md`, which is derived from `intent.md`. Requirement IDs (e.g. `DES-03`) refer to `requirements.md`.
Scope: **Phase 1** in full, plus the **F** (future-readiness) hooks. Phase 2 (MUL) is sketched only so that nothing blocks it.

Context: a Python web server running on a developer laptop, used by **one user** (the shipping manager) through a browser.

---

## 1. Technology choices

| Concern | Choice | Why |
|---|---|---|
| Language | **Python ≥ 3.10** (developer laptop currently has 3.10.11) | Matches the installed interpreter. No extra tooling needed. |
| Environment / install | `venv` + `pip install -e ".[dev]"`, defined in `pyproject.toml` | DEP-01: one-time setup, one start command, any OS. |
| Web framework | **FastAPI** + **Uvicorn** | Small, typed, built-in test client. Sync handlers run in a thread pool, which is plenty for one user. |
| Templates | **Jinja2** (autoescaping on) | Page and blueprint HTML. Autoescape covers NFR-06. |
| Data models and validation | **Pydantic v2** | Config validation with key names in errors (CFG-03). Manifest validation (ORD-03). JSON serialization of the design (BLP-16). |
| Config format | **TOML**, read with `tomllib` (3.11+) or the `tomli` backport (3.10) | Readable, typed, supports comments next to each placeholder. |
| GLB geometry | **trimesh** (+ **numpy**) | Loads GLB scenes, applies node transforms, gives exact bounds (ORD-05). No rendering needed. |
| Money | stdlib `decimal.Decimal` | CST-08: exact arithmetic. |
| Logging | stdlib `logging` with a small JSON-lines formatter | NFR-05. No extra dependency. |
| Front end | One HTML page + ~150 lines of plain JavaScript (`fetch`) + one CSS file. **No build step, no JS framework, no 3D library.** | A2, UI-04. |
| Blueprint views | **Inline SVG** generated in Python | Self-contained file (A6), prints crisply, no images to bundle. |

**Dev / test dependencies:** `pytest`, `httpx` (FastAPI `TestClient`), `pytest-socket` (DEP-03, NFR-01 no network), `pytest-cov`, `ruff`.
**Optional:** `weasyprint` for the print-layout test (BLP-01). See open item O-3.

Runtime dependency list (complete): `fastapi`, `uvicorn`, `jinja2`, `pydantic`, `trimesh`, `numpy`, `tomli; python_version<"3.11"`.

---

## 2. Architecture

### 2.1 Component view

```
 Browser (one page, plain JS)
      │  HTTP (localhost)
      ▼
 web/  ── FastAPI app: routes, error mapping, static files
      │
      ▼
 pipeline.py  ── orchestrates one run, logs each step with timings
      │
      ├─► intake/      OrderSource ──► Order (internal model)          ORD-*
      │     ├ manifest_file.py   parts.json loader + validation + path confinement
      │     └ geometry.py        GLB → envelope (bounds in mm)
      │
      ├─► design/      Order ──► Design (crates, placements, members)  DES-*, SPL-*
      │     ├ orient.py   90° orientations
      │     ├ packer.py   places parts in one crate
      │     ├ structure.py builds the crate (skids/base, floor, walls, lid, blocking)
      │     ├ strength.py  simple load rules
      │     └ splitter.py  chooses the split by total cost
      │
      ├─► cost/        Design (one crate) ──► itemized Decimal cost      CST-*
      │
      ├─► checker/     Design ──► pass/fail per rule DES-01..09, 17, 18  DES-12
      │                (independent: must NOT import design/)
      │
      ├─► blueprint/   Design + Order + Config ──► HTML document          BLP-*
      │
      └─► storage/     BlueprintStore interface                         BLP-13..15
            ├ local.py    writes to blueprint_dir
            └ memory.py   in-memory (tests, BLP-15)

 config.py    loads + validates the single TOML file, computes its hash    CFG-*
 model/       shared pydantic data types (Order, Part, Design, Cost …)
```

### 2.2 Dependency rules (enforced by a test)

- `model/` imports nothing from the app. Everything else may import `model/` and `config.py`.
- `checker/` imports **only** `model/` and `config.py`. In particular it never imports `design/` or `cost/` (DES-12 independence). `tests/test_architecture.py` walks the imports with `ast` and fails on any violation.
- `design/` does not import `intake/`, `blueprint/`, `storage/` or `web/`. It only sees an `Order` (ORD-10).
- `blueprint/` renders from the `Design` data only (BLP-16). It and `web/` may call the cost component's display helpers (`cost.calculator.display_lines`, `total_of`): formatting and summing of the stored costs only, never a recalculation (CST-07, CST-10; M6).
- `web/` is the only package that knows about HTTP.

### 2.3 Run flow (one click)

`POST /api/design` →

1. `config` is already loaded at startup (fail fast, CFG-03).
2. `intake.ManifestFileSource(config.manifest_path).load()` → `Order`, with each part's envelope taken from its GLB.
3. `design.design_order(order, config)` → `Design`. The splitter calls the packer, structure builder and cost component for each candidate split.
4. `checker.check(design, config)` → `CheckReport`. Any failure stops the run. No blueprint is written (DES-12, DES-16).
5. `blueprint.render(design, order, config_info)` → HTML string.
6. `store.save(order_id, html, design_json)` → `BlueprintRef(filename, folder, url)`.
7. Response JSON: manifest rows, totals, crate summary, cost totals, blueprint link and location (UI-02, UI-03, UI-05, UI-06).

The whole call is synchronous. The page disables the button and shows a progress indicator until it returns (UI-09). Target time is under `ui_time_limit_s` (UI-08).

**Statelessness (A4, DEP-06):** nothing is kept between requests. The page asks `GET /api/orders/current` on load. That re-reads the manifest, computes the stable order ID and asks the store for the latest blueprint, so a restart loses nothing.

---

## 3. Data model (`model/`)

All types are pydantic models with `frozen=True`. Lengths are in **mm (float)**, masses in **kg (float)** and money in **Decimal**.

```text
Envelope        l, w, h  (mm)        # axis-aligned box from GLB bounds
PackedUnit      part_id, envelope, box_inside (l,w,h), outer (l,w,h), wrap_area_m2, box_area_m2,
                part_mass_kg, packaging_mass_kg, mass_kg (= part + packaging)   DES-17
Part            id, name, material, density_kg_m3?, mass_kg, dimensions_mm, model_path, envelope
OrderLine       line_no, part_id, quantity
Order           order_id, po_number, customer, manifest_name, parts{id→Part}, lines[], assumed_fields[]
  .total_parts / .total_mass_kg

Orientation     perm: index into (l,w,h) for each of (x,y,z); rotation label R0|Z90|X90|Y90|Y90Z90|X90Z90   DES-05
Placement       part_id, instance_no, line_no, orientation, size (oriented x,y,z), x, y, z (min corner of the PACKED UNIT,
                mm, crate-interior coords), tier (0 = bottom), blocked (wooden blocking, DES-07)
FoamBlock       label ("F1"…), l, w, h (cut size incl. oversize), box (x0,y0,z0,x1,y1,z1), volume_m3   DES-18
Member          label (e.g. "S1", "D1", "W2", "B7"), role (skid|runner|floor_deck|floor_bearer|wall_panel|wall_cleat|
                end_panel|lid|lid_cleat|support|blocking|hold_down|handhold), catalog_item, length_mm,
                box (x0,y0,z0,x1,y1,z1 in crate-interior coords: interior min corner = 0,0,0)   M4
StrengthCheck   member (label), role, catalog_item, rule (load share in words), span_mm, load_kg, capacity_kg,
                ok (= load ≤ capacity)   DES-10, M4
Fastener        type (nail|screw), size, count, where
Restraint       part_id, instance_no, direction (+x|-x|+y|-y|+z|-z), by (member, foam or unit label)   DES-07
Lift            kind (forklift|handholds), details   DES-08, DES-09
CrateDesign     crate_no, contents (display text), interior (l,w,h), outer (l,w,h), placements[], units[] (one per
                placement), members[], foam_blocks[], fasteners[], restraints[] (Restraint rows: a list, so the
                design JSON has plain keys), lift (Lift), lumber_volume_m3, lumber_mass_kg, fastener_mass_kg,
                packaging_mass_kg, parts_mass_kg, gross_kg, cost (CrateCost),
                baseline_volume_m3 (DES-15a limit, for the check and the blueprint; log #37)
                waste_ratio (DES-15b, waste beyond padding before lengthening; log #67)
                lengthened_mm (DES-05b/Q-18: end-foam length added so the crate is not on end; log #53)
                strength_checks[] (StrengthCheck, M4); cut_list[] (CutPiece: label(s), role, catalog_item, length,
                width, thickness, qty) = identical members grouped, so it always matches members[] (BLP-06, M4)
                foam_blocks[] (FoamBlock, M5) and foam_volume_m3 = the total cut volume of the blocks (DES-18,
                BLP-06); a restraint held by foam names the foam block (M5)
CrateCost       material, fastener_allowance, labor, packaging, freight, oversize, overweight, total   (Decimal)
SplitOption     description, crate_count, total_cost, total_gross_kg
Design          order_id, config_hash, crates[], costs[] (one per crate, from CrateDesign.cost), chosen_split,
                alternatives[] (≥ single-crate; empty until M8), notes[] (the PROTOTYPE notes)  SPL-06
```

`Design` is the blueprint renderer's only input and is written beside the blueprint as JSON (BLP-16).

---

## 4. Components

### 4.1 Configuration (`config.py`) — CFG-01..06

- File: `config/crate_config.toml`. The path can be overridden by the `CRATE_CONFIG` environment variable (CFG-02).
- A pydantic `Settings` model with positive and range constraints. On error, startup prints `config error: <dotted.key>: <reason>` and exits non-zero (CFG-03).
- Relative paths in config resolve against the **config file's folder**, not the current working directory (DEP-05).
- `config_hash` = first 12 hex characters of SHA-256 of the raw file bytes (CFG-05).
- `Settings.assumed_values()` returns the flat list of key, value and unit that the blueprint prints (CFG-05, CST-09): every section but `runtime` (deployment settings), plus every `lumber_catalog` value. The unit is read from the key's name.
- Every key is required; the code has no default values (CFG-01). A missing key fails like a wrong one (CFG-03).
- Keys: everything in requirements Appendix A, plus:

| Key | Default | Used by |
|---|---|---|
| `log_dir` | `./logs` | NFR-05 |
| `ui_time_limit_s` | `30` | UI-08 |
| `geometry_tolerance_mm` | `1.0` | ORD-05 |
| `lateral_load_factor_g` | `0.5` | DES-10 (restraint/wall loads) |
| `fastener_mass_kg_per_crate_m2` | `0.15` | DES-11 |
| `exhaustive_split_max_parts` | `8` | SPL-03 |
| `[packaging]` group (wrap, box, foam keys) | see requirements Appendix A | DES-17, DES-18, CST-11 |
| `[structure]` group: which catalog item each member uses (`skid_item`, `runner_item`, `deck_item`, `bearer_item`, `panel_item`, `cleat_item`, `handhold_item`, `blocking_item`, `hold_down_item`), `skid_count` (≥ 3), `bearers_per_row` (bearers under each unit), `cleat_spacing_mm`, `min_cleat_length_mm`, `handhold_length_mm`, `skid_support_span_mm` (DES-10, Q-28). (The P0 foam block estimate keys `foam_blocks_per_unit` and `foam_blocks_per_crate` were removed in M5.) | see §7 | DES-01, DES-06…10, CFG-01 (added log #36) |
| `[fasteners]` group: `nail_size`, `screw_size`, `nail_spacing_mm`, `lid_screw_spacing_mm`, `screws_per_blocking`, `screws_per_hold_down`, `screws_per_handhold` | see §7 | DES-02, BLP-07 (M4) |
| `lumber_catalog[]` | items below | DES-01, DES-10 |

Example catalog entry (actual, not nominal, dimensions):

```toml
[[lumber_catalog]]
id = "2x4"            # SPF, heat-treated, ISPM-15
kind = "board"        # board | sheet
thickness_mm = 38
width_mm = 89
max_length_mm = 4880
density_kg_m3 = 450
allowable_udl_kg_per_m_at_1m = 180   # placeholder strength rating, see DES-10
```

Initial catalog: `1x4`, `1x6`, `2x4`, `2x6`, `4x4`, `4x6`, and `ply12` / `ply18` (1220 × 2440 mm sheets). All strength values are placeholders (requirements Appendix C, Q3).

### 4.2 Order intake (`intake/`) — ORD-01..10

- `OrderSource` protocol: `load() -> Order`. Phase 1 implementation: `ManifestFileSource(path, settings)`. A test builds an `Order` directly in code (ORD-10).
- Validation uses a pydantic `ManifestModel` that mirrors `parts.json`. Errors become `IntakeError(code, message, part_id, field)` (ORD-03, NFR-07).
- Path confinement: `(manifest_dir / model).resolve()` must be inside `manifest_dir.resolve()`. Otherwise `IntakeError("model_path_outside_manifest")` (ORD-04).
- `geometry.envelope(glb_path)`: `trimesh.load(path, force="scene")`, then `scene.bounds` (node transforms applied) in metres × 1000. It is compared with `dimensions_mm` per axis within `geometry_tolerance_mm` (ORD-05). The manifest's axis order is matched by sorting both triples **and** checking the unsorted order. A mismatch in either is an error naming the part.
- Lines: one per value in `suggested_quantities`, otherwise one line of `default_quantity_if_missing` (ORD-06). `line_no` follows manifest order.
- `order_id` = `ORD-` + first 10 hex characters of SHA-256 over (canonical manifest JSON + `po_number` + `customer`) (ORD-08).
- `mass_kg` is used as supplied and never recomputed (ORD-09).

### 4.3 Crate design (`design/`) — DES-01..16

All iteration is over **sorted** inputs (part ID, then line, then instance), and ties are broken by fixed keys. There is no randomness and no reliance on set or dict ordering (DES-14).

**Orientation (`orient.py`).** There are 6 axis-aligned permutations of the envelope (DES-05). The packer prefers orientations with the lowest height (stable, low centre of gravity), but may use any of the 6.

**Packaging (`packaging.py`), DES-17.** Each part instance becomes a `PackedUnit`: box inside = envelope + 2 × `wrap_thickness_mm`, outer = inside + 2 × `box_wall_mm` (+34 mm per axis with the defaults). It also gets the wrap area (inside-box surface × `wrap_layers`), box area, and mass. A part over `box_max_part_kg` raises `DesignError(part, "DES-17")`.

**Packer (`packer.py`), one crate, given a list of packed units:**

1. Each **packed unit** is packed as-is. Units may touch (DES-04), because the protection is inside the box.
2. Parts may not rest on parts (DES-06). Height is therefore built as **tiers**: tier 1 sits on floor bearers. Each higher tier sits on bearers on a plywood **intermediate deck** carried by cleats on the walls.
3. Each tier is packed in 2D with a deterministic **MaxRects (best-short-side-fit)** packer. The packer tries every allowed orientation per item (DES-05: never the longest side vertical; layouts whose crate is lower than it is long are preferred), sorts items by footprint area (descending), then by ID, and runs inside a target floor rectangle.
4. Candidate layouts: 1..N tiers × a small set of floor widths. The widths come from item dimensions, such as the longest item, sums of the widest items and √ of the total area. **The baseline layout** from DES-15a (one row along the longest axis, each box in its lowest-height orientation; log #47) is always one of the candidates, and **any candidate larger than the baseline is rejected**, so the chosen layout is never larger than the baseline. Boxes heavier than `foam_only_max_kg` are spaced apart by the blocking thickness so that blocking fits on all four sides (DES-07); the baseline uses the same spacing, so the comparison is like for like (log #36, see Q-15). **Any candidate whose waste beyond padding** (empty box slots × box volume ÷ interior volume, DES-15b) **exceeds `max_waste_ratio` is rejected** (Q-22, log #67). The baseline has no empty slots, so a candidate always remains. The waste is measured before any DES-05(b) lengthening and stored as `CrateDesign.waste_ratio`.
5. Each candidate is scored by the **crate cost** from the cost component (compactness ≈ cost because freight dominates). Ties go to smaller interior volume, then to the fixed candidate order.
6. Output: interior dimensions = packed extent + `foam_min_wall_mm` to the walls and the lid (DES-04); plus `Placement`s.

**Foam fill (`foam.py`), DES-18, deterministic:**

1. Collect every x, y and z boundary inside the interior: the interior box, each packed unit, and each member inside the interior (bearers, blocking, hold-downs, deck).
2. These boundaries cut the interior into a grid of cells. Mark each cell **empty** if no unit or member occupies it.
3. Merge the empty cells greedily into maximal rectangular blocks, extending along x, then y, then z, scanning in a fixed order. This gives the fewest reasonable blocks with no randomness.
4. For each block, round each side up to `foam_cut_increment_mm` and add `foam_oversize_mm`. A block thinner than `foam_min_block_mm` is dropped only if every neighbouring unit face still meets `max_free_gap_mm` (DES-07).
5. Label the blocks F1…Fn in scan order, and total their volume and mass (`foam_density_kg_m3`).

Details (M5): the scan starts each block at the lowest free cell in (z, y, x) order. A thin block is "droppable" when, for every unit face it touches, its thickness across that face is at most `max_free_gap_mm` (so the face still meets DES-07 once it is gone); a thin block that touches no unit face is droppable. A block's volume is its **cut** volume (sides rounded up plus the oversize): that is the foam bought, so the cost (CST-11), the weight (DES-11) and the foam cut list (BLP-06) all use it. While the structure is still being strengthened (DES-10), the foam mass is taken from the free volume; the blocks are cut once the structure passes, and the strength checks are re-run with the real foam mass. The restraint table names, for a direction held by foam, the touching foam block with the largest contact area. Packing labour counts `foam_minutes_per_block` per block (CST-11).

**Structure (`structure.py`)** turns an interior box and its placements into labeled, positioned `Member`s built from catalog items only (DES-01). Coordinates: the interior's min corner is (0, 0, 0), x along the length, y across, z up; the floor deck is below z = 0, the walls outside 0..L and 0..W, the lid above H. **Sheets** are cut into the fewest pieces no larger than the catalog sheet (`width_mm` × `max_length_mm`, either way round), and **boards** longer than `max_length_mm` into equal pieces (DES-01). The cut list is the members grouped by role, item and size (BLP-06).

- **Base.** If the finished crate's gross weight is over `person_lift_max_kg`, the base gets `skid_count` (≥ 3) **skids** of `skid_item`, stood on edge so the opening height is the item's width (≥ `fork_opening_min_height_mm`). Skid spacing gives clear openings ≥ `fork_opening_min_width_mm`, and forks enter from both long sides or both ends (DES-08): the skids run along the length when that gives the required openings, otherwise across the width. The forklift-or-handholds choice is made on the **finished crate's gross weight** (the light version is built first and kept only if it stays at or under the limit). Otherwise the base gets two low runners (laid flat) plus a **handhold** cleat on the outside of each end (DES-09); the handholds are counted in the outer length.
- **Floor.** A plywood deck over the whole outer footprint. **Bearers** (`bearer_item`, laid flat) run along x under every unit, `bearers_per_row` per unit (fewer if the unit is narrower), on the deck of the unit's tier (DES-06).
- **Upper tiers.** Each tier above the first stands on an intermediate deck (`deck_item`, role `support`) laid on the tallest unit of the tier below and carried by two `support` cleats on the side walls.
- **Walls, ends and lid.** Plywood panels; the side panels overlap the ends. Each panel has two cleats along its long side and verticals at most `cleat_spacing_mm` apart, all outside. The lid covers the walls and has its own cleats on top.
- **Restraint (DES-07).** Every face of every packed unit touches structure, foam or another unit (gap ≤ `max_free_gap_mm`).
  - **−Z:** its bearers (DES-06).
  - **±X and ±Y:** foam blocks or neighbouring units. Units heavier than `foam_only_max_kg` also get **wooden blocking** (`blocking_item` on edge) on all four sides, screwed to the deck; a piece two units share is made once.
  - **+Z:** top foam, held down by the lid; for a lower tier, the intermediate deck. Heavy units in the top tier also get **hold-downs** (`hold_down_item`, laid flat inside the `foam_min_wall_mm` foam room, wall to wall), pressing through the top foam, never directly on the cardboard (Q-27).
  - The restraint table names the member, foam block or unit for each direction. A hold-down counts for +Z through the top foam. Until M5 a direction held only by foam says `foam`.
- **Fasteners.** Only `fastener_types` from config (nails, screws); a joint whose preferred type is not allowed uses the first allowed type. Rules (DES-02, BLP-07): nails every `nail_spacing_mm` (both ends counted) along every skid or runner (deck to base), bearer, wall cleat and lid cleat, and twice along each deck-support cleat (to the wall, and the deck onto it); nails along the bottom edge of the walls; screws every `lid_screw_spacing_mm` round the lid; `screws_per_blocking` per blocking piece, `screws_per_hold_down` per hold-down, `screws_per_handhold` per handhold.
- Build, then check (DES-05b lengthening first, then strength). If a strength check fails, the structure is rebuilt with the next stronger catalog item that still fits, or else an extra member (see Strength). If neither fits, the crate is infeasible (`DesignError`, rule DES-10): the designer skips that layout, and if no layout is feasible the part fails with DES-10, so the splitter (M8) can avoid it.
- Weight: member volume × catalog density + fasteners + packaging (boxes, wrap, foam) → `gross_kg` (DES-11).

**Strength (`strength.py`), simple and explainable rules (DES-10):**

- A beam member's capacity is `allowable_udl_kg_per_m_at_1m × (1 m / span)²` per metre, so over its span it carries `udl₁ × 1000 / span_mm` kg in total. The catalog rates boards on edge and sheets flat over the full sheet width; a board laid flat, or pushed across its thickness, is scaled by thickness ÷ width, and a sheet strip by strip ÷ sheet width (bending modulus; physics, not business values).
- Load shares:
  - **Floor deck:** spans between the centres of neighbouring skids or runners; each span carries the bottom-tier units over it, each shared by the length of its footprint in the span (the bearers' help is ignored).
  - **Bearers:** each unit's mass shared equally by the bearers under it, over the shorter of the bearer's length and the deck's longest span (upper tiers: the interior width).
  - **Intermediate decks:** the tier's units, across the interior width between the wall cleats.
  - **Skids and runners:** the gross weight shared equally, over `skid_support_span_mm` capped at the skid's length: the crate lifted, or set down on two supports (Q-28).
  - **Wall and end panels:** the contents × `lateral_load_factor_g`, spread over the panel; each bay spans between two vertical cleats.
  - **Blocking:** the heavier neighbouring unit × `lateral_load_factor_g`, over its length.
  - **Hold-downs:** each heavy top unit × `lateral_load_factor_g`, shared by the hold-downs across it, wall to wall.
- On a failure, in this order: the next stronger catalog item of the same kind that still fits (deck and panels: any sheet; skids: a board at least the opening height wide; bearers and blocking: the same thickness, so the layout is unchanged; hold-downs: no thicker than the foam room); else one more member (skids or runners while the openings stay wide enough; bearers per unit while they fit under the unit; vertical cleats while the bays stay wider than two cleats; hold-downs per unit while they fit). The intermediate deck's thickness sets the tier height, so it is not changed (Q-29).
- Each check is stored as a `StrengthCheck` (member, load, capacity, span, rule) so the checker and blueprint can show it.

**Splitter (`splitter.py`), SPL-01..07:**

- Candidate splits:
  - (a) all parts in one crate;
  - (b) one crate per part ID;
  - (c) one crate per order line;
  - (d) first-fit-decreasing (by mass, then volume) into crates capped to stay **at or under** each surcharge limit, and separately under the person-lift limit;
  - (e) a bounded local search that moves or swaps one instance between crates while total cost falls.
- If the order has ≤ `exhaustive_split_max_parts` parts, **all** multiset partitions are evaluated (this makes SPL-03 testable exactly).
- Each candidate's total cost is the sum of its crate costs. The lowest total wins; ties go to fewer crates, then lower total weight, then the fixed candidate order (SPL-03).
- Mixing part IDs and lines in one crate is always allowed (SPL-04).
- The chosen split plus the single-crate option, and any other evaluated candidates, are recorded with costs in `Design.alternatives` (SPL-06).
- `parts_per_package: int | None` is a parameter that defaults to `None` and is ignored when absent (SPL-07).
- Hard-limit failures, such as a single part over `max_crate_gross_kg`, raise `DesignError(part_id, rule)` (DES-16).

### 4.4 Cost (`cost/`) — CST-01..10

A pure function `cost_crate(crate: CrateDesign, settings) -> CrateCost`, all in `Decimal`:

- Material = Σ face area of every cut-list piece in square feet (boards: length × width; sheets: length × width) × `material_cost_per_sqft`.
- Fastener allowance = `fastener_allowance_pct`/100 × material.
- Labor = `labor_minutes_per_piece` × pieces ÷ 60 × `labor_rate_per_hour`.
- Freight = max(gross lb, outer in³ ÷ `dim_weight_divisor`) × `freight_rate_per_lb`.
- Packaging (CST-11) = boxes (area × `box_cost_per_m2` + `box_cost_per_box`) + wrap (area × layers × `wrap_cost_per_m2`) + foam (volume × `foam_cost_per_m3`) + packing labor (`pack_minutes_per_part` per part + `foam_minutes_per_block` per block).
- Oversize if longest outer dimension (ft) **>** `oversize_length_ft`. Overweight if gross lb **>** `overweight_lb` (CST-06).
- Unit constants (mm→in, kg→lb, mm²→ft²) are physical constants in `units.py`, not business values.
- Values are rounded with `ROUND_HALF_UP` to 0.01 only when formatted (CST-08).
- **Display (CST-07, M6).** `total_of(costs)` is the exact line-by-line order total. `display_lines(cost)` gives each line rounded to the cent, then moves at most one cent on the lines that rounding moved furthest (ties in line order) so the shown lines add up to the shown total (Q-30). The blueprint shows every line per crate, and an order table with one column per crate plus the total; the page shows the same table. Each column adds up to its total; across a row the crate amounts may differ from the total by a cent.

### 4.5 Checker (`checker/`) — DES-12

`check(design, settings) -> CheckReport{passed, results[(rule_id, crate_no, ok, reason)]}`. It **re-implements** each rule from the raw design data, with its own geometry helpers and its own beam formula:

| Rule | What the checker does |
|---|---|
| DES-01 | every member's `catalog_item` exists in the catalog |
| DES-02 | every fastener type is in the allowed set |
| DES-03 | each oriented envelope lies within the interior box |
| DES-04 | foam thickness from each packed unit to the walls and lid ≥ `foam_min_wall_mm`; units may touch each other |
| DES-05 | each orientation is one of the 24 axis-aligned rotations |
| DES-06 | the area under each packed unit's base is covered by support members, never by another unit or foam |
| DES-07 | free gap at every face of every unit ≤ `max_free_gap_mm` (contact with structure, foam or unit); blocking on units over `foam_only_max_kg` |
| DES-08/09 | fork opening sizes on two opposite sides when heavy; handholds when light |
| DES-10 | *phase 2 (Maxine, monitor log #133):* recomputes load vs capacity per member |
| DES-11 | *phase 2 (Maxine, monitor log #133):* recomputes gross weight, including packaging, within 0.1 kg |
| DES-17 | packed size = envelope + 2·wrap + 2·wall per axis; one part per box; mass ≤ `box_max_part_kg` |
| DES-18 | recomputes the free space with its own voxel grid (`checker_grid_mm`, default 5) and finds no unit face with a gap above `max_free_gap_mm`; every foam block is listed |

The pipeline refuses to publish if any result fails. The failures are shown on the page with the rule ID and reason.

### 4.6 Blueprint (`blueprint/`) — BLP-01..16

- `render(design, order, config_info) -> str`, using one Jinja2 template `blueprint.html.j2`. CSS is inline, SVG is inline, and there are **no external links, scripts or fonts**. The file is self-contained (A6, DEP-03).
- Sections:
  1. Header: order ID, P.O., customer, manifest, timestamp, config hash (BLP-02).
  2. Order summary and parts per crate (BLP-11).
  3. Split rationale with the alternatives' costs (SPL-06).
  4. Per crate, starting on a new page:
     - dimensions in metric and imperial, and gross weight (BLP-03);
     - **plan, front and side SVG views** with dimension lines, member labels and part envelopes as dashed outlines (BLP-04);
     - cut list, **packing list** (per part: packed size, box size and grade, wrap area) and **foam cut list** (F-labels, sizes, positions) (BLP-05);
     - fastener schedule (BLP-07);
     - securing table (part × direction → member) and lifting instructions (BLP-09);
     - numbered assembly steps generated from the build order: wrap and box each part → base → floor → bearers/blocking → load packed units → foam blocks (by label) → walls → top foam → hold-downs → lid (BLP-08). The walls go up before the hold-downs, because the hold-downs are screwed to the side walls and press through the top foam (§4.3, Q-27). In a crate with more than one tier, the walls go up before the second tier, because each intermediate deck rests on cleats on the side walls; each upper tier then repeats support cleats and deck → bearers/blocking → load (Maxine, Q-43, log #155).
  5. Cost breakdown per crate and in total (CST-07).
  6. Wood specification with ISPM-15 marking (BLP-12).
  7. Assumed values table (CFG-05, CST-09).
- Print: `@page { margin: 12mm }` with no fixed size. The content width is capped at 186 mm and the SVGs scale to the width. `break-inside: avoid` keeps tables and views whole, so the same file fits US Letter and A4 (BLP-01).
- `svg_views.py` draws orthographic projections of the member and placement boxes. Labels use the same `Member.label` that the cut list uses, so the label sets match (BLP-05 test).

### 4.7 Storage (`storage/`) — BLP-13..15

```python
class BlueprintStore(Protocol):
    def save(self, order_id: str, html: str, design_json: str) -> BlueprintRef: ...
    def latest(self, order_id: str) -> BlueprintRef | None: ...
    def open(self, filename: str) -> bytes: ...
    def writable(self) -> bool: ...          # for /healthz
```

- `LocalFolderStore(blueprint_dir)` creates the folder on first use. It writes `<order-id>_<UTC yyyymmddTHHMMSSfffZ>.html` and a sidecar `.design.json`. It writes to a temp file and then renames, and never overwrites: on a name collision it appends `-2`, `-3`, … (BLP-14).
- `open()` accepts only names matching `^ORD-[0-9a-f]{10}_[0-9TZ]+(-\d+)?\.html$`, so path traversal is impossible (NFR-06).
- `InMemoryStore` is used in tests (BLP-15).

### 4.8 Web (`web/`) — UI-01..10, DEP-02/04

| Route | Purpose |
|---|---|
| `GET /` | the single page (UI-01) |
| `GET /api/orders/current` | the manifest summary and latest blueprint ref, if any (page load, DEP-06) |
| `POST /api/design` | runs the pipeline; returns the manifest, totals, crate summary, costs and blueprint ref (ORD-02) |
| `GET /blueprints/{filename}` | serves a stored blueprint (UI-06) |
| `GET /healthz` | 200 if the config is loaded and the store is writable, otherwise 503 with a reason (DEP-04) |
| *(P2)* `GET /orders`, `GET /orders/{id}`, `POST /api/orders/{id}/design`, `POST /api/orders/batch` | MUL-01..09; stable URLs (NFR-09) |

- Errors: domain exceptions (`IntakeError`, `DesignError`, `CheckFailed`) become HTTP 422 with `{code, message, part_id?, field?, rule?}`. Any other exception becomes 500 with a generic message, and the trace goes to the log only, never to the page (UI-07).
- `index.html` (static HTML, no template values): the button, a progress indicator, the manifest table, a totals strip, a crate summary table, a cost total, the blueprint link with its saved path, and an error panel. The JS writes text with `textContent` only, never `innerHTML`, so manifest text cannot inject markup (NFR-06).
- Start command: `python -m crate_designer`. It reads config and binds `host:port`, default `127.0.0.1:8080` (DEP-01, DEP-02).

### 4.9 Logging — NFR-05

JSON lines go to `log_dir/crate_designer.log` and to the console. Each run logs `run_start`, then one `step` per pipeline stage (`intake`, `geometry`, `split`, `check`, `render`, `store`) with `duration_ms`, then `run_end` or `run_failed`. Every line carries `order_id`.

---

## 5. File manifest

```
Hadrian-Shipping-Crate-Designer/
├─ pyproject.toml                 # deps, entry point, pytest + ruff config
├─ README.md                      # setup, start, test, config, blueprint location (NFR-08)
├─ Dockerfile                     # F: DEP-07
├─ config/
│  └─ crate_config.toml           # the single configuration file (CFG-01, Appendix A)
├─ Sample Parts/                  # existing sample manifest + GLBs (unchanged)
├─ src/crate_designer/
│  ├─ __init__.py
│  ├─ __main__.py                 # `python -m crate_designer` → uvicorn
│  ├─ config.py                   # Settings, load/validate, hash, assumed_values
│  ├─ units.py                    # physical unit conversions only
│  ├─ errors.py                   # IntakeError, DesignError, CheckFailed
│  ├─ pipeline.py                 # one run: intake → design → check → render → store
│  ├─ logging_setup.py            # JSON-lines logging
│  ├─ model/
│  │  ├─ order.py                 # Envelope, Part, OrderLine, Order
│  │  └─ design.py                # Orientation, Placement, Member, Fastener, CrateDesign, CrateCost, Design
│  ├─ intake/
│  │  ├─ base.py                  # OrderSource protocol
│  │  ├─ manifest_file.py         # parts.json → Order
│  │  └─ geometry.py              # GLB → Envelope (trimesh)
│  ├─ design/
│  │  ├─ packaging.py             # part → PackedUnit (wrap + box), DES-17
│  │  ├─ foam.py                  # void decomposition → FoamBlocks, DES-18
│  │  ├─ orient.py
│  │  ├─ packer.py
│  │  ├─ structure.py
│  │  ├─ strength.py
│  │  ├─ splitter.py
│  │  └─ designer.py              # design_order(order, settings) → Design
│  ├─ cost/
│  │  └─ calculator.py            # cost_crate
│  ├─ checker/
│  │  ├─ geometry.py              # checker's own box math (independent)
│  │  └─ rules.py                 # check(design, settings) → CheckReport
│  ├─ blueprint/
│  │  ├─ renderer.py
│  │  ├─ svg_views.py
│  │  └─ templates/blueprint.html.j2
│  ├─ storage/
│  │  ├─ base.py                  # BlueprintStore, BlueprintRef
│  │  ├─ local.py
│  │  └─ memory.py
│  └─ web/
│     ├─ app.py                   # create_app(settings, store)
│     ├─ routes.py
│     ├─ templates/index.html      # static page: it has no server-side values (log #36)
│     └─ static/{app.js, app.css}
├─ scripts/
│  ├─ make_fixtures.py            # generates synthetic GLBs + manifests with trimesh
│  └─ trace_report.py             # requirement ID → tests matrix (NFR-03)
├─ tests/
│  ├─ conftest.py                 # settings/store fixtures, network disabled
│  ├─ fixtures/                   # synthetic parts: long, heavy, tiny, cube, wrong-scale, no-list, bad fields, ../ path, <script> name
│  ├─ unit/                       # test_config, test_intake, test_geometry, test_packer, test_structure,
│  │                              # test_strength, test_splitter, test_cost, test_checker, test_blueprint, test_storage
│  ├─ test_architecture.py        # import rules (§2.2)
│  └─ e2e/test_reference_scenario.py   # real HTTP server + sample manifest (NFR-02, Appendix B)
├─ blueprints/                    # output (git-ignored)
└─ logs/                          # output (git-ignored)
```

---

## 6. Testing strategy

- **One command:** `pytest` (NFR-01). `pytest-socket` blocks all non-loopback sockets for the whole suite (DEP-03).
- **Traceability:** each test is tagged `@pytest.mark.req("DES-04", ...)`. `scripts/trace_report.py` parses `requirements.md` for IDs tagged P1/F and fails if any has no test. It writes `reports/traceability.md` (NFR-03). Demo- and Inspect-only requirements are listed with their method instead of a test.
- **Reference scenario (Appendix B):** 9 lines, 33 parts, 621.9 kg. Every crate passes the checker. Compactness ≤ baseline and waste beyond padding ≤ `max_waste_ratio`. Total cost is ≤ the single-crate option. Total time < `ui_time_limit_s`.
- **Determinism:** design the sample 10 times and compare the `Design` JSON byte for byte, excluding the timestamp (DES-14).
- **Checker negatives:** one hand-built bad design per rule the checker runs in phase 1: DES-01..09, DES-17, DES-18 (DES-12; DES-10 and DES-11 re-checks are phase 2).
- **Restart test:** run, rebuild the app with the same store folder, then `GET /api/orders/current` still returns the blueprint (DEP-06).

---

## 7. Configuration file sketch (`config/crate_config.toml`)

```toml
# All values are ASSUMED PLACEHOLDERS until Hadrian's shipper confirms them.
[runtime]
host = "127.0.0.1"
port = 8080
manifest_path = "../Sample Parts/parts.json"   # relative to this file
blueprint_dir = "../blueprints"
log_dir = "../logs"
orders_dir = "../orders"                        # P2
ui_time_limit_s = 30

[order]
po_number = "PO-ASSUMED-001"
customer = "Assumed customer"
default_quantity_if_missing = 1

[cost]
currency = "USD"
material_cost_per_sqft = "6.00"     # strings → Decimal
fastener_allowance_pct = "5"
labor_rate_per_hour = "45.00"
labor_minutes_per_piece = "6"
freight_rate_per_lb = "0.45"
dim_weight_divisor = 139            # in³ per lb
oversize_length_ft = 6
oversize_surcharge = "150.00"
overweight_lb = 200
overweight_surcharge = "200.00"

[design]
checker_grid_mm = 5                 # checker's own voxel size (DES-18)
person_lift_max_kg = 23
fork_opening_min_height_mm = 100
fork_opening_min_width_mm = 200
max_crate_gross_kg = 0              # 0 = no cap
max_waste_ratio = 0.15              # DES-15(b): waste beyond the required padding (Q-22)
geometry_tolerance_mm = 1.0
lateral_load_factor_g = 0.5
fastener_mass_kg_per_crate_m2 = 0.15
exhaustive_split_max_parts = 8

[structure]                         # member choices and layout rules (CFG-01, log #36)
skid_item = "4x6"                   # on edge: its width is the fork-opening height
skid_count = 3
runner_item = "2x4"
deck_item = "ply18"
bearer_item = "2x4"
bearers_per_row = 2
panel_item = "ply12"
cleat_item = "1x4"
cleat_spacing_mm = 610
min_cleat_length_mm = 50
handhold_item = "1x4"
handhold_length_mm = 300
blocking_item = "1x4"
hold_down_item = "1x4"              # laid flat in the foam room above the top tier (Q-27)
skid_support_span_mm = 1220         # DES-10 skid span (Q-28)

[packaging]                         # all placeholders
wrap_layers = 2
wrap_thickness_mm = 10              # per side
wrap_cost_per_m2 = "0.70"            # ~$32 per 24in x 250ft 1/2in roll (Q-12)
wrap_kg_per_m2 = 0.05
box_wall_mm = 7                     # double-wall corrugated, ECT-48 (~36 kg rated)
box_max_part_kg = 30
box_cost_per_m2 = "2.00"            # ~$8 per 24in cube box (Q-12)
box_cost_per_box = "2.00"
box_kg_per_m2 = 0.75
foam_type = "polyethylene 2.2 lb/ft3"
foam_density_kg_m3 = 35
foam_cost_per_m3 = "360.00"         # ~$60 per 48x108x2in plank (Q-12)
foam_min_wall_mm = 25
foam_min_block_mm = 10
foam_cut_increment_mm = 5
foam_oversize_mm = 3
max_free_gap_mm = 3
foam_only_max_kg = 15
pack_minutes_per_part = 5
foam_minutes_per_block = 2

[fasteners]                         # fastener schedule rules (DES-02, BLP-07, M4)
nail_size = "8d common nail, 2-1/2 in (63 mm)"
screw_size = "#10 wood screw, 2-1/2 in (63 mm)"
nail_spacing_mm = 150
lid_screw_spacing_mm = 300
screws_per_blocking = 4
screws_per_hold_down = 4
screws_per_handhold = 4

[materials]
wood_spec = "Heat-treated softwood (pine/spruce), ISPM-15 marked (HT); plywood panels"
fastener_types = ["nail", "screw"]

[[lumber_catalog]]
# … entries as in §4.1
```

---

## 8. Open items for review

These are tracked as questions in [Questions for Maxine.md](Questions%20for%20Maxine.md): O-1 = Q-1, O-2 = Q-2, O-3 = Q-5. O-4 is requirements Appendix C Q3. O-5 needs no answer.

| # | Item | Proposed default |
|---|---|---|
| O-1 | **Shape vs bounding box.** | **Answered (Q-1): bounding box.** Individual packaging per part is still open (Q-9) and will change the packer (§4.3) and structure (dividers or inner boxes). |
| O-2 | DES-04 was clarified so support and restraint members are exempt from clearance (it contradicted DES-06/07). | Done in requirements.md. Please confirm. |
| O-3 | BLP-01 PDF test needs a renderer. WeasyPrint on Windows needs GTK, and a headless browser breaks NFR-01. | Print CSS test with WeasyPrint, **skipped if not installed**, plus a manual Demo in Chrome. |
| O-4 | Placeholder strength ratings for the catalog. | Conservative published SPF values, labeled assumed. |
| O-5 | Python 3.10 locally. | Support ≥ 3.10 via the `tomli` backport. No upgrade needed. |
| O-6 | Inner packaging (Q-9, Q-10 answered): bubble wrap + a cardboard box per part, with foam blocks filling every gap. | Done: §3, §4.3 packaging/foam, §4.4, §4.5, §4.6. Rates are web-sourced placeholders (Q-12, log #25). Wood blocking for units over 15 kg is confirmed for phase 1 (Q-11). Full compartments: not in phase 1 (Q-13 answered). |
| O-7 | Compliance fixes (log #36): DES-15(a) is enforced as a hard limit, and heavy boxes are spaced for blocking. The result for the sample is long single-row crates, with shafts standing on end. | Done in code. Whether to keep DES-15(a) as written is [Q-15](Questions%20for%20Maxine.md#q-15). |
| O-8 | Q-15 answered (log #47): DES-15(a) baseline is now each box's lowest-height orientation, and DES-05(b) forbids standing a box on end. The shafts lie flat. | Done in code (`orient.py`, `packer.py`). |
| O-9 | A13 / Q-18 (log #53): after the structure is built, a crate whose outer or inner height is not below its length is lengthened by the shortfall + `foam_cut_increment_mm`, with the parts centred and foam at both ends; `CrateDesign.lengthened_mm` records it, and DES-15(a) is measured without it. Q-19: a positive `max_crate_gross_kg` is a declared P0 shortcut until M8. | Done in code (`designer.py`, `packer.py`, `compliance_check.py`). |
| O-10 | A14 / Q-20, Q-21 superseded by Q-22 (log #67): DES-15(b) now limits the **waste beyond padding** to `max_waste_ratio` (0.15), replacing `max_void_ratio` (0.60, which counted the padding as empty). The packer rejects layouts over the limit; the blueprint shows the waste and the limit. | Done in code (`packer.py`, `designer.py`, `model/design.py`, `config.py`, blueprint, `compliance_check.py`). |
