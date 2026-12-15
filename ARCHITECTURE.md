# Software architecture: Shipping Crate Designer, phase 1

**Status:** describes the code as built on branch `fix/a14-waste-ratio` (PR #5): P0 prototype + M0 skeleton + the compliance fixes A1–A14. Written in log [#73](Phase_1_BUILD_LOG.md#entry-73), 2026-12-14.
**Source of truth:** [spec.md](spec.md) §2 (architecture) and §3 (data model) say what the code *shall* be. This document shows what the code *is* today, and marks what is still to come (M1–M12 in [plan.md](plan.md)).
**Diagrams:** UML in [Mermaid](https://mermaid.js.org/). They render on GitHub, in VS Code (with a Mermaid extension) and in most Markdown viewers.

---

## 1. What the system does

A local Python web server designs wooden shipping crates for one order of machined parts. It writes a printable HTML blueprint (packing list, views, cut list, assembly steps, cost).

- **Input:** `orders/parts.json` (the manifest) and one `.glb` 3D model per part.
- **Output:** `blueprints/<order>-<n>.html` plus the design as JSON next to it.
- **User:** one person at Hadrian, in a browser on the same machine. One button: **Design crates**.
- **Runs:** fully offline (DEP-03). Nothing leaves the machine.

## 2. Context (C4 level 1)

```mermaid
flowchart LR
    user([Hadrian packer<br/>browser on localhost])
    subgraph machine[Local machine]
        app[Crate Designer<br/>Python, FastAPI, port 8080]
        manifest[(orders/parts.json<br/>+ GLB models)]
        cfg[(config/crate_config.toml)]
        bp[(blueprints/<br/>HTML + JSON)]
    end
    user -- "HTTP: open page, click Design crates" --> app
    app -- "reads at each run" --> manifest
    app -- "reads once at start, fail fast" --> cfg
    app -- "writes" --> bp
    user -- "opens / prints blueprint" --> bp
```

## 3. Layers and packages (C4 level 2 / UML package diagram)

The package is `src/crate_designer/`. Arrows are **actual imports** in the code today.

```mermaid
flowchart TB
    subgraph entry[Entry]
        main["__main__.py<br/>starts uvicorn"]
    end
    subgraph presentation[Presentation]
        web["web/<br/>app.py, routes.py<br/>templates/index.html, static/app.js"]
    end
    subgraph orchestration[Orchestration]
        pipeline["pipeline.py<br/>intake → design → render → store"]
    end
    subgraph domain[Domain services]
        intake["intake/<br/>manifest_file, geometry"]
        design["design/<br/>designer, packaging, packer,<br/>orient, structure"]
        cost["cost/<br/>calculator"]
        blueprint["blueprint/<br/>renderer, svg_views, template"]
        checker["checker/<br/>(M7, empty)"]
    end
    subgraph infra[Infrastructure]
        storage["storage/<br/>base, local, memory"]
    end
    subgraph core[Core, imported by everyone]
        model["model/<br/>order.py, design.py"]
        config["config.py"]
        errors["errors.py"]
        units["units.py"]
    end

    main --> web
    main --> config
    main --> storage
    web --> pipeline
    web --> blueprint
    pipeline --> intake
    pipeline --> design
    pipeline --> blueprint
    pipeline --> storage
    design --> cost
    design --> model
    intake --> model
    cost --> model
    blueprint --> model
    checker -.->|"allowed: model, config only"| model
    domain --> config
```

### 3.1 Dependency rules (spec §2.2, enforced by `tests/test_architecture.py`)

| Package | May import | Must not import | Why |
|---|---|---|---|
| `model/` | nothing from the app | everything | Plain data; everything else depends on it. |
| `checker/` | `model/`, `config.py` only | `design/`, `cost/`, anything else | DES-12: the checker must be independent of the designer. |
| `design/` | `model/`, `config`, `cost/`, `errors` | `intake/`, `blueprint/`, `storage/`, `web/`, `pipeline` | ORD-10: the designer sees only an `Order`. |
| `blueprint/` | `model/`, `config`, `units` | `design/`, `intake/`, `checker/`, `storage/`, `web/`, `pipeline` | BLP-16: render from design data only. |
| `cost/` | `model/`, `config`, `units` | `design/`, `checker/`, `intake/`, `blueprint/`, `storage/`, `web/`, `pipeline` | Cost is a pure function of a crate. |
| `web/`, `__main__` | anything | — | The only places that know about HTTP. |

The architecture test walks every import with `ast` and fails the build on any violation. It also has a self-test of the rule checker, and a test that the suite cannot open network sockets.

## 4. Static structure (UML class diagrams)

### 4.1 Domain model: the order (`model/order.py`)

All model classes are frozen pydantic models (immutable).

```mermaid
classDiagram
    direction LR
    class Order {
        +str order_id
        +str po_number
        +str customer
        +str manifest_name
        +dict parts
        +list~OrderLine~ lines
        +list~str~ assumed_fields
        +total_parts() int
        +total_mass_kg() float
    }
    class OrderLine {
        +int line_no
        +str part_id
        +int quantity
    }
    class Part {
        +str id
        +str name
        +str material
        +float density_kg_m3
        +float mass_kg
        +tuple dimensions_mm
        +str model_path
        +Envelope envelope
    }
    class Envelope {
        +float l
        +float w
        +float h
        +dims() tuple
    }
    Order "1" *-- "1..*" OrderLine : lines
    Order "1" *-- "1..*" Part : parts by id
    OrderLine ..> Part : part_id
    Part "1" *-- "1" Envelope : bounding box from GLB
```

### 4.2 Domain model: the design (`model/design.py`)

```mermaid
classDiagram
    direction LR
    class Design {
        +str order_id
        +str config_hash
        +list~CrateDesign~ crates
        +list~str~ notes
        +total_cost() Decimal
        +total_gross_kg() float
    }
    class CrateDesign {
        +int crate_no
        +str contents
        +tuple interior
        +tuple outer
        +list~Placement~ placements
        +list~PackedUnit~ units
        +list~CutPiece~ cut_list
        +str lift
        +float lumber_mass_kg
        +float fastener_mass_kg
        +float packaging_mass_kg
        +float foam_volume_m3
        +int foam_blocks_est
        +float parts_mass_kg
        +float gross_kg
        +float baseline_volume_m3
        +float lengthened_mm
        +float waste_ratio
        +CrateCost cost
    }
    class PackedUnit {
        +str part_id
        +tuple envelope
        +tuple box_inside
        +tuple outer
        +float wrap_area_m2
        +float box_area_m2
        +float part_mass_kg
        +float packaging_mass_kg
    }
    class Placement {
        +str part_id
        +int instance_no
        +int line_no
        +tuple size
        +float x
        +float y
        +float z
        +bool blocked
    }
    class CutPiece {
        +str label
        +str role
        +str catalog_item
        +float length_mm
        +float width_mm
        +float thickness_mm
        +int qty
    }
    class CrateCost {
        +Decimal material
        +Decimal fastener_allowance
        +Decimal labor
        +Decimal packaging
        +Decimal freight
        +Decimal oversize
        +Decimal overweight
        +Decimal total
    }
    class Box3 {
        +float x0, y0, z0
        +float x1, y1, z1
    }
    Design "1" *-- "1..*" CrateDesign
    CrateDesign "1" *-- "1..*" Placement : where each box sits
    CrateDesign "1" *-- "1..*" PackedUnit : wrap + box per part
    CrateDesign "1" *-- "1..*" CutPiece : lumber cut list
    CrateDesign "1" *-- "0..1" CrateCost : exact Decimal
    Placement ..> PackedUnit : size = oriented unit
```

`Box3` is defined for the checker (M7) and is not used yet. Spec §3 adds `Orientation`, `Member` with positions, `FoamBlock`, `Fastener`, `SplitOption` and restraints in **M1**.

### 4.3 Configuration (`config.py`)

```mermaid
classDiagram
    direction TB
    class Settings {
        +Runtime runtime
        +OrderCfg order
        +CostCfg cost
        +DesignCfg design
        +StructureCfg structure
        +MaterialsCfg materials
        +PackagingCfg packaging
        +list~LumberItem~ lumber_catalog
        +Path config_path
        +str config_hash
        +lumber(item_id) LumberItem
        +assumed_values() list
    }
    class Runtime {
        host, port
        manifest_path, orders_dir
        blueprint_dir, log_dir
    }
    class DesignCfg {
        person_lift_max_kg
        fork_opening_min_height_mm
        fork_opening_min_width_mm
        max_waste_ratio = 0.15
        max_crate_gross_kg: 0 = no cap
        geometry_tolerance_mm
        fastener_mass_kg_per_crate_m2
    }
    class PackagingCfg {
        wrap, box and foam rates
        foam_min_wall_mm = 25
        foam_only_max_kg = 15
        pack/foam minutes
    }
    class StructureCfg {
        skid, runner, deck, bearer, panel items
        cleat, handhold, blocking, hold-down items
        skid_count at least 3, bearers_per_row
        cleat_spacing_mm, foam_blocks_*
    }
    class CostCfg {
        currency, material/labor/freight rates
        dim_weight_divisor
        oversize/overweight thresholds + surcharges
    }
    class OrderCfg {
        po_number, customer
        default_quantity_if_missing
    }
    class MaterialsCfg {
        wood_spec
        fastener_types: nail | screw
    }
    class LumberItem {
        id, kind: board | sheet
        thickness_mm, width_mm
        max_length_mm, density_kg_m3
    }
    Settings *-- Runtime
    Settings *-- OrderCfg
    Settings *-- CostCfg
    Settings *-- DesignCfg
    Settings *-- StructureCfg
    Settings *-- MaterialsCfg
    Settings *-- PackagingCfg
    Settings *-- "6" LumberItem
    StructureCfg ..> LumberItem : every *_item must be in the catalog
```

`load_settings(path)` reads the TOML, validates every key, resolves paths relative to the config file and computes `config_hash`. Any problem raises `ConfigError("config error: <key>: <msg>")` at start-up (CFG-03). No design number is hard-coded in `design/` or `cost/`; a test checks this.

### 4.4 Services, interfaces and errors

```mermaid
classDiagram
    direction LR
    class OrderSource {
        <<Protocol>>
        +load() Order
    }
    class ManifestFileSource {
        +__init__(path, settings)
        +load() Order
    }
    class BlueprintStore {
        <<Protocol>>
        +save(order_id, html, json) BlueprintRef
        +latest(order_id) BlueprintRef
        +open(filename) bytes
        +writable() bool
    }
    class LocalFolderStore
    class InMemoryStore
    class BlueprintRef {
        +str filename
        +str folder
        +str url
    }
    class Grid {
        <<dataclass, packer.py>>
        +int nx
        +int ny
        +tuple unit
        +float gap
        +tuple interior
        +float baseline_volume_mm3
        +float waste_ratio
        +volume_mm3() float
    }
    class Builder {
        <<structure.py>>
        +add(prefix, role, item, length, width, qty)
        +t(item) float
    }
    class RunResult {
        <<dataclass, pipeline.py>>
        +Order order
        +Design design
        +BlueprintRef blueprint
    }
    class CrateDesignerError {
        +str code
        +str message
        +str part_id
        +str field
        +str rule
        +to_dict() dict
    }
    OrderSource <|.. ManifestFileSource
    BlueprintStore <|.. LocalFolderStore
    BlueprintStore <|.. InMemoryStore
    BlueprintStore ..> BlueprintRef
    CrateDesignerError <|-- ConfigError
    CrateDesignerError <|-- IntakeError
    CrateDesignerError <|-- DesignError
    CrateDesignerError <|-- CheckFailed
    Builder ..> Grid : builds around
```

- `InMemoryStore` is for tests; `LocalFolderStore` writes `blueprints/`. File names are checked against a safe-name pattern (no path tricks).
- The web app maps `CrateDesignerError` to HTTP 422 with `{code, message, part_id, field, rule}`, and anything else to 500 with no stack trace on the page (UI-07).

### 4.5 Module functions (the design engine)

| Module | Main functions | What they do |
|---|---|---|
| `intake/manifest_file.py` | `ManifestFileSource.load()` | Validates `parts.json`, keeps paths inside `orders/`, reads each GLB, checks its size within ±1 mm of the manifest, builds order lines, order ID `ORD-` + sha256[:10]. |
| `intake/geometry.py` | `envelope(glb, part_id)` | trimesh bounding box, metres → mm. |
| `design/packaging.py` | `pack_part(part, settings)` | Part → `PackedUnit`: 2 × 10 mm bubble wrap + 7 mm box wall (+34 mm per axis), areas and masses. |
| `design/orient.py` | `orientations(dims)` | 90° turns that never stand the longest side up (DES-05; cubes exempt). |
| `design/packer.py` | `baseline_volume()`, `best_grid()` | Tries every orientation and grid. Rejects layouts larger than the DES-15(a) baseline or with more than 15% waste beyond padding (DES-15(b)). Prefers not-on-end, then smallest surface. |
| `design/structure.py` | `build(grid, heavy, forklift, settings)`, `base_height()`, `lumber_mass_kg()`, `piece_volume_m3()` | Skids or runners, deck, bearers, walls, ends, lid with cleats, handholds if light, blocking and hold-downs if over 15 kg. Returns the cut list, outer size and lift type. |
| `design/designer.py` | `design_order(order, settings)`, `_crate()` | One crate per part ID. Builds the light version first and keeps it if gross ≤ 23 kg, else forklift. Lengthens a crate with end foam if it would stand on end. Foam, fasteners, gross weight, cost. |
| `cost/calculator.py` | `cost_crate(crate, settings)`, `money()` | Material, fastener allowance, labour, packaging, freight (actual vs dimensional weight), surcharges. Exact `Decimal`. |
| `blueprint/renderer.py` | `render(design, order, settings)` | Jinja2 (autoescape on) → one self-contained HTML file. |
| `blueprint/svg_views.py` | `plan_view()`, `side_view()` | Inline SVG of the crate, from above and from the side. |

## 5. Behaviour (UML sequence and activity diagrams)

### 5.1 One click on "Design crates"

```mermaid
sequenceDiagram
    actor U as User (browser)
    participant JS as app.js
    participant R as web/routes.py
    participant P as pipeline.run
    participant I as ManifestFileSource
    participant D as design_order
    participant B as blueprint.render
    participant S as LocalFolderStore

    U->>JS: click "Design crates"
    JS->>R: POST /api/design
    R->>P: run(settings, store)
    P->>I: load()
    I->>I: validate parts.json, read GLBs (trimesh)
    I-->>P: Order
    P->>D: design_order(order, settings)
    loop each part ID
        D->>D: pack_part → best_grid → structure.build → lengthen if on end → cost_crate
    end
    D-->>P: Design
    P->>B: render(design, order, settings)
    B-->>P: HTML
    P->>S: save(order_id, html, design JSON)
    S-->>P: BlueprintRef
    P-->>R: RunResult (+ step timings logged)
    R-->>JS: 200 {summary, crates, total cost and gross, notes, blueprint ref}
    JS-->>U: show crates table and blueprint link
    Note over R,JS: CrateDesignerError → 422 {code, message, rule, ...}<br/>anything else → 500, no stack trace
```

Other routes: `GET /` (the page), `GET /healthz` (store writable?), `GET /api/orders/current` (manifest table + latest blueprint), `GET /blueprints/{filename}`.

### 5.2 Designing one crate (`designer.design_order`)

```mermaid
flowchart TD
    A[Part ID with n units] --> B[pack_part: wrap + box → PackedUnit]
    B --> C{part over 15 kg?}
    C -- yes --> C1[heavy: gap = blocking thickness]
    C -- no --> C2[light: gap = 0]
    C1 --> E
    C2 --> E[try handholds first: forklift = False]
    E --> F[best_grid: every orientation × grid<br/>reject if > DES-15a baseline<br/>reject if waste > 15%<br/>prefer not on end, then smallest surface]
    F --> G[place boxes in the grid]
    G --> H[structure.build: base, walls, ends, lid, cleats,<br/>blocking + hold-downs if heavy]
    H --> I{inside or outside<br/>height ≥ length?}
    I -- yes --> J[lengthen with end foam:<br/>shortfall + cut increment]
    J --> H
    I -- no --> K[foam volume, fastener mass, gross weight, cost]
    K --> L{handholds and gross ≤ 23 kg?}
    L -- yes --> M[keep: handholds]
    L -- no, first try --> N[forklift = True: skids]
    N --> F
    L -- no, forklift --> O[keep: forklift<br/>skids across the width if openings < 200 mm]
```

## 6. Deployment

```mermaid
flowchart LR
    subgraph pc[Windows / macOS / Linux PC]
        py["Python ≥ 3.10 venv (.venv)"]
        uv["uvicorn → FastAPI app<br/>127.0.0.1:8080"]
        fs[("project folder:<br/>config/, orders/, blueprints/")]
        py --> uv --> fs
    end
    br[Browser] -- localhost only --> uv
```

- Start: `.venv\Scripts\python -m crate_designer` (Windows) or `.venv/bin/python -m crate_designer`.
- Libraries: FastAPI, Uvicorn, Pydantic 2, trimesh + numpy, Jinja2. Tests: pytest, pytest-socket (no network), pytest-cov; lint: ruff.
- No database, no cloud, no login (phase 1 is one user on one machine).

## 7. Quality measures built in

| Concern | How |
|---|---|
| Architecture stays clean | `tests/test_architecture.py` enforces the import rules of §3.1. |
| No hidden numbers | A test scans `design/` and `cost/` for numeric literals (only 0, 1, 2, 3, 4, 12, 60, 100, 1000, 10^±6 and 10^±9 allowed); every value comes from config (CFG-01). |
| Exact money | `Decimal` everywhere in cost; rounded only for display (CST-08). |
| Offline | pytest-socket blocks all non-loopback sockets in the test suite (DEP-03). |
| Traceability | Each test is tagged `@pytest.mark.req("DES-04", …)`; `scripts/trace_report.py` writes `reports/traceability.md` (80 / 94 IDs today). |
| Compliance | `scripts/compliance_check.py` measures every sample crate against the rules; the requirements validator runs it after every plan step. |
| Safe output | Jinja2 autoescape; the web page sets text with `textContent` only; blueprint file names are checked. |

## 8. Built vs still to come

| Area | Today (P0) | Planned |
|---|---|---|
| Packer | one tier, regular grid, one crate per part ID | **M3** tiers + MaxRects; **M8** cost-based splitting (`design/splitter.py`, empty) |
| Strength | fixed member choice | **M4** strength check DES-10 (`design/strength.py`, empty) |
| Foam | volume and block-count estimate | **M5** foam blocks and cut list (`design/foam.py`, empty) |
| Checker | not wired in; blueprints are published unchecked | **M7** independent checker (`checker/rules.py`, `checker/geometry.py`, empty); **M10** pipeline refuses to publish on failure |
| Data model | subset of spec §3 | **M1** full model |
| Logging | one timing line per run | **M10** JSON-lines run log (`logging_setup.py`, empty) |
| Blueprint | plan + side view, lists, cost | **M9** front view, fastener schedule, securing table, PDF print test |

The empty modules exist so that the package layout already matches spec §2 and the architecture test covers them from day one.
