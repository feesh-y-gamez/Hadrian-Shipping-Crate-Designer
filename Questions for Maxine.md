# Questions for Maxine

Questions Claude raised while building. Each one says where it came from (the build log entry: [Planning_Build_LOG.md](Planning_Build_LOG.md) for #1–#28, [Phase_1_BUILD_LOG.md](Phase_1_BUILD_LOG.md) from #29) and the default Claude is using until you answer.

**Status:** Open · Answered · Withdrawn

---

<a id="q-1"></a>
## Q-1 — "Adapt to shape, not just a bounding box"

- **Status:** **Answered** (2026-12-12, [Log #5](Planning_Build_LOG.md#entry-5))
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** intent.md (success criteria) says the design "has to adapt to shape and not just to a bounding box". requirements.md (A3) packs each part as its **bounding box**, because the meshes are approximate and may overlap. Which do you want?
  - (a) **Bounding box** packing, where "adapt to shape" means 90° orientation, mixed packing and per-part restraint. intent.md gets reworded to match.
  - (b) **Shape-aware** design, for example cradles or blocking cut to the part's real profile. This needs new requirements and adds work.
- **Answer:** (a) bounding box. intent.md's success criteria are reworded to match. Maxine added that each part needs its own individual packaging, which is tracked as [Q-9](#q-9).

<a id="q-2"></a>
## Q-2 — DES-04 clearance vs. support and restraint

- **Status:** Open (change already made, please confirm)
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** DES-04 required 25 mm clearance from the *floor structure*, but DES-06 requires every part to *rest on* crate structure. It also required 25 mm from walls, while DES-07 requires a restraint within 25 mm. I reworded DES-04 so that **support and restraint members (bearers, cradles, blocking, hold-downs) are exempt**, and the clearance applies to wall panels, the floor deck, the lid and other parts. OK?
- **Default:** the reworded DES-04.

<a id="q-3"></a>
## Q-3 — Is `material` a required manifest field?

- **Status:** Open (change already made, please confirm)
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** The page must show each part's **material** (UI-02), but the manifest validation (ORD-03) didn't require `material`. I added `material` to the required fields in ORD-03. Should it be required, so a manifest without it is rejected, or optional and shown as "unknown"? Also, `density_kg_m3` is in `parts.json` but nothing uses it (mass comes from `mass_kg`, ORD-09). Should it stay optional and display-only?
- **Default:** `material` required. `density_kg_m3` optional and unused.

<a id="q-4"></a>
## Q-4 — Supported developer platforms

- **Status:** Open (change already made, please confirm)
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** DEP-01 said "macOS and Linux", but this laptop runs Windows 11. I added **Windows**. Are all three required?
- **Default:** Windows, macOS and Linux.

<a id="q-5"></a>
## Q-5 — How to test "prints cleanly to PDF" (BLP-01)

- **Status:** Open
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** Rendering to PDF in an automated test needs either WeasyPrint, which on Windows needs the GTK runtime, or a headless browser, which conflicts with NFR-01 ("no browser"). Is it OK for this test to be **skipped when WeasyPrint isn't installed**, with a manual print check in Chrome as the fallback?
- **Default:** skip-if-missing plus a manual Demo.

<a id="q-6"></a>
## Q-6 — Should the sync also cover the original PDF brief?

- **Status:** Open
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** I checked requirements.md against intent.md only. `Shipping Crate Designer.pdf` (presumably the original brief) was **not** read. Should intent.md also be checked against it?
- **Default:** no; intent.md is treated as the source of truth.

<a id="q-7"></a>
## Q-7 — The `maxine_rosa_Builder_part1/` copy

- **Status:** Open
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** This folder and its `.zip` hold an older copy of intent.md, requirements.md and requirement_notes. The root requirements.md is newer and has now been edited again. Should the folder stay as a frozen snapshot, be updated, or be removed?
- **Default:** leave it untouched as a snapshot. Only the root files are live.

<a id="q-8"></a>
## Q-8 — Does phase 1 need an "approve" action?

- **Status:** Open
- **Raised in:** [Log #2](Planning_Build_LOG.md#entry-2)
- **Question:** intent.md says the shipping manager wants to "trust it, approve it", but the phase 1 loop only says "reviews it" and the requirements have no approve button. Is review-only correct for phase 1?
- **Default:** review only. Approval comes with the build-team loop in a later phase.

<a id="q-9"></a>
## Q-9 — What form should each part's "individual packaging" take?

- **Status:** **Answered, pending [Q-10](#q-10).** Maxine's answer (2026-12-12, [Log #10](Planning_Build_LOG.md#entry-10)): the wood options cost too much, so each part gets **bubble wrap + its own cardboard box**. All options are compared in [cost-considerations.md](cost-considerations.md).
- **Raised in:** [Log #5](Planning_Build_LOG.md#entry-5)
- **Context:** Each part must be individually packaged so parts cannot damage each other. The current requirements already keep 25 mm between parts (DES-04) and restrain each part in all six directions (DES-07), but nothing physical separates them. Intent also says wood only, no cardboard, and foam/bubble wrap not modeled.
- **Question:** Which of these?
  - (a) **Wooden compartments.** Plywood dividers, full height, between every part inside the shared crate, so each part sits in its own cell. Cheapest wood-only option, and crates stay compact.
  - (b) **Inner wooden boxes.** Each part goes in its own small plywood box, and those boxes are packed into the outer crate. The most protective option, but it costs more lumber, labor and weight, and makes the crate larger.
  - (c) **Wrap or bag per part** (e.g. VCI bag or stretch wrap). The blueprint just lists it as a step; it isn't modeled as structure. Can be combined with (a) or (b).
  - Also: do **identical small parts** (e.g. eight brackets) each need their own cell, or can several share one?
- **Default until answered:** (a) a compartment per part, plus (c) listed as a blueprint step without cost.
- **Analysis** ([Log #7](Planning_Build_LOG.md#entry-7)). The GLBs were measured, and option costs estimated at the placeholder rates:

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

- **Status:** **Answered** (2026-12-13, [Log #24](Planning_Build_LOG.md#entry-24)). Yes: cardboard wraps each part, with bubble wrap inside around the part, and **foam shaped to fill every gap** in the crate. The blueprint must use each part's real wrapped size and specify the foam. intent.md, requirements.md (DES-17, DES-18, CST-11) and spec.md are updated. The sign-off sub-question wasn't answered; Maxine's decision is taken as final.
- **Raised in:** [Log #10](Planning_Build_LOG.md#entry-10)
- **Context:** Maxine chose bubble wrap + a cardboard box per part ([Q-9](#q-9)). intent.md lists two **hard constraints from the brief** that this breaks: *"Cardboard is not an option"* and *"Disposable packing (foam, bubble wrap) is not modeled"*. See [cost-considerations.md §5](cost-considerations.md#5-conflict-with-intentmd).
- **Question:** Is it OK to reword them like this?
  1. Cardboard is allowed **only as inner, per-part packaging inside a wooden crate**. Every order still ships in a wooden crate.
  2. Bubble wrap and cardboard are **modeled**: their size, weight and cost are part of the design.

  Also, does this need sign-off from the shipping expert (Pranav) or the customer, since the rule came from the brief?
- **Default until answered:** no change to intent.md or requirements.md. If yes, apply the changes in [cost-considerations.md §7](cost-considerations.md#7-what-changes-if-d-is-chosen).

<a id="q-11"></a>
## Q-11 — Is foam alone enough to hold the heavy steel parts?

- **Status:** Answered by data ([Log #25](Planning_Build_LOG.md#entry-25)): Maxine asked whether any part in parts.json is over 15 kg. Two are: the bracket (21.5 kg) and the shaft (27.0 kg). The housing is 11.8 kg. So blocking stays in phase 1, with the default of 15 kg. Refinements go to [phase-2-intent-considerations.md](phase-2-intent-considerations.md). Full compartments: see [Q-13](#q-13).
- **Raised in:** [Log #24](Planning_Build_LOG.md#entry-24)
- **Context:** Foam now fills every gap (DES-18). For heavy parts, foam alone can compress and let the part shift under braking or a drop.
- **Question:** Should packed parts above a mass limit also get **wooden blocking** on their four sides, and a hold-down over the top foam? With the default limit of 15 kg, the 21.5 kg brackets and 27 kg shafts would get blocking, and the 11.8 kg housings would rely on foam alone.
- **Default until answered:** yes, with `foam_only_max_kg` = 15 kg (DES-07).

<a id="q-12"></a>
## Q-12 — Packaging materials and prices

- **Status:** Suggested defaults adopted ([Log #25](Planning_Build_LOG.md#entry-25)). Maxine wasn't sure and asked for a suggestion from a web search. Real Hadrian supplier prices are still welcome.
- **Raised in:** [Log #24](Planning_Build_LOG.md#entry-24)
- **Question:** Which bubble wrap, box grade and foam does Hadrian actually use or buy, and at what price?
- **Default until answered:** 2 layers of bubble wrap (10 mm per side, $0.60/m²); double-wall corrugated boxes (7 mm wall, rated 30 kg, $1.50/m² + $2/box); polyethylene foam (30 kg/m³, $250/m³). All are placeholders in config (requirements Appendix A, Packaging).

- **Suggestion (log #25, from a web search on 2026-12-13; US list prices, small quantities):**

  | Material | Suggested product | Price found | Config default |
  |---|---|---|---|
  | Bubble wrap | 1/2" (large) barrier bubble, 24" × 250' perforated roll (Uline S-3931P / S-308P, QPS BBL-25024-P) | QPS $32.00 per roll (46.5 m²) ≈ **$0.69/m²** | `wrap_cost_per_m2` 0.60 → **0.70**. 2 layers of 1/2" bubble ≈ 10 mm per side, so `wrap_thickness_mm` stays 10. |
  | Box | Double-wall corrugated RSC, **ECT-48** (≈ 275 lb test). UPS guidance for a 275 lb double-wall box is up to 80 lb (36 kg). The 500 lb grade goes to 140 lb (64 kg). | PackagingPrice.com 24×24×24" ECT-48, $80.24 per 10 = **$8.02 per box** (≈ 3 m² of board) | `box_cost_per_m2` 1.50 → **2.00** (+ $2.00 per box ≈ $8 for that box). `box_max_part_kg` 30 stays: it is under the 36 kg rating. |
  | Foam | Polyethylene plank, **2.2 lb/ft³ (35 kg/m³)**, e.g. Ethafoam 220. Firmer than 1.7 lb, and suited to heavy parts. | BGR 48×108×2" plank, $302.30 for 5 ≈ $60 per plank (6 ft³) ≈ **$356/m³** | `foam_density_kg_m3` 30 → **35**; `foam_cost_per_m3` 250 → **360**. |

  Sources: qps4u.com (BBL-25024-P), uline.com (S-3931P, S-308P, S-20991, S-14235), packagingprice.com (24×24×24 double-wall, bundle of 10), store.packbgr.com (2.2 lb PE plank). Prices change. Treat them as order-of-magnitude placeholders until Hadrian gives its own.

<a id="q-13"></a>
## Q-13 — Full wooden compartments for the heavy parts?

- **Status:** Answered ([Log #26](Planning_Build_LOG.md#entry-26)): Maxine chose to keep cardboard + foam + wooden blocking for the heavy parts ("Yes, write the plan"). No full compartments and no shaft saddles in phase 1. Both are kept as ideas in [phase-2-intent-considerations.md](phase-2-intent-considerations.md).
- **Raised in:** [Log #25](Planning_Build_LOG.md#entry-25)
- **Context:** Maxine asked, "so we probably must consider the wood compartments idea yes? given the weight of these things". 20 of the 33 parts are over 15 kg (13 brackets at 21.5 kg, 7 shafts at 27.0 kg). Phase 1 already gives each of them **wooden blocking** on four sides, screwed to the deck, plus a hold-down (DES-07). In effect each heavy box sits in an open wooden cell made of cleats. Full plywood compartments (option A in [cost-considerations.md](cost-considerations.md)) add ≈ $1,010 and ≈ 56 kg, and would duplicate what the boxes and foam already do.
- **Question:** Is cleat-style blocking enough, or should heavy parts get (a) full plywood compartments, or (b) wooden saddles for the 1.57 m shafts only (option E, ≈ +$220)?
- **Default until answered:** cleat blocking + hold-down for units over 15 kg, as DES-07 says now. No full compartments.

<a id="q-14"></a>
## Q-14 — Numbering in the new phase 1 log

- **Status:** Open
- **Raised in:** [Log #29](Phase_1_BUILD_LOG.md#entry-29)
- **Context:** The build log was split: `Planning_Build_LOG.md` (#1–#28) and the new `Phase_1_BUILD_LOG.md`.
- **Question:** Should the phase 1 log continue the numbering (#29, #30, …) or restart at #1?
- **Default until answered:** continue at #29, so every "Log #n" link stays unique across both files (CLAUDE.md: numbering never restarts).

<a id="q-15"></a>
## Q-15 — Compactness baseline stands long parts on end

- **Status:** Open
- **Raised in:** [Log #34](Phase_1_BUILD_LOG.md#entry-34)
- **Context:** DES-15(a) says each crate's interior must be no larger than a baseline: one row of boxes, each in its **smallest-footprint** orientation. For the shaft that means standing the 1.6 m box on end. The spec also says the packer prefers the **lowest** height (stable, low centre of gravity). For the sample order the two rules disagree: lying-down layouts are 5–10 % larger than the baseline.
- **Question:** Keep DES-15(a) as written, even if it sometimes stands parts on end? Or define the baseline with each box lying in its lowest-height orientation?
- **Default until answered:** follow DES-15(a) as written. The packer gets the baseline and all orientations as candidates and never picks one larger than the baseline.
- **Update (log #36), now that the default is in the code:** the sample crates became long single rows. The bracket crate is 3.6 m × 0.34 m, the housing crate 3.8 m × 0.52 m, and the 7 shafts **stand on end** in a crate 1.6 m tall and 0.32 m wide. That meets every requirement, but it looks top-heavy and awkward to handle. **Recommendation:** change DES-15(a) so the baseline uses each box's **lowest-height** orientation, or replace it with a void-ratio limit only. That needs your approval, because it changes a requirement.

<a id="q-16"></a>
## Q-16 — Blocking for heavy boxes in the middle of a group

- **Status:** Open
- **Raised in:** [Log #34](Phase_1_BUILD_LOG.md#entry-34)
- **Context:** DES-07 says every box over 15 kg gets wooden blocking on its four sides. In a tight grid, inner boxes touch other boxes on some sides. The prototype only blocks round the outside of the group.
- **Question:** Is box-to-box contact inside a blocked group enough, or should every heavy box have its own wooden blocking (which needs room between the boxes)?
- **Default until answered:** follow DES-07 as written: blocking on all four sides of every heavy box.
