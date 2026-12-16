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

- **Status:** Answered (log #47)
- **Raised in:** [Log #34](Phase_1_BUILD_LOG.md#entry-34)
- **Context:** DES-15(a) says each crate's interior must be no larger than a baseline: one row of boxes, each in its **smallest-footprint** orientation. For the shaft that means standing the 1.6 m box on end. The spec also says the packer prefers the **lowest** height (stable, low centre of gravity). For the sample order the two rules disagree: lying-down layouts are 5–10 % larger than the baseline.
- **Question:** Keep DES-15(a) as written, even if it sometimes stands parts on end? Or define the baseline with each box lying in its lowest-height orientation?
- **Default until answered:** follow DES-15(a) as written. The packer gets the baseline and all orientations as candidates and never picks one larger than the baseline.
- **Update (log #36), now that the default is in the code:** the sample crates became long single rows. The bracket crate is 3.6 m × 0.34 m, the housing crate 3.8 m × 0.52 m, and the 7 shafts **stand on end** in a crate 1.6 m tall and 0.32 m wide. That meets every requirement, but it looks top-heavy and awkward to handle. **Recommendation:** change DES-15(a) so the baseline uses each box's **lowest-height** orientation, or replace it with a void-ratio limit only. That needs your approval, because it changes a requirement.

- **Update (log #46):** Maxine: *"we wont ship them on end"*. Standing parts on end is ruled out. Waiting for her choice: a lowest-height baseline, or the void-ratio limit only.
- **Answer (log #47):** option A. The DES-15(a) baseline lays each box down in its **lowest-height** orientation; the size cap stays. New rule DES-05(b): no box stands with its longest side vertical. Done in intent.md, requirements.md, spec.md and the code; the shafts now lie flat.

<a id="q-16"></a>
## Q-16 — Blocking for heavy boxes in the middle of a group

- **Status:** Open
- **Raised in:** [Log #34](Phase_1_BUILD_LOG.md#entry-34)
- **Context:** DES-07 says every box over 15 kg gets wooden blocking on its four sides. In a tight grid, inner boxes touch other boxes on some sides. The prototype only blocks round the outside of the group.
- **Question:** Is box-to-box contact inside a blocked group enough, or should every heavy box have its own wooden blocking (which needs room between the boxes)?
- **Default until answered:** follow DES-07 as written: blocking on all four sides of every heavy box.

<a id="q-17"></a>
## Q-17 — Does "never on end" apply to every part?

- **Status:** Answered (log #48)
- **Raised in:** [Log #47](Phase_1_BUILD_LOG.md#entry-47)
- **Context:** Maxine said the shafts won't ship on end. DES-05(b) now says no packed unit stands with its longest side vertical, for **every** part. For squat parts such as the bracket (360 × 220 × 258 mm) this only rules out one or two orientations.
- **Question:** Should the rule apply to every part, or only to long ones (for example, longest side over 2 × the shortest)?
- **Default until answered:** every part.
- **Answer (log #48):** *"for any rectangluar crate, NEVER ship it on end."* Applies to every packed unit (cubes exempt) and to the crates themselves: a crate is always lower than it is long.


<a id="q-18"></a>
## Q-18 — Small and near-cube parts cannot ship under "never on end"

- **Status:** Answered (log #53)
- **Raised in:** [Log #51](Phase_1_BUILD_LOG.md#entry-51)
- **Context:** DES-05(b) (log #48) says every crate is lower than it is long, inside and outside, and that if no layout allows it the part fails under DES-16. Checked with synthetic orders (stage 5, run 4):
  - **Cubes and near-cubes alone in a crate cannot be packed.** A single 200 × 200 × 200 mm part (or 200 × 200 × 210) fails with `DesignError` rule DES-05, because the crate is always as tall as it is long (the foam room, the bearers and the lid add height). The intent and DES-05(b) exempt cubes from the box rule, but the crate rule still stops them.
  - **The outside of the crate is not checked by the code** (conflict A13 in the compliance report). The packer only tests the interior. Real examples: one PART-001 alone is 506 × 366 × 544 mm outside, and two PART-003 are 688 × 591 × 721 mm outside. Both stand on end outside.
  - Making these crates lower than long means making the crate **longer than the parts need**, with extra foam. That would make the interior larger than the DES-15(a) baseline, which DES-15(a) forbids. The two rules cannot both hold for these cases.
- **Question:** For parts whose crate would otherwise be as tall as it is long (a lone near-cube; one bracket; two housings), which rule gives way?
  - (a) The part fails under DES-05/DES-16 (as the docs say now). A single bracket then cannot ship alone.
  - (b) Allow the crate to be longer than the best fit, with extra foam, so it stays lower than long. DES-15(a)'s size cap would then not apply to these crates (needs a change to DES-15(a)).
  - (c) Another rule you prefer.
- **Default until answered:** (a), as DES-05(b) is written. The fix for conflict A13 will check the outer height and fail with rule DES-05 where no layout is lower than long outside. (b) is the recommendation, because (a) makes some sample single-part crates unshippable.
- **Answer (log #53):** option **(b)**. A crate that would be as tall as it is long is lengthened with foam at both ends; the added length is not counted against DES-15(a). DES-05(b), DES-15(a), spec O-9 and the code are updated (A13 fixed).

<a id="q-19"></a>
## Q-19 — A positive `max_crate_gross_kg` is loaded but not enforced yet

- **Status:** Answered (log #53)
- **Raised in:** [Log #51](Phase_1_BUILD_LOG.md#entry-51)
- **Context:** `max_crate_gross_kg = 0` means no cap (A12, fixed in log #46). The setting is loaded and validated, but no design code reads it. A positive value is silently ignored, so a crate over the cap would still be published. DES-16 and spec §4.3 say a part over the cap fails with `DesignError(part_id, rule)`. plan.md assigns DES-16 to M8, but the P0 shortcut table does not list it. The default (no cap) is not affected.
- **Question:** Until M8, should a positive cap (a) be ignored as now, with a row added to plan.md's P0 table and a note on the blueprint's PROTOTYPE banner, or (b) be refused at start-up with a message that it is not enforced yet?
- **Default until answered:** (a). Treated as a gap for M8, not a conflict, because the shipped default is 0.
- **Answer (log #53):** keep the default **(a)**, and document it. Added to plan.md's P0 shortcut table and to the blueprint's PROTOTYPE notes; enforcement comes in M8.

<a id="q-20"></a>
## Q-20 — Does the void-ratio limit apply to the foam added by lengthening a crate?

- **Status:** Superseded by Q-22 (log #67). The lengthening foam is not waste: exempt, as in (a).
- **Raised in:** [Log #53](Phase_1_BUILD_LOG.md#entry-53)
- **Context:** Q-18 (b) says a crate that would be as tall as it is long is lengthened with foam at both ends, and that the added length is not counted against DES-15(a)'s size cap. DES-15(b) (void ratio at most `max_void_ratio`, default 0.60) has no such exemption, and the code does not enforce it. Probe in stage 5, run 5: 43 synthetic crates are over 0.60 only because of the lengthening (a single 150 mm cube goes from 0.54 to 0.61; a 100 x 50 x 200 mm pair from 0.57 to 0.63), and 155 more were already over and got worse. The three sample parts at 1 to 8 and the sample order are not affected (void at most 0.33).
- **Question:** For a lengthened crate, should the void ratio also be measured without the added length?
  - (a) Yes. The lengthening is exempt from DES-15(b) as well as DES-15(a).
  - (b) No. The void ratio counts the whole interior, and where it would go over the limit the part is packed another way or fails under DES-16.
  - (c) Another rule you prefer.
- **Default until answered:** (b) as DES-15(b) is written. This is reported as conflict A14 in the compliance report. (a) is the recommendation, because (b) would make some small single-part crates impossible to ship, which Q-18 was meant to avoid.

<a id="q-21"></a>
## Q-21 — Small parts cannot meet the void-ratio limit even without lengthening

- **Status:** Superseded by Q-22 (log #67). Padding no longer counts, so small parts are fine; the whole-interior void is reported but not limited.
- **Raised in:** [Log #53](Phase_1_BUILD_LOG.md#entry-53)
- **Context:** The wall foam (25 mm each side), the packaging (34 mm per axis) and the floor bearer are fixed amounts, so for small parts they are most of the crate. Probe in stage 5, run 5: 352 synthetic crates are over `max_void_ratio` 0.60 with no lengthening at all, for parts whose smallest side is 100 mm or less (for example a lone 100 mm cube: 0.64 even before lengthening; 50 mm cubes in groups of 2 to 8: 0.62 to 0.72). Parts with every side over about 150 mm, and the sample parts, are fine. The code publishes these crates; DES-15(b) says each crate shall be at or under the ratio, and the config says the 0.60 is a placeholder to calibrate.
- **Question:** What should happen when a crate of small parts cannot get under `max_void_ratio`?
  - (a) Accept it: DES-15(b) applies to the reference scenario and to parts large enough for the overhead not to dominate. Add that to the requirement.
  - (b) Raise `max_void_ratio` (config only), for example to 0.90, which covers every probe.
  - (c) Fail the part under DES-16.
  - (d) Another rule you prefer.
- **Default until answered:** nothing changes in the code; the crates are published. Reported as part of conflict A14. (a) or (b) is the recommendation, because small parts must still ship (intent: every order ships in a wooden crate, however small the parts).

<a id="q-22"></a>
## Q-22 — What should "15% or less space" measure?

- **Status:** Answered (log #67): **(a) waste beyond padding ≤ 15%.** `max_waste_ratio = 0.15` replaces `max_void_ratio`; the packer rejects layouts over it.
- **Raised in:** [Log #66](Phase_1_BUILD_LOG.md#entry-66)
- **Context:** Maxine, on Q-20/Q-21: "I would say we want 15% or less space." `max_void_ratio` 0.60 means up to 60% of the crate interior is not filled by the boxed parts. Crates are not fixed sizes; each is sized to its contents. But every box gets fixed padding, 42 mm per side: 10 mm bubble wrap, 7 mm box wall and 25 mm foam room. The floor bearer adds 38 mm, and a cube-like crate is lengthened so it doesn't stand on end. Measured (log #57): sample order 0.33, 0.33 and 0.24 (0.53, 0.55 and 0.42 measured against the bare parts); a 600 x 400 x 300 part 0.30; a 300 mm cube 0.54; a 100 mm cube 0.71. Under the current definition, 15% is only possible for boxes of about 900 mm or more on every side, ignoring the bearer and gaps, so no sample crate would pass.
- **Question:** Which of these does Maxine mean?
  - (a) **Wasted space beyond the required padding** is 15% or less. Measured against the smallest crate that still gives every box its wrap, box and 25 mm of foam, the bearer and the blocking gaps. The never-on-end lengthening is exempt.
  - (b) The **whole interior**, padding included, is at most 15% empty (`max_void_ratio` = 0.15). That fails every sample crate unless the padding is cut.
  - (c) Something else.
- **Default until answered:** nothing changes; 0.60 stays as written; A14 stays open. The recommendation is (a). It matches the intent (don't ship air, and keep foam cost down) without fighting the protection rules, and it would replace Q-20 and Q-21.

<a id="q-23"></a>
## Q-23 — Build log numbers #55–#59 were used twice

- **Status:** Answered (log #71): **renumber.** Maxine: rebuild the log with the Mac entries first (#55–#63), then the PC entries renumbered #64–#68, and the clash entries #69–#70. All references updated. A one-off exception to the append-only rule, at Maxine's request.
- **Raised in:** [Log #69](Phase_1_BUILD_LOG.md#entry-69)
- **Context:** On 2026-12-13/14 two sessions ran at the same time: the Mac (Claude desktop app) wrote #55–#63, and the Windows PC (Claude Code) wrote #55–#59 for the A14 fix. Both started at #55 because each read HANDOFF.md before the other pushed. In the merge both series were kept word for word (append-only): the Mac series first (lines "What to do on the PC" … "Presentation was asked for in the wrong chat"), then the PC series ("Pull the latest on the Windows PC" … "Re-run the test builder for the A14 gaps"). Anchors `entry-55` to `entry-59` now exist twice; a link goes to the Mac one.
- **Question:** How should the duplicates be referred to?
  - (a) Leave both as written. Refer to the PC series as "PC #55–#59" from now on, and continue at #64 (already the next free number). No old text is changed.
  - (b) Add anchors `entry-pc-55` … `entry-pc-59` to the PC series headings (an addition, not a rewrite).
  - (c) Another rule you prefer.
  - Prevention: only one machine works on the project at a time, and pull before the first prompt.
- **Default until answered:** (a).

> Q-24 and Q-25 are on branch `integrate-workflow-monitoring` (not merged); numbering continues at Q-26.

<a id="q-26"></a>
## Q-26 — "1 test per function": what exactly?

- **Status:** Answered (log #109): **(a)**. Maxine answered "yes" to "one test function per code function, with the cases inside it (parametrized)". Applied from M3 on.
- **Raised in:** [Log #109](Phase_1_BUILD_LOG.md#entry-109)
- **Context:** Maxine, during the M1–M3 run: *"please keep it to 1 test per function in our unit tests."* M1 and M2 were already tested with several test functions per code function (normal case, boundaries, failures each in its own test).
- **Question:** Does it mean (a) one test function per code function, with all its cases inside it (parametrized), or (b) each test exercises only one function (no test calls several functions at once), or (c) fewer cases per function?
- **Default until answered:** (a), from M3 on, including the old tests M3 ports. M1's and M2's tests (written before the rule) are left as they are; consolidating them is a follow-up if (a) is right.

<a id="q-27"></a>
## Q-27 — Hold-downs must fit inside the 25 mm top foam room

- **Status:** Open (default in use)
- **Raised in:** [log #109](Phase_1_BUILD_LOG.md#entry-109), M4 editor
- **Question:** The spec puts hold-downs across the top of heavy units, pressing through the top foam (DES-07). The only room above the top tier is the `foam_min_wall_mm` foam room (25 mm). A 2x4 (38 mm) laid flat does not fit, so the config's `hold_down_item` was changed from `2x4` to `1x4` (19 mm, leaving 6 mm of foam under it). If a hold-down fails its strength check, the designer may use only a stronger board that is no thicker than the foam room (now 1x6), or add another hold-down. Is that OK, or should the crate be made taller so a thicker hold-down fits?
- **Default until answered:** 1x4 laid flat inside the foam room; upgrade to 1x6 or add hold-downs.

<a id="q-28"></a>
## Q-28 — What span must a skid carry?

- **Status:** Open (default in use)
- **Raised in:** [log #109](Phase_1_BUILD_LOG.md#entry-109), M4 editor
- **Question:** The spec says "skids share the gross weight equally across fork spacing", but no fork spacing is configured. The new key `structure.skid_support_span_mm` = 1220 mm (assumed) is the span a skid must bridge when the crate is lifted, or set down on two timbers. Each skid is checked for gross ÷ skid count over that span, capped at the skid's length. Is 1220 mm right, or what spacing do your forklifts or dunnage use?
- **Default until answered:** 1220 mm.

<a id="q-29"></a>
## Q-29 — Simple strength rules chosen for M4

- **Status:** Open (default in use)
- **Raised in:** [log #109](Phase_1_BUILD_LOG.md#entry-109), M4 editor
- **Question:** The spec gives the beam rule but not every load path. The M4 choices are written out in spec §4.3 Strength:
  - the floor deck alone carries the bottom tier between skid centres (the bearers' help is ignored, which is conservative);
  - bearers are checked over the shorter of their length and the deck span;
  - walls take contents × 0.5 g per bay between vertical cleats;
  - boards laid flat are scaled by thickness ÷ width.
  The intermediate deck is never upgraded, because its thickness sets the tier height. A tier the deck can't carry makes that layout infeasible (DES-10), and the designer picks another. Are these rules acceptable as the phase 1 "simple, explainable" rules?
- **Default until answered:** as written in spec §4.3.

<a id="q-30"></a>
## Q-30 — Shown cost lines must add up to the shown total

- **Status:** Open (default in use)
- **Raised in:** [log #109](Phase_1_BUILD_LOG.md#entry-109), M6 editor
- **Question:** Costs are exact decimals, rounded to the cent only for display (CST-08). Each line rounded on its own can leave the shown lines a cent away from the shown total, but CST-07 says the lines sum to the total. The default moves at most one cent on the lines that rounding moved furthest, so every shown column adds up. The exact values in the design data are not changed. Across a row of the order table (crate 1 + crate 2 + … vs. the total column), a cent can still differ. Is that acceptable, or should the total column be the sum of the shown crate amounts?
- **Default until answered:** adjust within each column (largest remainder); rows may differ by a cent.

<a id="q-31"></a>
## Q-31 — Which halfway-analysis candidates move to phase 2?

- **Status:** Answered ([log #172](Phase1-with-monitoring-LOG.md#entry-172), done in [log #184](Phase1-with-monitoring-LOG.md#entry-184)): Maxine: *"anything TODO: should go into the sratch plan we have for Phase 2"*. All five items are now in `phase-2-intent-considerations.md`, section "Phase 1 TODOs carried into phase 2" (on branch `feat/m12-e2e`).
- **Raised in:** [log #110](Phase_1_BUILD_LOG.md#entry-110), the phase 1 halfway analysis
- **Question:** Building M1–M6 brought up several items that phase 1's requirements don't cover. Each one has a phase 1 default in use:
  1. real strength values instead of the placeholder ratings (Q-3, Q-29);
  2. real skid and fork spacing (Q-28);
  3. hold-downs that need more than the 25 mm foam room (Q-27);
  4. foam blocks limited to the stock plank sizes (today a block can be any size);
  5. speed for big orders: a 60-unit crate takes 4–7 s, and M8's splitter will try many layouts (UI-08 allows 30 s).

  Should these be added to `phase-2-intent-considerations.md`?
- **Default until answered:** they stay as phase 2 candidates in the build log only. `phase-2-intent-considerations.md` is not changed until Maxine says so. Item 5 is watched in M8 (BLOCKERS.md).

<a id="q-32"></a>
## Q-32 — Which monitor commit to pin

- **Status:** Answered ([log #119](Monitor_Implementation_BUILD_LOG.md#entry-119)). Maxine: *"as long as we are on a separate branch, we should be pulling main from that agentic monitor repo"*. Pin the tip of the monitor's GitHub `main` (today `b060c5f`) in a fresh submodule. The local fix `b4a7808` is saved as a patch outside the repo.
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118), the agentic-monitoring plan
- **Question:** The directions describe thirteen stages. Only upstream `main` `b060c5f` (C12, adds the `docs` stage) has them. The local `monitor/` clone is at `b4a7808`, the Windows console-flash fix. That commit has 12 stages and was never pushed, so a submodule can't pin it (a fresh clone couldn't fetch it). Pin `b060c5f` and accept the console flash on Windows until the fix is upstream? Or should the fix be pushed to the monitor's repo first, then pinned?
- **Default until answered:** pin `b060c5f`. The local fix stays on its branch inside `monitor/`, unpushed. The pin moves only when Maxine says so.

<a id="q-33"></a>
## Q-33 — Land the plan file before the work item starts

- **Status:** Open (default in use)
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118)
- **Question:** The monitor reads plans only from `main` (`plans/<plan>/plan.md`), and `cutover_check` fails its `plans` check without one. Merge `plans/agentic-monitoring/plan.md` first, in its own small PR? That makes it the `plan-land` stage. The `agentic-monitoring` branch's first commit then stays the chunk commit with the `Work-Item:` trailer.
- **Default until answered:** yes. A separate branch `plan/agentic-monitoring` and PR, for Maxine to merge.

<a id="q-34"></a>
## Q-34 — Move phase 1's plan.md under plans/

- **Status:** Answered ([log #119](Monitor_Implementation_BUILD_LOG.md#entry-119)). Maxine: *"DO NOT touch the phase 1 plan, this is a separate endeavor."* The phase 1 `plan.md` is not moved or changed.
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118)
- **Question:** The monitor's plan view needs `plans/<plan>/plan.md` with step lines `- [ ] M-7 …` (a dash in the id). Our `plan.md` is at the root and uses `M7`. Move or copy it to `plans/phase1/plan.md` so M7–M12 show in the plan view?
- **Default until answered:** not in this plan. phase1 work items still get their own trees through `phase1#M-n` citations.

<a id="q-35"></a>
## Q-35 — Who logs the completed-mark stage

- **Status:** Open (default in use)
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118)
- **Question:** Each brief names one stage. The requirements validator does two things: it validates (`validate`) and it ticks the plan.md box (`completed-mark`). Should the validator's brief own `validate` only, with the main session logging `completed-mark` when it checks the ☑ after a COMPLIANT hand-back?
- **Default until answered:** yes, as above.

<a id="q-36"></a>
## Q-36 — Fresh dashboard store at the cutover

- **Status:** Answered ([log #119](Monitor_Implementation_BUILD_LOG.md#entry-119)). Maxine: *"yes this should be a copmletely fresh branch, before we start integrating, remove any old monitoring artifacts that may be present."* New plan step S-1 removes the old store and the old monitor files (listed again for her OK before deleting).
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118)
- **Question:** The running server's store, `~/.agentic-dev-monitor/data`, holds this session's events, such as the `phase1-halfway-analysis` item. Start the pinned server on a new store (`~/.agentic-dev-monitor/hadrian`), with the old one kept on disk and not imported, as crpg-engine did?
- **Default until answered:** fresh store, old one kept, nothing imported.

<a id="q-37"></a>
## Q-37 — Commit config/monitor.json with this PC's path

- **Status:** Answered ([log #119](Monitor_Implementation_BUILD_LOG.md#entry-119)). Maxine: *"can u use a relative path ?"* Yes. `"path": "."` works when the monitor is started from the repo root; checked against a scratch server (same 7 branches as the full path). The config is committed with no machine path.
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118)
- **Question:** The directions ask for one JSON config. The repo `path` must be absolute (only `~` is expanded), so the file names `X:/Development/python/Hadrian-Shipping-Crate-Designer`. Commit it as is, with other machines using their own file through `--config` or `AGENTIC_DEV_MONITOR_CONFIG`? The old branch committed only an example.
- **Default until answered:** commit `config/monitor.json` with this PC's path. `work_item_globs` adds `agentic-monitoring` so this plan's branch is a work item.

<a id="q-38"></a>
## Q-38 — The briefs test when the submodule is not checked out

- **Status:** Open (default in use)
- **Raised in:** [log #118](Monitor_Implementation_BUILD_LOG.md#entry-118)
- **Question:** `tests/unit/test_monitor_briefs.py` needs `monitor/` at the pin. On a clone without `git submodule update --init`, should it fail, or skip? We have avoided skipped tests so far (M4).
- **Default until answered:** fail, with a message naming `git submodule update --init`.

<a id="q-39"></a>
## Q-39 — Starting the monitor on Windows without pop-up windows

- **Status:** Answered ([log #127](Monitor_Implementation_BUILD_LOG.md#entry-127)). Maxine: *"Cant you just pop one window for the server that is persistent and run all the commands there ?"* Done: `scripts/monitor_run.py` runs the server and sampler in one window, whose console their git commands share.
- **Raised in:** [log #125](Monitor_Implementation_BUILD_LOG.md#entry-125), S-4
- **Question:** The pinned monitor (`b060c5f`) starts its server and sampler with no console on Windows, so every git and process check it runs opens a console window. The saved fix `b4a7808` (hidden console) isn't on the monitor's GitHub `main`. The options:
  - (a) a Hadrian-side launcher, `scripts/monitor_start.py`, that starts the server and sampler with hidden consoles, with the monitor untouched at the pin;
  - (b) push the fix to `rockfish-devs/agentic-dev-monitor` as a branch, and move the pin once it's merged there (pop-ups until then);
  - (c) live with the pop-ups for now.

  Which one?
- **Default until answered:** none. The monitor stays stopped until Maxine picks.

<a id="q-40"></a>
## Q-40 — The designer gives a small heavy crate fork openings under the minimum

- **Status:** Open (default in use)
- **Raised in:** [log #133](Monitor_Implementation_BUILD_LOG.md#entry-133), M7 editor
- **Question:** The new independent checker found a real designer problem (M4, `design/structure.py`). One 300 mm cube of 10 kg gets a forklift crate (gross over 23 kg), 591 × 446 mm outside, with 3 skids leaving fork openings of 162 mm. DES-08 asks for at least 200 mm. The design's own lift text says "WARNING: openings are narrower than the configured minimum". The checker fails it under DES-08, as it should. The 33-part sample order is not affected: all its crates pass. Should the designer be fixed, for example with fewer skids (2) or a wider base for small heavy crates? If so, where: a fix step now, or as part of M8?
- **Default until answered:** not fixed in M7. The checker reports it, and the sample order passes.

<a id="q-41"></a>
## Q-41 — The M7 checker tests break the one-test-per-function rule

- **Status:** Answered ([log #144](Phase1-with-monitoring-LOG.md#entry-144)): leave them. Maxine: *"you dont have to remove the m-7 tests since they are already done. i just don't want test sprawl"*. The M7 checker tests stay as they are; the rule is kept from M8 on.
- **Raised in:** [log #141](Phase1-with-monitoring-LOG.md#entry-141), Q-26 audit
- **Question:** The audit Maxine asked for (`test-reports/Q-26-audit.md`) found that M3–M6 and the M7 geometry tests comply with Q-26. The M7 checker tests (`tests/unit/test_m7_checker.py`, PR #13) have 30 test functions for 11 rule functions: a good case and one to three bad cases each, in separate functions. The M7 test validator had let this pass as "a style choice". Should the M7 test builder be re-run to fold each rule's tests into one parametrized test, with stage 4 run again, before PR #13 is merged?
- **Default until answered:** not changed. PR #13 stays open as it is, and the M8 test builder was told to keep strictly to Q-26.

<a id="q-42"></a>
## Q-42 — The cheapest split of the sample is one crate of about 1,011 kg

- **Status:** Open (default in use)
- **Raised in:** [log #141](Phase1-with-monitoring-LOG.md#entry-141), M8 editor
- **Question:** With M8's cost-based splitter, the sample order (33 parts) goes into **one crate**: 2019 × 1614 × 1005 mm inside, about 1,011 kg gross, three tiers, USD 5,399.98. That is against USD 6,210.58 for one crate per part ID (3 crates). The single crate pays both surcharges and is still cheaper, because each crate carries its own material, labour and packing costs. `max_crate_gross_kg` is 0 (no cap), so nothing stops it. The M7 checker passes the design on all 11 rules. Is one crate of about 1 tonne acceptable to Hadrian's shipper, or should `max_crate_gross_kg` be set to a real limit?
- **Default until answered:** no cap (the config as it is), so the one crate is chosen.

<a id="q-43"></a>
## Q-43 — The order of the assembly steps on the blueprint

- **Status:** Answered ([log #155](Phase1-with-monitoring-LOG.md#entry-155)): Maxine: *"Yes, fix the spec"*. Spec §4.6 on the M9 branch now reads walls → top foam → hold-downs → lid, with the walls before the second tier in a crate with several tiers.
- **Raised in:** [log #142](Phase1-with-monitoring-LOG.md#entry-142), M9 editor
- **Question:** Spec §4.6 orders the assembly steps "hold-downs → walls → top foam". But in spec §4.3 the hold-downs are screwed to the side walls and press through the top foam, never on the boxes (Q-27). An upper tier's intermediate deck also rests on cleats on the side walls. So the walls have to be up first. Should the spec's order be changed to walls → (upper tiers) → top foam → hold-downs → lid?
- **Default until answered:** the blueprint puts the walls before the first upper tier, and the top foam before the hold-downs. The requirements validator may flag this against spec §4.6.

<a id="q-44"></a>
## Q-44 — Cut-list labels are written as first–last ranges

- **Status:** Open (default in use)
- **Raised in:** [log #142](Phase1-with-monitoring-LOG.md#entry-142), M9 editor
- **Question:** The designer (M4, `structure.cut_list`) labels each cut-list row with a first–last range, for example `B1–B26` for a row of 16 bearers. Pieces of another size, numbered in between, then seem to belong to that row as well (`B3–B24`, 10 pieces, is a different row). M9's blueprint lists the real labels of each row. Should the designer's `CutPiece.label` be fixed as well, since the checker and the `.design.json` carry it?
- **Default until answered:** the designer is left as it is. The blueprint shows the real labels.

<a id="q-45"></a>
## Q-45 — The blueprint stops saying "PROTOTYPE — not for building yet" once M7–M10 are in

- **Status:** Answered ([log #172](Phase1-with-monitoring-LOG.md#entry-172)): Maxine: *"keep price placeholders"*. The default stands: the prices stay placeholders, labelled "assumed placeholder" in the assumptions section (CST-09), and there is no PROTOTYPE banner once no PROTOTYPE note is left.
- **Raised in:** [log #170](Phase1-with-monitoring-LOG.md#entry-170), M12 trial merge
- **Question:** The PROTOTYPE banner on the blueprint appears only while the design carries a "PROTOTYPE: …" note (spec §3: `notes[]` are "the PROTOTYPE notes"). M8 closes the split and weight-cap notes and M10 closes the checker note, so with all of them merged no note is left. The blueprint then shows no banner at all. The prices, packaging rates and lumber strength ratings are still placeholders (Q-3, Q-12). Their assumptions table labels them "assumed placeholder" (CST-09), but nothing at the top of the page says the design isn't for building yet. Should the blueprint keep a top-of-page warning while placeholder strength or price values are in use?
- **Default until answered:** follow the spec as written: no PROTOTYPE banner once no PROTOTYPE note is left. The assumptions section still labels every placeholder. M12 updates the 3 old tests that expect the banner.

<a id="q-46"></a>
## Q-46 — How NFR-09 is tested in phase 1

- **Status:** Open (default in use)
- **Raised in:** [log #175](Phase1-with-monitoring-LOG.md#entry-175), M12 editor
- **Question:** NFR-09 (F): pages and routes shall be addressable by URL and not rely on browser-only state. Its Verify line is "open `/orders/<id>` (P2) in a fresh session", but `/orders/<id>` is a phase 2 page (MUL-01…09). M12's strict traceability report fails on any "Test" requirement without a test. Is the phase 1 part enough? A fresh HTTP client with no shared state opens the saved blueprint by its URL and `GET /api/orders/current` (in the end-to-end test), and the `/orders/<id>` test comes with phase 2.
- **Default until answered:** yes. The end-to-end test carries the NFR-09 tag for the phase 1 routes, and the `/orders/<id>` check goes into the phase 2 scratch plan.

<a id="q-47"></a>
## Q-47 — Two P1 rules fail for some single-part orders: fix now or in phase 2?

- **Status:** Answered, then moved to phase 2 ([log #187](Phase1-with-monitoring-LOG.md#entry-187)). First Maxine said *"Fix them now"* and chose "2 skids, then grow" ([log #185](Phase1-with-monitoring-LOG.md#entry-185)). Then the fix session found that the checker requires two fork openings, so 2 skids can't pass. Maxine: *"cant you add this to phase-2 ? i want to stop implementing at this point"*. Both items are now phase 2 (T-01, T-02), along with the three skid options. The DES-18 one-line fix is left uncommitted in `../hadrian-q47` (branch `fix/q47-small-orders`).
- **Raised in:** [log #184](Phase1-with-monitoring-LOG.md#entry-184), the phase 1 requirements analysis. I reproduced both on `feat/m12-e2e`.
- **Question:** The sample order (33 parts) works. But some small orders can't be designed, because the independent checker rejects the design, so no blueprint is made:
  1. **DES-08, fork openings.** One sample bracket alone (43 kg gross) gets openings of 122 mm, and one sample housing alone (42 kg) gets 162 mm. The minimum is 200 mm. This is [Q-40](#q-40), but wider than it said: Q-40 named a small heavy cube, and in fact single sample parts are affected too. The cause is the skid layout for small crates (`design/structure.py` around line 189–208).
  2. **DES-18, foam volume: a new bug.** The designer stores a crate's foam volume rounded to 4 decimals (`design/designer.py:102`). The checker compares it with the sum of the foam blocks at 1 % (`checker/rules.py:458`). For a crate with very little foam, the rounding alone is more than 1 %. Example: a tiny 80×60×40 mm part has 0.002739 m³ of foam, stored as 0.0027. Fix: don't round the stored volume (round only on display).

  Should these be fixed in phase 1 now (a small fix step on `agentic-monitoring`, through the factory), or carried into phase 2?
- **Default until answered:** carried into phase 2 as T-01 and T-02 in `phase1-requirements-analysis.md`, and listed in the phase 2 scratch plan. Nothing in the code is changed.
