# Shipping Crate Designer — Requirements

Derived from `intent.md`. Written from the software architect's point of view.

## 1. How to read this document

- **"Shall"** marks a requirement. Every requirement has a **Verify** line saying how to prove it. If a requirement can't be verified, it is a defect in this document.
- **Phase tags:** **P1** = phase 1 (one order, one blueprint). **P2** = phase 2 (many orders). **F** = a *future-readiness* constraint. Nothing is built for it now, but the design must not block it, and each one has a test that proves that.
- **Verification methods:** **Test** = automated test. **Demo** = a scripted manual check. **Inspect** = reading code, config or output.
- Numeric values written as *(default: …)* are **placeholders** that live in the configuration file (see CFG). They are not part of the requirement, and changing them must not require a code change.

## 2. Architectural assumptions

These are decisions already made. They are not themselves requirements, but several requirements depend on them.

| # | Decision | Reason |
|---|---|---|
| A1 | The application is **one web server**. The user's browser is the only client. | The user installs nothing and opens a URL (intent: architecture assumptions). |
| A2 | **All design computation runs on the server.** The browser only shows results. | Loaded 3D models are never displayed, so the browser needs no 3D library in phase 1. |
| A3 | Each part's **GLB geometry is reduced to a bounding envelope**. Each part is then **wrapped and boxed** (DES-17), and the resulting **packed unit** (envelope + wrap + box wall) is what the crate designer packs. | The meshes are approximate and may overlap (`parts.json` note). A conservative envelope is safe for packing. |
| A4 | The server is **stateless between requests**. Orders and blueprints are held in storage behind an interface, never in process memory. | Needed to run more than one instance in the cloud later. |
| A5 | Order intake, blueprint storage and (later) notifications are **separate components behind interfaces**. | Phase 1 reads a local file and writes to a local folder. Later phases use an API and cloud storage. |
| A6 | The phase 1 blueprint is a **self-contained printable document** (HTML with a print stylesheet that prints to PDF). | One file, no viewer to install. Easy to change later. |
| A7 | **Units:** inputs are as supplied (`parts.json` in mm and kg, GLB in meters). Internal computation is metric. Cost limits are configured in feet, pounds and square feet to match the shipper. | The shipper quotes imperial limits. |

## 3. Deployment and runtime (DEP)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| DEP-01 | P1 | The application shall start with **one documented command** on a developer laptop (Windows, macOS and Linux) after a documented one-time setup. | Demo: on a clean checkout, follow the README. The server starts and the home page loads. |
| DEP-02 | P1 | The server shall listen on a **configurable host and port**, defaulting to **localhost only**. | Test: start with the defaults and confirm that a connection from a non-loopback address is refused. Start with an override and confirm the new port answers. |
| DEP-03 | P1 | The application shall make **no outbound network calls** while running. | Test: run the full reference scenario with outbound network blocked. The result is identical. |
| DEP-04 | P1 | The application shall expose a **health endpoint** (`GET /healthz`) that returns HTTP 200 when the server can read its configuration and write to its blueprint folder, and a non-200 status with a reason otherwise. | Test: call it in both states. |
| DEP-05 | F | **No file path, port, URL or directory** shall be hardcoded. All come from configuration or from the manifest. | Inspect and Test: search the source for absolute paths. Move the project to another folder and confirm it still runs. |
| DEP-06 | F | The server shall hold **no per-user or per-order state in memory** between requests (see A4). | Test: restart the server between "load order" and "view blueprint". The blueprint is still served. |
| DEP-07 | F | The application shall be **runnable as a container image** with configuration supplied only through the config file path and environment variables. | Demo: build and run the image locally and repeat DEP-01 and the reference scenario. |

## 4. Configuration (CFG)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| CFG-01 | P1 | **Every assumed value** (order defaults, cost parameters, limits, lumber specification, design rules) shall be read from **one configuration file**. | Inspect: search the source for numeric business values (rates, limits, clearances). None are found outside the file. |
| CFG-02 | P1 | The configuration file path shall be overridable with the environment variable `CRATE_CONFIG`. | Test: point it at an alternate file and confirm the values change. |
| CFG-03 | P1 | The application shall **validate the configuration at startup** and refuse to start on a missing key, wrong type or out-of-range value. The message shall name the key. | Test: remove a key, then set a negative rate. Each case fails to start with a message naming the key. |
| CFG-04 | P1 | Changing a configuration value and restarting shall change the outcome **with no code change**. | Test: double `material_cost_per_sqft`. The material cost line doubles. Change the length limit. The surcharge appears or disappears. |
| CFG-05 | P1 | Each blueprint shall list the **configuration values it used**, labeled as assumed, with a **configuration version** (a hash of the file). | Test: change one value. The listed value and the hash change. |
| CFG-06 | P1 | The configuration file shall contain at least the keys in Appendix A. | Inspect: compare the file to Appendix A. |

## 5. Order intake (ORD)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| ORD-01 | P1 | The manifest location shall come from the configuration key `manifest_path`. The user shall not be asked for a file. | Test and Demo: change the key and the button loads the other manifest. |
| ORD-02 | P1 | The application shall load the manifest with a **single user action** (one button). | Demo: from a fresh page, one click shows the manifest and produces a blueprint. |
| ORD-03 | P1 | The manifest shall be **validated** against the structure of `parts.json` (schema version, and for each part `id`, `name`, `model`, `material`, `mass_kg`, `dimensions_mm` of three positive numbers). An invalid manifest shall be rejected with a message naming the part and field. | Test: a fixture for each missing or invalid field. Each is rejected and the message names it. |
| ORD-04 | P1 | Each part's `model` path shall be resolved **relative to the manifest's folder**, and shall be **refused if it resolves outside that folder**. | Test: a manifest whose model is `../../etc/hosts` is rejected. A normal path loads. |
| ORD-05 | P1 | The GLB shall be loaded and its bounds computed. The bounds, converted from meters to millimeters, shall match `dimensions_mm` within **±1 mm** on each axis. A larger mismatch shall be reported as an error naming the part, and the part shall not be packed. | Test: the three sample parts match. A fixture with a wrong dimension (or a scaled GLB) is rejected. |
| ORD-06 | P1 | **Every value in a part's `suggested_quantities` shall become one order line.** A part with no `suggested_quantities` (absent or empty) shall produce **one line of quantity 1**. | Test: the sample manifest gives 9 lines (×1/4/8, ×1/2/4, ×1/4/8). A part with no list gives one line of ×1. |
| ORD-07 | P1 | The order's **P.O. number and customer** shall come from the configuration file and be labeled *assumed*. | Test: change them in the file. The page and blueprint change. |
| ORD-08 | P1 | The order's **ID shall be stable**: loading the same manifest with the same configuration twice yields the same ID. | Test: load twice and compare IDs. |
| ORD-09 | P1 | The **mass of each part shall be the supplied `mass_kg`**, never computed from mesh volume or density. | Test: a fixture whose `mass_kg` differs from volume × density. The design uses `mass_kg`. |
| ORD-10 | F | Order intake shall sit behind an **interface that produces an internal order model**. The designer shall depend only on that model. | Test: build an order **in code, with no file**, from the same data. The resulting blueprint is identical to the file-loaded one (apart from the timestamp). |

## 6. User interface (UI)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| UI-01 | P1 | The application shall serve **one web page** at `/`. | Demo. |
| UI-02 | P1 | The page shall show a **parts manifest table** after the button is clicked. The table has one row per order line with part ID, name, material, quantity, mass per part, line mass, dimensions and **packed (wrapped and boxed) dimensions**. | Test: check the rows against the reference scenario in Appendix B. |
| UI-03 | P1 | The page shall show the order totals (number of parts, total mass) and the P.O. number and customer. | Test: total mass is 621.9 kg for the sample order. |
| UI-04 | P1 | The page shall **not display the loaded 3D models** and shall offer **no quantity or parts-per-box controls**. | Inspect and Demo. |
| UI-05 | P1 | The page shall show a **summary of the design**: the number of crates, and per crate its outer dimensions, gross weight and estimated cost, plus the total cost. | Test: values equal those in the blueprint. |
| UI-06 | P1 | The page shall link to the **blueprint**, opening it in the browser, and show the **folder and file name** where it was saved. | Demo: open the link and find the file at the stated location. |
| UI-07 | P1 | Failures (invalid manifest, bad GLB, design failure) shall be shown **on the page** in plain language, with the part or field involved. The page shall never show a blank or a raw stack trace. | Test: each failure fixture from ORD-03 to ORD-05 shows a readable message. |
| UI-08 | P1 | The full flow (click to blueprint saved) shall finish in **30 s or less** for the sample order on a typical developer laptop *(default: 30 s)*. | Test: time it on the reference scenario. |
| UI-09 | P1 | The page shall show **progress** while the design runs, and the button shall be disabled to prevent duplicate runs. | Demo. |
| UI-10 | P1 | The page shall work in current versions of **Chrome, Safari and Firefox**. | Demo in each. |

## 7. Crate design (DES)

The designer places part envelopes (A3) into one or more crates. These requirements are checked by an **independent checker** (DES-12) that reads the final design and does not share code with the designer.

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| DES-01 | P1 | **Materials.** Every structural element is a piece of lumber or sheet material from the **lumber catalog** in configuration. The only non-wood materials are the **inner packaging** from the **packaging specification** in configuration: bubble wrap, cardboard boxes and foam. Cardboard is never the outer package. | Test: every cut-list entry maps to a lumber catalog item, and every packing-list entry maps to a packaging item. |
| DES-02 | P1 | **Fasteners are nails or screws only.** No metal brackets, straps, bolts or plates appear in the design, the cut list or the fastener schedule. | Test: the fastener schedule contains only the allowed types. |
| DES-03 | P1 | **Fit.** Every part envelope shall lie wholly **inside the crate's interior**. | Test: the checker confirms this for every part in every crate. |
| DES-04 | P1 | **Clearance.** Packed units may touch each other. Each packed unit shall have at least `foam_min_wall_mm` of foam between it and every wall panel and the lid *(default: 25 mm)*. **Support and restraint members** (bearers, cradles, blocking, hold-downs; see DES-06 and DES-07) are exempt. | Test: the checker measures the foam thickness from every packed unit to the walls and lid. |
| DES-05 | P1 | **Rotation.** (a) The designer may rotate a part by multiples of 90° about any axis. It shall not use other angles. (b) **Nothing rectangular ships on end** *(Maxine, logs #46–#48, Q-15, Q-17)*: no packed unit's longest side shall be vertical, unless all its sides are equal; and every crate shall be **lower than it is long**, inside and outside. If the best-fit crate would be as tall as it is long, it shall be **lengthened**, with foam at both ends, until it is lower than it is long *(Q-18, log #53)*. | Test: the checker confirms the rotation of each part, that no packed unit has its longest side vertical, and that every crate's height is below its length, inside and outside, including single small parts. |
| DES-06 | P1 | **Support.** The weight of each packed unit shall rest on the crate structure (floor or intermediate deck), **never on another part or on foam**. | Test: the checker confirms that every packed unit's base is supported by crate structure. |
| DES-07 | P1 | **Secure, no movement.** Every face of every packed unit shall be in contact, with no gap larger than `max_free_gap_mm`, with crate structure, a foam block (DES-18) or another packed unit *(default: 3 mm)*. A packed unit heavier than `foam_only_max_kg` shall also have **wooden blocking** on its four sides *(default: 15 kg)*. The blueprint shall name the restraint for each of the six directions. | Test: the checker computes the free gap at every face of every packed unit, and checks blocking on heavy units. |
| DES-08 | P1 | **Forklift lifting.** A crate whose gross weight exceeds `person_lift_max_kg` shall have **skids** that give fork openings of at least `fork_opening_min_height_mm` high and `fork_opening_min_width_mm` wide, on at least two opposite sides *(defaults: 100 mm, 200 mm)*. | Test: the checker measures the openings in a heavy crate. |
| DES-09 | P1 | **Person lifting.** A crate at or under `person_lift_max_kg` shall have **handholds** on opposite sides *(default: 23 kg)*. | Test: a crate with one light part has handholds. |
| DES-10 | P1 | **Strength rules.** Each floor, skid and wall member shall carry its computed share of the load **within the allowable load of its catalog item**, using the simple rules in configuration. | Test: the checker recomputes the load and finds none over its rating. A fixture with a very heavy part forces a stronger member or a split. |
| DES-11 | P1 | **Gross weight.** Gross weight shall equal part masses plus lumber mass (volume × catalog density), plus the fastener allowance, plus the packaging mass (boxes, wrap and foam, by area or volume × configured density). | Test: a hand calculation for a single-part crate matches within 0.1 kg. |
| DES-12 | P1 | The checker (see above) shall be an **independent module** that takes a design and returns pass or fail for DES-01 to DES-11 with the reason. *Phase 1: DES-01 to DES-09, DES-17 and DES-18. The checker's own re-checks of strength (DES-10) and gross weight (DES-11) move to phase 2 (Maxine, monitor log #133); in phase 1 the designer's own strength checks and weight stand alone.* The application shall **not publish a blueprint** for a crate that fails the checker. | Test: feed it a hand-built bad design for each rule. Each fails with the named rule. |
| DES-13 | P1 | **Flexibility.** The designer shall use **no fixed set of crate sizes**. Crate dimensions shall follow from the parts. | Test: a synthetic part 10 mm larger in one dimension yields a crate whose interior is larger by at least that amount. Two different parts give different crates. |
| DES-14 | P1 | **Determinism.** The same order and configuration shall always give the same design. | Test: run ten times and compare the design data (not the timestamp). |
| DES-15 | P1 | **Compactness.** For each crate, (a) the interior volume shall be **no larger than a baseline packing** of the same packed units: one row along the longest axis, each unit **lying in its lowest-height orientation** (shortest side vertical), with the foam allowance of DES-04 *(changed from smallest-footprint in log #47, Q-15)*. Length added only to meet DES-05(b) is not counted against this cap *(Q-18, log #53)*. And (b) the **waste beyond padding** shall not exceed `max_waste_ratio` *(default: 0.15, Q-22, log #67)*: the volume of the crate interior that is neither a packed unit nor required padding, divided by the interior volume. Required padding is the foam room to the walls and lid (DES-04), the spacing between boxes for blocking (DES-07), the floor bearers, and length added only to meet DES-05(b) (exempt as in (a)). In a grid layout, the waste is the empty box slots. The total empty space including padding is reported for information but is not limited *(it cannot be small for small parts: 42 mm of padding per side)*. Voids are filled with foam (DES-18), which costs money, so compactness also lowers the packaging cost. | Test: compute the baseline with a test helper and compare, for every crate in the reference scenario and in the synthetic fixtures. Compute the waste beyond padding independently from the placements (empty slots × box volume ÷ interior volume without the DES-05(b) length). |
| DES-16 | P1 | If a part **cannot be packed** (for example because it violates a hard limit), the application shall report **which part and which rule**, and shall not publish a partial blueprint. | Test: a fixture part with a mass above `max_crate_gross_kg`. |
| DES-17 | P1 | **Individual packaging.** Each part shall be wrapped in `wrap_layers` of bubble wrap, giving `wrap_thickness_mm` per side, and placed **alone in its own cardboard box** with wall `box_wall_mm` *(defaults: 2 layers, 10 mm, 7 mm)*. The **packed unit** has inside dimensions = envelope + 2 × wrap thickness, and outer dimensions = inside + 2 × box wall. It is used for all packing, views and lists. A part heavier than `box_max_part_kg` shall fail under DES-16 *(default: 30 kg)*. | Test: each sample part's packed size equals its envelope + 34 mm per axis with the defaults; a fixture part over the box rating is rejected with the rule named. |
| DES-18 | P1 | **Foam fill.** Every empty space in a crate's interior, not taken by structure or packed units, shall be filled with **rectangular foam blocks** cut to size. Block sizes are rounded up to `foam_cut_increment_mm`, plus `foam_oversize_mm` for a snug fit *(defaults: 5 mm, 3 mm)*. Gaps thinner than `foam_min_block_mm` are allowed only where DES-07 is still met *(default: 10 mm)*. | Test: the checker confirms that the remaining free space leaves no packed-unit face with a gap above `max_free_gap_mm`, and that every block is listed in the foam cut list. |

## 8. Splitting an order into crates (SPL)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| SPL-01 | P1 | **Every part of every order line shall be placed in exactly one crate.** No part is lost or duplicated. | Test: the sum of parts per crate equals the order total for each part ID. |
| SPL-02 | P1 | In phase 1 **no customer preference** is used. The system chooses the number of crates and the contents of each. | Inspect: no input for parts per package exists. |
| SPL-03 | P1 | The system shall **choose the split with the lowest total cost** (see CST) among the candidate splits it evaluates. Ties shall be broken by fewer crates, then by lower total weight. | Test: for a small synthetic order, enumerate all splits with a test helper and confirm the chosen split has the lowest cost. |
| SPL-04 | P1 | **Parts from different order lines and different part IDs may share a crate.** The splitter shall not be limited to one part ID or one order line per crate. | Test: a synthetic order of two small parts with different IDs, whose combined single-crate cost is lower than the cost of two crates. The design has one crate holding both IDs. |
| SPL-05 | P1 | The oversize and overweight **limits apply per crate**. A split that avoids a surcharge shall be preferred only if its **total** cost is lower. | Test: a fixture where one crate triggers both surcharges and a split costs less. The split is chosen. Another fixture where splitting costs more keeps one crate. |
| SPL-06 | P1 | The blueprint shall say **why** the number of crates was chosen, showing the total cost of the chosen split and of at least one alternative (the single-crate option). | Inspect: the sample blueprint shows both costs. |
| SPL-07 | F | The splitter shall accept an **optional per-order "parts per package" constraint**, ignored when absent. | Test: a test-only input of 4 per crate gives crates of at most 4 parts. With no input, behavior matches SPL-03. |

## 9. Cost (CST)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| CST-01 | P1 | Cost per crate shall be the **sum of**: material, fastener allowance, labor, **packaging** (CST-11), freight, oversize surcharge and overweight surcharge. | Test: a hand-computed crate matches to the cent. |
| CST-02 | P1 | **Material cost** = total area of lumber and sheet material in the cut list (square feet) × `material_cost_per_sqft`. | Test: a crate with a known cut list. |
| CST-03 | P1 | **Fastener allowance** = `fastener_allowance_pct` × material cost. | Test. |
| CST-04 | P1 | **Labor** = (`labor_minutes_per_piece` × pieces ÷ 60) × `labor_rate_per_hour`. | Test. |
| CST-05 | P1 | **Freight** = the greater of actual and dimensional weight, in pounds, × `freight_rate_per_lb`. Dimensional weight = outer volume ÷ `dim_weight_divisor`. | Test: one dense crate (actual weight governs) and one bulky crate (dimensional governs). |
| CST-06 | P1 | The **oversize surcharge** applies when a crate's **longest outer dimension is strictly greater than** `oversize_length_ft` *(default: 6)*. The **overweight surcharge** applies when gross weight is **strictly greater than** `overweight_lb` *(default: 200)*. Each is a flat amount from configuration and each applies independently. | Test: boundary fixtures at the limit, just under and just over, for each. Both together adds both. |
| CST-07 | P1 | The blueprint and the page shall show **each cost line, per crate and in total**, in the configured currency. | Inspect: all lines present. The lines sum to the total. |
| CST-08 | P1 | Costs shall be calculated with **exact decimal arithmetic** and rounded to the cent only for display. | Test: many small lines sum with no drift. |
| CST-09 | P1 | Every cost parameter shall be labeled in the blueprint as an **assumed placeholder**. | Inspect. |
| CST-10 | F | **Cost shall be a separate component** that takes a crate design and returns itemized cost, so an alert threshold can later be applied to its output. | Test: call the component directly with a design and get the itemized result. |
| CST-11 | P1 | **Packaging cost** = boxes (outer area × `box_cost_per_m2` + `box_cost_per_box` each), plus bubble wrap (area × `wrap_layers` × `wrap_cost_per_m2`), plus foam (block volume × `foam_cost_per_m3`), plus packing labor ((`pack_minutes_per_part` × parts + `foam_minutes_per_block` × blocks) ÷ 60 × `labor_rate_per_hour`). It is shown as its own cost line. | Test: a hand-computed single-part crate matches to the cent. |

## 10. Blueprint (BLP)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| BLP-01 | P1 | One blueprint shall be produced per order, as **one self-contained file** (A6) that opens in a browser and **prints cleanly to PDF** on US Letter and A4. | Test: render to PDF at both sizes and confirm no clipped content. Demo. |
| BLP-02 | P1 | The blueprint shall identify the order: **order ID, P.O. number, customer, generation timestamp, configuration version (CFG-05)**, and the manifest name. | Inspect. |
| BLP-03 | P1 | For each crate it shall give the **outer and inner dimensions** and **gross weight**, in metric and imperial. | Test: values match the design data. |
| BLP-04 | P1 | For each crate it shall include **views** of the crate and of how the packed units and foam blocks sit inside: at least a plan view, a front view and a side view, with dimensions. Packed units appear only as **box outlines labelled with the part ID**, never as the loaded meshes. Foam blocks appear labelled (F1, F2, …). | Inspect and Test: no mesh data in the file. |
| BLP-05 | P1 | For each crate it shall list the **cut list** (for each lumber piece: catalog item, length, quantity and label), the **packing list** (for each part: packed outer size, box inside size, box grade and bubble-wrap area) and the **foam cut list** (for each block: label, size, quantity and position). Every lumber and foam label shall appear on the views. | Test: the labels in the views and in the lists are the same set. |
| BLP-06 | P1 | The lists shall be **consistent with the crate**: the total lumber volume of the cut list and the total foam volume of the foam cut list each equal the volumes used in the weight (DES-11) within 1 %. | Test. |
| BLP-07 | P1 | For each crate it shall include a **fastener schedule**: type, size, count and where used. | Inspect: only nails and screws (DES-02). |
| BLP-08 | P1 | For each crate it shall include numbered **assembly steps** in build order: wrap and box each part, build the base, load the packed units, place the foam blocks, fit the hold-downs and close the crate. | Inspect: a reviewer follows the steps for the single-part crate without outside help. |
| BLP-09 | P1 | For each crate it shall describe **how each part is secured** (DES-07) and **how the crate is lifted** (DES-08, DES-09). | Inspect. |
| BLP-10 | P1 | It shall include the **cost breakdown** (CST-07), the **splitting rationale** (SPL-06) and the **assumptions** (CFG-05, CST-09). | Inspect. |
| BLP-11 | P1 | It shall list **which parts and how many** are in each crate, by part ID and name, with each part's **packed size**. | Test: totals match the order (SPL-01). |
| BLP-12 | P1 | The wood specification shall be stated, including **ISPM-15 heat-treatment marking** *(default spec: heat-treated softwood, plywood panels)*. | Inspect. |
| BLP-13 | P1 | The blueprint shall be **written to the blueprint folder** (`blueprint_dir` in configuration) through the **storage interface** (A5), with the file name `<order-id>_<timestamp>.html`. The folder shall be created if missing. | Test: after a run the file exists at the path shown on the page. |
| BLP-14 | P1 | A re-run shall **never overwrite** an earlier blueprint. | Test: run twice. Two files exist. |
| BLP-15 | F | Blueprint storage shall be **behind an interface** with a local-folder implementation. | Test: run the reference scenario with an in-memory implementation. The page and blueprint content are the same. |
| BLP-16 | F | Blueprint rendering shall take the **design data as input**, so that other formats can be added later without changing the designer. | Test: the design data can be serialized to a file and re-rendered to the same blueprint. |

## 11. Phase 2 — many orders (MUL)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| MUL-01 | P2 | Configuration shall name an **orders folder** (`orders_dir`). Each manifest file in it is one order. | Test: a folder with three manifests gives three orders. |
| MUL-02 | P2 | A page at `/orders` shall **list all orders** with ID, P.O. number, customer, number of parts, status (not designed, designed, failed) and the time of the latest blueprint. | Test: the list matches the folder. |
| MUL-03 | P2 | Each order shall have a **stable URL** `/orders/<order-id>` showing its manifest and its latest blueprint. | Test: open the URL directly, in a new browser session. It shows the order. |
| MUL-04 | P2 | The user shall be able to **select several orders and process them at once**, producing one blueprint per order. | Demo. Test: select three, get three files. |
| MUL-05 | P2 | A **failure in one order shall not stop the others.** The failed order shows its reason and the rest complete. | Test: one invalid manifest among three. Two blueprints are produced and one error is shown. |
| MUL-06 | P2 | Orders processed together shall be **isolated**: each result is identical to processing that order alone. | Test: compare the batch design data to single runs. |
| MUL-07 | P2 | The list shall **update when files are added** to the orders folder, without restarting the server. | Test: add a file and reload the page. |
| MUL-08 | P2 | The user shall be able to **review any order at any time**, including after a restart. | Test: restart and open an old order URL. |
| MUL-09 | P2 | A batch of N orders shall finish within **N × the single-order limit of UI-08** (30 s each, so 150 s for five). Processing in parallel is allowed but not required. | Test: time a batch of five sample orders. |

## 12. Non-functional requirements (NFR)

| ID | Phase | Requirement | Verify |
|---|---|---|---|
| NFR-01 | P1 | **Testability.** The full automated suite shall run with **one command** and need no network, no browser and no manual step. | Test: run it on a clean checkout with the network off. |
| NFR-02 | P1 | The suite shall include an **end-to-end test** that loads the sample manifest through the real HTTP server and checks the reference scenario (Appendix B). | Test. |
| NFR-03 | P1 | The design, cost and checker components shall each have **unit tests** that cover every rule ID in this document at least once. | Inspect: a traceability report maps each rule ID to at least one test. |
| NFR-04 | P1 | The repository shall include **fixtures**: the three sample parts, and synthetic parts for boundary cases (very long, very heavy, tiny, cube, wrong scale, missing list). | Inspect. |
| NFR-05 | P1 | The application shall write a **structured log** of each run: order ID, steps, timings and failures. | Test: the log has an entry for every step of a run. |
| NFR-06 | P1 | **Security.** Paths from the manifest shall be confined (ORD-04). The page shall escape all text taken from the manifest. The server shall return no file outside the blueprint folder. | Test: a manifest part name with `<script>` is shown as text. Requests for `../` paths are refused. |
| NFR-07 | P1 | Errors shall be **specific and actionable** (name the file, part, field or key). | Inspect: every error fixture. |
| NFR-08 | P1 | A **README** shall explain setup, start, test, configuration and where blueprints go. | Demo: DEP-01. |
| NFR-09 | F | Pages and routes shall be **addressable by URL** and shall not rely on browser-only state, so that links in future alerts can open them. | Test: open `/orders/<id>` (P2) in a fresh session. |

## 13. Requirements deferred to later phases

Nothing below is built or tested yet. Each is listed so that the F requirements above have a reason.

- External order intake through an API (see ORD-10).
- Hosted access in the cloud, authentication and user accounts (DEP-05 to DEP-07).
- Cost alerts, and the cost threshold (CST-10). The threshold is deferred to phase 2 planning.
- Build-team accept, reject and flag with comments, and alerts on them.
- Notifications by text message and email, with links to orders (NFR-09).
- Delivery of blueprints beyond the local file system (BLP-15).
- Additional blueprint formats: dimensioned drawings and an interactive 3D view (BLP-16).
- Customer preference for parts per package (SPL-07).

## 14. Traceability to intent

| Intent | Covered by |
|---|---|
| Click a button, order loads, manifest shown | ORD-01, ORD-02, UI-02, UI-03 |
| Multiple parts with variable quantities from `suggested_quantities`, default 1 | ORD-06 |
| Parts loaded from files the manifest points to, not displayed | ORD-04, ORD-05, UI-04 |
| Compact, sturdy, liftable, secure | DES-15, DES-10, DES-08, DES-09, DES-07 |
| Wood structure and basic fasteners; cardboard only as inner packaging | DES-01, DES-02 |
| Each part bubble-wrapped and boxed on its own; foam fills every gap; packed sizes in the blueprint | DES-17, DES-18, DES-07, BLP-05, BLP-11, CST-11 |
| No fixed crate configurations | DES-13 |
| System decides splits, using fit and cost, limits per crate | SPL-01 to SPL-06 |
| Cost parameters, surcharges at over 6 ft and over 200 lb | CST-01 to CST-06 |
| Nothing hardcoded, single configuration file | CFG-01 to CFG-06 |
| Printable document blueprint with everything the build team needs | BLP-01 to BLP-14 |
| Blueprint saved to the local file system | BLP-13, BLP-14 |
| Phase 2: order list, order detail, batch processing | MUL-01 to MUL-09 |
| Same order model for file and future API | ORD-10 |
| Must be testable on a developer laptop | DEP-01 to DEP-03, NFR-01, NFR-02 |
| Will run in the cloud later | DEP-05 to DEP-07, A4, A5 |

## Appendix A — Initial configuration keys

All values are **placeholders** until Hadrian's shipper confirms the real ones. Units are part of the key name.

| Group | Key | Default |
|---|---|---|
| Runtime | `host`, `port` | `127.0.0.1`, `8080` |
| Runtime | `manifest_path` | path to the sample `parts.json` |
| Runtime | `blueprint_dir` | `./blueprints` |
| Runtime | `orders_dir` (P2) | `./orders` |
| Order | `po_number`, `customer` | `PO-ASSUMED-001`, `Assumed customer` |
| Order | `default_quantity_if_missing` | `1` |
| Cost | `currency` | `USD` |
| Cost | `material_cost_per_sqft` | `6.00` |
| Cost | `fastener_allowance_pct` | `5` |
| Cost | `labor_rate_per_hour`, `labor_minutes_per_piece` | `45.00`, `6` |
| Cost | `freight_rate_per_lb`, `dim_weight_divisor` | `0.45`, `139` (cubic inches per pound) |
| Cost | `oversize_length_ft`, `oversize_surcharge` | `6`, `150.00` |
| Cost | `overweight_lb`, `overweight_surcharge` | `200`, `200.00` |
| Design | *(retired: `part_clearance_mm`, `restraint_gap_mm`, replaced by `foam_min_wall_mm` and `max_free_gap_mm`, see Packaging)* | — |
| Design | `person_lift_max_kg` | `23` |
| Design | `fork_opening_min_height_mm`, `fork_opening_min_width_mm` | `100`, `200` |
| Design | `max_crate_gross_kg` | 0 = no cap (`"none"` also accepted) |
| Design | `max_waste_ratio` | `0.15` (waste beyond padding, DES-15(b), Q-22) |
| Materials | `lumber_catalog` | standard softwood sizes and plywood sheets, each with dimensions, density and allowable load |
| Materials | `wood_spec`, `fastener_types` | heat-treated ISPM-15 softwood; nails and screws |
| Packaging | `wrap_layers`, `wrap_thickness_mm`, `wrap_cost_per_m2`, `wrap_kg_per_m2` | `2`, `10`, `0.70`, `0.05` |
| Packaging | `box_wall_mm`, `box_max_part_kg`, `box_cost_per_m2`, `box_cost_per_box`, `box_kg_per_m2` | `7`, `30`, `2.00`, `2.00`, `0.75` (double-wall corrugated, ECT-48) |
| Packaging | `foam_type`, `foam_density_kg_m3`, `foam_cost_per_m3` | polyethylene 2.2 lb/ft³, `35`, `360.00` |
| Packaging | `foam_min_wall_mm`, `foam_min_block_mm`, `foam_cut_increment_mm`, `foam_oversize_mm`, `max_free_gap_mm`, `foam_only_max_kg` | `25`, `10`, `5`, `3`, `3`, `15` |
| Packaging | `pack_minutes_per_part`, `foam_minutes_per_block` | `5`, `2` |

## Appendix B — Reference scenario (the sample order)

The sample `parts.json` with every suggested quantity as an order line. Used by UI-02, UI-03, NFR-02 and others.

| Part | Quantity lines | Parts | Mass each | Mass |
|---|---|---|---|---|
| PART-001 Machined steel bracket (360 × 220 × 258 mm) | ×1, ×4, ×8 | 13 | 21.5 kg | 279.5 kg |
| PART-002 Long steel shaft (1530 × 172 × 172 mm) | ×1, ×2, ×4 | 7 | 27.0 kg | 189.0 kg |
| PART-003 Irregular aluminum housing (435 × 445 × 254 mm) | ×1, ×4, ×8 | 13 | 11.8 kg | 153.4 kg |
| **Order total** | **9 lines** | **33** | | **621.9 kg** |

Checked facts: the GLB bounds of all three sample parts equal `dimensions_mm` exactly (meters × 1000). None of the GLBs has node transforms.

## Appendix C — Questions for the product owner

These do not block phase 1, because each has a placeholder default in configuration. They need real answers before the numbers are trusted.

1. The real values for the cost placeholders in Appendix A (material rate, freight rate, labor, surcharge amounts).
2. A hard maximum crate gross weight (forklift or shipper limit) if there is one.
3. The lumber catalog Hadrian actually stocks and its allowable loads.
4. Whether the 30 s time target (UI-08) is acceptable.
5. ~~Whether the 0.60 void ratio (DES-15) is acceptable.~~ Answered (Q-22, log #67): at most 15% waste beyond the required padding (`max_waste_ratio`).
6. The one-person lift cutoff `person_lift_max_kg` (DES-08, DES-09). The intent calls it an assumption to confirm *(default: 23 kg)*.
7. Real prices, densities and box ratings for bubble wrap, cardboard boxes and foam (Appendix A, Packaging).
8. The mass above which a packed part also needs wooden blocking, not just foam (`foam_only_max_kg`, DES-07).
