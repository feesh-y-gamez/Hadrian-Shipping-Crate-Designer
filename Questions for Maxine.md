# Questions for Maxine

Questions Claude raised while building. Each one says where it came from (the [BUILD_LOG.md](BUILD_LOG.md) entry) and the default Claude is using until you answer.

**Status:** Open · Answered · Withdrawn

---

<a id="q-1"></a>
## Q-1 — "Adapt to shape, not just a bounding box"

- **Status:** **Answered** (2026-12-12, [Log #5](BUILD_LOG.md#entry-5))
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** intent.md (success criteria) says the design "has to adapt to shape and not just to a bounding box". requirements.md (A3) packs each part as its **bounding box**, because the meshes are approximate and may overlap. Which do you want?
  - (a) **Bounding box** packing, where "adapt to shape" means 90° orientation, mixed packing and per-part restraint. intent.md gets reworded to match.
  - (b) **Shape-aware** design, for example cradles or blocking cut to the part's real profile. This needs new requirements and adds work.
- **Answer:** (a) bounding box. intent.md's success criteria are reworded to match. Maxine added that each part needs its own individual packaging, which is tracked as [Q-9](#q-9).

<a id="q-2"></a>
## Q-2 — DES-04 clearance vs. support and restraint

- **Status:** Open (change already made, please confirm)
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** DES-04 required 25 mm clearance from the *floor structure*, but DES-06 requires every part to *rest on* crate structure. It also required 25 mm from walls, while DES-07 requires a restraint within 25 mm. I reworded DES-04 so that **support and restraint members (bearers, cradles, blocking, hold-downs) are exempt**, and the clearance applies to wall panels, the floor deck, the lid and other parts. OK?
- **Default:** the reworded DES-04.

<a id="q-3"></a>
## Q-3 — Is `material` a required manifest field?

- **Status:** Open (change already made, please confirm)
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** The page must show each part's **material** (UI-02), but the manifest validation (ORD-03) didn't require `material`. I added `material` to the required fields in ORD-03. Should it be required, so a manifest without it is rejected, or optional and shown as "unknown"? Also, `density_kg_m3` is in `parts.json` but nothing uses it (mass comes from `mass_kg`, ORD-09). Should it stay optional and display-only?
- **Default:** `material` required. `density_kg_m3` optional and unused.

<a id="q-4"></a>
## Q-4 — Supported developer platforms

- **Status:** Open (change already made, please confirm)
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** DEP-01 said "macOS and Linux", but this laptop runs Windows 11. I added **Windows**. Are all three required?
- **Default:** Windows, macOS and Linux.

<a id="q-5"></a>
## Q-5 — How to test "prints cleanly to PDF" (BLP-01)

- **Status:** Open
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** Rendering to PDF in an automated test needs either WeasyPrint, which on Windows needs the GTK runtime, or a headless browser, which conflicts with NFR-01 ("no browser"). Is it OK for this test to be **skipped when WeasyPrint isn't installed**, with a manual print check in Chrome as the fallback?
- **Default:** skip-if-missing plus a manual Demo.

<a id="q-6"></a>
## Q-6 — Should the sync also cover the original PDF brief?

- **Status:** Open
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** I checked requirements.md against intent.md only. `Shipping Crate Designer.pdf` (presumably the original brief) was **not** read. Should intent.md also be checked against it?
- **Default:** no; intent.md is treated as the source of truth.

<a id="q-7"></a>
## Q-7 — The `maxine_rosa_Builder_part1/` copy

- **Status:** Open
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** This folder and its `.zip` hold an older copy of intent.md, requirements.md and requirement_notes. The root requirements.md is newer and has now been edited again. Should the folder stay as a frozen snapshot, be updated, or be removed?
- **Default:** leave it untouched as a snapshot. Only the root files are live.

<a id="q-8"></a>
## Q-8 — Does phase 1 need an "approve" action?

- **Status:** Open
- **Raised in:** [Log #2](BUILD_LOG.md#entry-2)
- **Question:** intent.md says the shipping manager wants to "trust it, approve it", but the phase 1 loop only says "reviews it" and the requirements have no approve button. Is review-only correct for phase 1?
- **Default:** review only. Approval comes with the build-team loop in a later phase.

<a id="q-9"></a>
## Q-9 — What form should each part's "individual packaging" take?

- **Status:** **Answered, pending [Q-10](#q-10).** Maxine's answer (2026-12-12, [Log #10](BUILD_LOG.md#entry-10)): the wood options cost too much, so each part gets **bubble wrap + its own cardboard box**. All options are compared in [cost-considerations.md](cost-considerations.md).
- **Raised in:** [Log #5](BUILD_LOG.md#entry-5)
- **Context:** Each part must be individually packaged so parts cannot damage each other. The current requirements already keep 25 mm between parts (DES-04) and restrain each part in all six directions (DES-07), but nothing physical separates them. Intent also says wood only, no cardboard, and foam/bubble wrap not modeled.
- **Question:** Which of these?
  - (a) **Wooden compartments.** Plywood dividers, full height, between every part inside the shared crate, so each part sits in its own cell. Cheapest wood-only option, and crates stay compact.
  - (b) **Inner wooden boxes.** Each part goes in its own small plywood box, and those boxes are packed into the outer crate. The most protective option, but it costs more lumber, labor and weight, and makes the crate larger.
  - (c) **Wrap or bag per part** (e.g. VCI bag or stretch wrap). The blueprint just lists it as a step; it isn't modeled as structure. Can be combined with (a) or (b).
  - Also: do **identical small parts** (e.g. eight brackets) each need their own cell, or can several share one?
- **Default until answered:** (a) a compartment per part, plus (c) listed as a blueprint step without cost.
- **Analysis** ([Log #7](BUILD_LOG.md#entry-7)). The GLBs were measured, and option costs estimated at the placeholder rates:

  | Part | What the geometry shows | Main risk |
  |---|---|---|
  | PART-001 steel bracket, 21.5 kg | Metal fills only ~13% of its box (ribs and bosses) | Steel-on-steel dents and scratches on machined faces; 4140 rusts |
  | PART-002 steel shaft, 27 kg, 1.53 m | Stepped: Ø172 collar, Ø100–142 journals | Rolling, end-to-end movement, and damage to the journals |
  | PART-003 aluminium housing, 11.8 kg | Metal fills only ~9% of its box; thin walls, open top | Most fragile: soft walls dent, and debris gets into the cavity |

  | Option | Extra pieces per part | Extra weight per part | Extra cost, whole sample order | Extra weight, whole order |
  |---|---|---|---|---|
  | (a) compartments | 3 | 1–3 kg (6–13% of the part) | **≈ $1,010** | **≈ 56 kg** |
  | (b) inner boxes | 18 | 8–19 kg (40–108% of the part) | **≈ $6,700** | **≈ 400 kg (+65% on 622 kg)** |

  Inner boxes would add about as much weight as the housings themselves, push more crates over the 200 lb surcharge, and add roughly 55 labor-hours.
- **Recommendation:** (a) compartments, tuned per part, plus (c) a wrap:
  - **Bracket:** its own cell, with plywood dividers and blocking. Bag it in VCI (anti-corrosion) film.
  - **Shaft:** one notch per shaft in V-notched **saddle boards** at two shoulders, so the notches are the individual cells. The Ø172 collar butts against a saddle to stop end-to-end movement. A notched hold-down cleat goes over each saddle. VCI bag.
  - **Housing:** its own cell with dividers on all four sides. It stands **upright on its base** (open side up). The hold-down presses on the flanges, never the thin walls. Stretch-wrap or bag it so nothing gets into the cavity.
  - **One part per cell**, including identical parts.
  - The wrap/bag goes in the blueprint as a step, with an optional `wrap_cost_per_part` placeholder in config (default $0) so cost can include it later.
- **Needs your OK:** recommendation (a)+(c) as above, or inner boxes for the housing only (+≈ $210 and +13 kg each) if its finish is cosmetically critical.

<a id="q-10"></a>
## Q-10 — Can cardboard and bubble wrap be used *inside* the wooden crate?

- **Status:** Open (**blocking**: requirements and spec wait on this)
- **Raised in:** [Log #10](BUILD_LOG.md#entry-10)
- **Context:** Maxine chose bubble wrap + a cardboard box per part ([Q-9](#q-9)). intent.md lists two **hard constraints from the brief** that this breaks: *"Cardboard is not an option"* and *"Disposable packing (foam, bubble wrap) is not modeled"*. See [cost-considerations.md §5](cost-considerations.md#5-conflict-with-intentmd).
- **Question:** Is it OK to reword them like this?
  1. Cardboard is allowed **only as inner, per-part packaging inside a wooden crate**. Every order still ships in a wooden crate.
  2. Bubble wrap and cardboard are **modeled**: their size, weight and cost are part of the design.

  Also, does this need sign-off from the shipping expert (Pranav) or the customer, since the rule came from the brief?
- **Default until answered:** no change to intent.md or requirements.md. If yes, apply the changes in [cost-considerations.md §7](cost-considerations.md#7-what-changes-if-d-is-chosen).
