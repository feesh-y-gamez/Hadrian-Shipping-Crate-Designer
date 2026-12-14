# Shipping Crate Designer — Intent

## Purpose

Hadrian manufactures precision metal parts. Once a part is made and inspected, it has to be shipped, and heavy or large parts go in custom wooden crates. Today there is no system for this. Someone has to look at the part's geometry, weight and quantity and work out a crate by hand.

**Shipping Crate Designer takes a customer order and produces a reviewable, buildable blueprint for the wooden crate(s) that will ship it.** The design comes from the parts in the order, not from a fixed catalog of crate sizes.

## Who it is for

| Role | Who | What they need |
|---|---|---|
| **Shipping manager** (primary user) | Pranav. Shipping expert, no strong opinions about software. | See an order, see the proposed crate, trust it, approve it. Minimal clicking. |
| **Crate build team** (secondary user) | The people who build the crate. | A blueprint they can follow exactly. Later, a way to accept or flag it. |

The shipping manager is also the person who reviews orders and gets alerts. The notes' "Software Manager" is the same person.

## The problem in one line

A P.O. arrives that says "100 of part X". The system has to get from there to a blueprint the build team can build, with no one measuring a part by hand.

## What a good crate is

Every design is judged against four requirements from the shipping expert:

1. **Compact.** We pay the freight, so smaller and lighter is cheaper.
2. **Sturdy and robust.** It survives handling and transport.
3. **Liftable.** It can be moved by a person or a forklift, as its weight requires.
4. **Secure.** Every part is held in place and can't shift, rattle or collide.

Hard constraints from the brief:

- The crate **structure** is made **entirely of wood and basic fasteners** (nails, screws). No metal brackets.
- **Every order ships in a wooden crate**, however small the parts. Cardboard is never the outer shipping package.
- **Each part is individually packaged:** wrapped in **bubble wrap**, then put in **its own cardboard box**. No part can touch or damage another. *(Decided by Maxine: Q-9, Q-10.)*
- **Foam blocks, cut to size, fill every gap** in the crate around the boxed parts, so nothing can shift or roll in transit.
- Packing materials are **modeled**. Each boxed part's real size, the foam needed, and their weight and cost are part of the design.
- Crate size is **not bounded by inventory**. We can build any size.
- **Flexibility:** no fixed crate configurations. A crate may hold one part, four identical parts, or a whole batch. The design adapts to the geometry, count and weight.

## How it works (the core loop)

1. **An order comes in** as a manifest. An order has **multiple parts**, each with its own quantity, from a P.O.
2. **The system interprets the parts.** It uses each part's 3D model (GLB), dimensions, mass and material, plus the quantity ordered. The models are inputs to the design and are not shown to the user.
3. **It designs the crate(s)** that are compact, sturdy, liftable and secure for that order. It decides how many crates and how many parts go in each (see "Splitting an order into crates").
4. **It outputs a blueprint** the build team can follow, with the crate's cost and weight stated.
5. **The shipping manager reviews it.**
6. *(Later phases)* The build team accepts or flags it, and the shipping manager is alerted when something needs attention.

## Phased delivery

The product is built in phases. Each phase must work end to end before the next begins.

### Phase 1 — One order, one blueprint (local, no connectivity)

> Click a button in the web page. The order file loads automatically. The page shows the parts manifest for that one order, then produces a build blueprint we can review.

- A single web page, running locally.
- One button loads the order manifest, `parts.json`, automatically. There is no file picker or setup for the user. The manifest points to the other files it needs (the GLB models), and the system loads those too.
- **One click gives a complete result, with no choices to make.** The user does not pick quantities. They come from the manifest.
- **Quantities come from `suggested_quantities`.** Each part's entry in `parts.json` lists its quantities, and **every value in the list becomes an order line**. For example, PART-001 with `[1, 4, 8]` gives order lines of ×1, ×4 and ×8. A part with no `suggested_quantities` gets one line of ×1.
- The page displays the order's **parts manifest**: each part, its quantity, weight and dimensions. An order contains **multiple parts with variable quantities**.
- The page does **not** display the loaded 3D models. They are inputs to the blueprint only.
- The system designs the crate(s) and outputs **one blueprint**, which the user can review.
- Blueprints are saved to the **local file system**.
- Cost is estimated and shown. Weight is shown.
- **No** external connectivity, accounts, alerts or build-team feedback.
- The blueprint is a **printable document**.
- **Left out for now:** the three sample formats for the build team to choose from.

### Phase 2 — Many orders

- A **list of order manifests**.
- Click one order to see its manifest and its blueprint.
- **Process multiple orders at once** and get multiple blueprints.
- Blueprints are still written to the local file system.

### Later phases (direction, not commitment)

These shape how phases 1–2 are built, but are not built yet.

- **Blueprint format options.** The three sample formats (printable document, dimensioned drawings, interactive 3D view) are left out for now. Later, sample them and let the build team choose.
- **External order intake.** An API endpoint so other systems can upload order manifests at will. Phase 1's file loader and the future API must feed the *same* internal order model, so adding the API changes nothing downstream.
- **Hosted access.** No install. The shipping manager opens a URL to see all orders, or a specific order URL.
- **Cost alerts.** The shipping manager is alerted when a proposed blueprint exceeds a cost threshold.
- **Build-team loop.** The build team can accept, reject or flag a blueprint with comments. The shipping manager is alerted when that happens.
- **Notifications by text message and email.** Each alert links straight to the order, with the build team's and fulfilment's comments.
- **Delivering blueprints** to the build team beyond the local file system.

## Key concepts

- **Order.** A P.O. converted to a manifest: several parts, each with a quantity, plus the customer's packaging preference (see below).
- **Part.** Identified by ID, with a 3D model, dimensions, material, density and mass. Masses are supplied values and are not inferred from mesh volume.
- **Crate design.** The crate's geometry, how the parts are arranged and held inside, and how the crate is lifted. It is generated from the order.
- **Blueprint.** The deliverable: everything the build team needs to build the crate. It is the product's main output.

## Splitting an order into crates

An order may ship in one crate or several. Three inputs decide this, and none of them wins automatically:

1. **Customer preference.** A customer may want *X parts per package*. **In phase 1 there is no customer preference and the system decides the split.** A customer preference becomes an input in a later phase.
2. **Best-fit configuration.** The arrangement of parts that packs most compactly and securely in a crate.
3. **Overall cost.** Total packaging plus freight cost across all crates, including the oversize and overweight surcharges below.

In phase 1 the system chooses the split from best fit and overall cost, within the per-crate limits. Once customer preference exists, the design should follow it where it can, and show the cost impact when it makes the shipment more expensive than the best-fit alternative.

## What the blueprint must contain

A person who has never seen the order should be able to build the crate from the blueprint alone.

- Order and part identification, with a revision or timestamp so the blueprint can be traced to its order.
- Overall crate dimensions and gross shipping weight.
- Views of the crate and of how the boxed parts and foam sit inside it. Parts appear only as simple outlines or envelopes, never as the loaded meshes.
- A **cut list**: every piece of lumber, with its dimensions and quantity.
- A **packing list**: for each part, its **wrapped and boxed size**, the box to use and the bubble wrap needed. Also a **foam cut list**: every foam block, with its size and where it goes.
- A **fastener schedule**: type, size, count and placement.
- **Assembly steps.**
- How the parts are **secured**, and how the crate is **lifted** (fork openings, handling points).
- The **estimated cost**, and the **assumptions** behind it.

**Format.** Phase 1 produces a **printable document**: the cut list, fastener schedule, assembly steps and views above, laid out so the build team can print it and work from the paper copy. Dimensioned drawings and an interactive 3D view are left out for now.

## Assumptions

The notes allow us to choose a wood specification and to assume cost parameters. These are working defaults, approved as placeholders until Hadrian's real shipper limits arrive.

### The rule: nothing is hardcoded

**No assumed value is hardcoded in the application.** Every default for missing order details and every cost parameter lives as a named constant in a **single configuration file** that the application reads. Changing a default, a rate or a shipper limit means editing that file and nothing else. The blueprint states which values it used, so a reader can tell what was assumed.

### The default values

**Order defaults** (what `parts.json` doesn't supply):

- `parts.json` supplies part IDs, models, materials, masses, dimensions and suggested quantities.
- If a part's entry has **no `suggested_quantities`**, assume a quantity of **1**.
- P.O. number and customer come from the configuration file and are labeled as assumed.

**Cost and limits:**

- **Packaging material cost:** priced **per square foot** of crate material. The rate is a placeholder.
- **Oversize and overweight surcharges:** a crate **over 6 ft long** or **over 200 lb** incurs extra cost. The limits apply **per crate**, not to the whole shipment. Each threshold is its own surcharge, and the surcharge amounts are placeholders. Both limits will change once the shipper confirms the real ones.
- **Freight:** a rate by weight and volume. It is a placeholder.
- **Labor estimate and fastener allowance:** placeholders.
- **Lift rule:** a crate that one person can lift needs handholds. Anything heavier is designed for a forklift, on skids with fork entry gaps. The weight cutoff is an assumption to confirm.

**Materials:**

- **Wood:** heat-treated, ISPM-15-compliant softwood (pine or spruce) in standard lumber sizes. Plywood for panels where useful. *(Approved.)*
- **Fasteners:** nails and screws only.
- **Inner packaging:** bubble wrap around each part, a double-wall cardboard box per part rated for its mass, and polyethylene foam blocks cut to fill the gaps. Thicknesses, ratings, densities and prices are placeholders in the configuration file.

## Non-goals

- Certified engineering analysis (stress, vibration, drop testing). We want a thoughtful, practical design, not a stamped one.
- Cardboard as the outer shipping package. Cardboard is used only for the inner per-part boxes.
- Custom-moulded or contoured foam. Foam is cut as rectangular blocks.
- Manufacturing-grade CAD. The GLB meshes are approximate and may contain overlapping bodies.
- Accounts, permissions and multi-tenant concerns, until the hosted phase.

## What success looks like

**Phase 1 is successful when** the shipping manager can click one button and, within a short time, see an order's parts and a blueprint they would be comfortable handing to the build team. This must hold for the order built from the three sample parts, with every suggested quantity as an order line (PART-001 ×1/4/8, PART-002 ×1/2/4, PART-003 ×1/4/8), so the crates range from a single part to a mixed batch. The set includes a 1.5 m shaft and an irregular housing, so the design has to adapt to each part's size, proportions and orientation. Parts are packed as their **bounding boxes**, because the meshes are approximate. Nothing rectangular is **ever shipped standing on end**: not a part's box and not a crate. Each crate is a rectangular wooden box sized to the best arrangement of those boxes.

**Overall, the product is successful when** the shipping manager no longer designs crates by hand, the build team builds from the blueprint without questions, and crate cost and freight stay low without compromising protection.

## Open questions

**Resolved**

- Order manifest: `parts.json` is the manifest, and it points to the files it needs. An order has multiple parts with variable quantities.
- Which file the button loads: `parts.json`. Phase 2 turns this into a list of manifests.
- Order quantities: the user doesn't pick them. Every value in a part's `suggested_quantities` becomes an order line. With no list, the quantity is 1. Anything else missing comes from the configuration file.
- Splitting orders: in phase 1 the system decides, from best fit and overall cost. Customer preference (parts per package) comes later.
- Wood and cost assumptions are approved as placeholders, with the surcharge limits above. All of them live in the configuration file.
- Blueprint format: a printable document in phase 1. The three sample formats are left out for now.
- Missing `suggested_quantities`: assume 1.
- Shipper limits (6 ft, 200 lb): apply per crate.

**Deferred to phase 2**

- **Alert threshold.** What total cost is "too much" for a blueprint?

**Still open**

None for phase 1.
