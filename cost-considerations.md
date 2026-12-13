# Cost considerations — per-part packaging

**Decision this supports:** how each part is individually packaged inside its wooden shipping crate so parts can't damage each other ([Q-9](Questions%20for%20Maxine.md#q-9), [Q-10](Questions%20for%20Maxine.md#q-10)).
**Status:** **Decided (2026-12-13, log #24):** option D, bubble wrap + a cardboard box per part, **plus foam blocks filling every gap** in the crate ([§8](#8-decision-d--foam-fill)). intent.md, requirements.md and spec.md are updated. §5 describes the conflict as it stood before that decision.
**Numbers:** produced by [scripts/packaging_costs.py](scripts/packaging_costs.py). Re-run it after changing any rate.

> ⚠️ Every rate here is an **assumed placeholder**. Crate rates come from requirements Appendix A. Cardboard and bubble-wrap rates are Claude's estimates. Use the numbers to compare options, not as quotes.

---

## 1. The parts (sample order)

| Part | Size (mm) | Mass | Qty | What the 3D model shows | Main risk |
|---|---|---|---|---|---|
| PART-001 steel bracket | 360 × 220 × 258 | 21.5 kg | 13 | Metal fills ~13% of its box (ribs and bosses) | Dents and scratches on machined faces; 4140 steel rusts |
| PART-002 steel shaft | 1530 × 172 × 172 | 27.0 kg | 7 | Stepped: Ø172 collar, Ø100–142 journals | Rolling, sliding end to end, journal damage |
| PART-003 aluminium housing | 435 × 445 × 254 | 11.8 kg | 13 | Metal fills ~9% of its box; thin walls, open top | Most fragile: walls dent, debris gets into the cavity |

Order total: 33 parts, 621.9 kg.

## 2. The options

| | Option | What it is |
|---|---|---|
| **A** | Wooden compartments | Plywood dividers make one cell per part inside the crate. Shafts sit in V-notched saddle boards instead. |
| **B** | Inner wooden boxes | Each part in its own small plywood box, and the boxes packed into the crate. |
| **C** | Wrap only | Stretch wrap or a VCI bag per part, with no physical separation. *Doesn't meet the "can't damage each other" requirement on its own; only an add-on.* |
| **D** | Bubble wrap + cardboard box *(Maxine's proposal)* | Two layers of bubble wrap, then a double-wall cardboard box per part. The boxes go in the wooden crate and are blocked in place. |
| **E** | Hybrid | D for brackets and housings. Shafts in wooden saddles (as in A), because a 1.57 m cardboard box for a 27 kg shaft is weak and needs a custom size. |

In every option the wooden crate still holds each part or box in place with blocking and hold-downs (DES-07). That cost is the same for all options, so it isn't counted below.

## 3. Cost and weight comparison

Extra cost and weight **on top of the crate**, at placeholder rates:

| Per part | A — wood cells | B — wood boxes | D — bubble + cardboard |
|---|---|---|---|
| Bracket ×13 | $25 · 1.2 kg | $165 · 8.5 kg | **$8 · 0.5 kg** |
| Shaft ×7 | $43 · 2.9 kg | $265 · 18.6 kg | **$11 · 1.2 kg** |
| Housing ×13 | $29 · 1.5 kg | $208 · 12.8 kg | **$9 · 0.8 kg** |

| **Whole sample order** | Extra cost | Extra weight | Extra wooden pieces to build |
|---|---|---|---|
| A — wood cells | ≈ $1,010 | ≈ 56 kg | ~100 |
| B — wood boxes | ≈ $6,710 | ≈ 410 kg (+65%) | ~600 (≈ 60 labor-hours) |
| C — wrap only | ≈ $50–100 | < 5 kg | 0 *(not a solution alone)* |
| **D — bubble + cardboard** | **≈ $300** | **≈ 26 kg** | 0 |
| E — hybrid | ≈ $520 | ≈ 37 kg | ~20 (shaft saddles) |

**Where D saves money.** It needs no wooden dividers or panels, and every wooden piece costs about $4.50 in labor (6 min at $45/h) plus material. Each part takes about 5 minutes to pack. The boxes are light, so freight barely changes.

**Size effect.** In D the 25 mm part-to-part gap moves *inside* the box as bubble wrap and box wall, and the boxes can touch. Each part grows about 34 mm per side instead of 25 mm, so crates grow slightly. That's already included in the freight figures.

## 4. Risks and trade-offs

| | A — wood cells | B — wood boxes | D — bubble + cardboard | E — hybrid |
|---|---|---|---|---|
| Protection from other parts | Good | Best | Good (cushioned) | Good |
| Protection of surfaces | Wood can scuff (add a wrap) | Same | **Best:** cushioned all round | Best for brackets and housings |
| Heavy steel parts | Fine | Fine | Box must be rated for 21.5–27 kg (double-wall, ≥ 44 ECT); a 1.57 m shaft box is weak and custom | Shafts in wood, so fine |
| Moisture / rust | Neutral | Neutral | Cardboard holds moisture against steel; **use VCI bubble or a VCI bag** | Same, for brackets |
| Build team effort | Medium | High | **Low:** pack, then place | Low |
| Design / checker complexity | Medium | High | **Low:** each box is just a bigger rectangle | Low–medium |
| Fits intent.md today | ✅ | ✅ | ❌ cardboard; ❌ bubble wrap not modeled | ❌ (partly) |

## 5. Conflict with intent.md

intent.md currently lists these as **hard constraints from the brief**:

1. *"Cardboard is not an option. Every order ships in a wooden crate, however small the parts."* (also in Non-goals)
2. *"Disposable packing (foam, bubble wrap) is not modeled."* (also in Non-goals)

D only fits if these are reworded:

- Cardboard is allowed **only as inner packaging inside a wooden crate**. It is never the outer shipping package, so every order still ships in a wooden crate.
- Bubble wrap and cardboard become **modeled**: their size, weight and cost go into the design and the cost breakdown.

The rule came from the brief (`Shipping Crate Designer.pdf`), so it may be the shipping expert's (Pranav's) or the customer's call rather than ours. See [Q-10](Questions%20for%20Maxine.md#q-10).

## 6. Recommendation

- **If cardboard inside the crate is allowed (Q-10 yes):** go with **D**. It's the cheapest (≈ $300 vs ≈ $1,010 for A), the lightest, the simplest for the build team and the software, and it cushions surfaces best. Two conditions:
  - Use **double-wall boxes rated for the part mass**, and **VCI** bubble wrap or bags for the steel parts.
  - Watch the shaft. If a 1.57 m cardboard box for a 27 kg shaft proves weak or hard to source, switch shafts to wooden saddles (**E**, about +$220 for the order).
- **If cardboard isn't allowed (Q-10 no):** go with **A** plus a VCI bag or stretch wrap.
- **Not recommended:** B. It costs about 6.5× as much as A and adds about 65% to the shipment weight.

## 7. What changes if D is chosen

- **intent.md:** reword the two constraints in §5.
- **requirements.md:**
  - New requirement DES-17: each part is bubble-wrapped and boxed on its own, and the box is the packed envelope.
  - DES-04: clearance is provided inside the box, so boxes may touch.
  - DES-01/BLP-05: the cut list also lists cardboard boxes and wrap.
  - CST-01: add a packaging line (boxes, wrap, packing labor).
  - CFG: add the keys below.
- **Config keys (placeholders):** `wrap_thickness_mm` 10, `wrap_layers` 2, `wrap_cost_per_m2` 0.60, `box_wall_mm` 7, `box_cost_per_m2` 1.50, `box_cost_per_box` 2.00, `box_kg_per_m2` 0.75, `pack_minutes_per_part` 5, `box_max_part_kg` (box rating).
- **spec.md:** the envelope = part + 2 × (wrap + wall); the packer packs boxes; the cost component adds the packaging line; the blueprint adds a "pack each part" step and a box schedule.

## 8. Decision: D + foam fill

Maxine chose D and added a **foam fill**: rectangular foam blocks, cut to size, fill every gap around the boxed parts so nothing can roll or shift. This is now in the requirements as DES-17 (wrap + box), DES-18 (foam fill) and CST-11 (packaging cost).

**Foam estimate for the sample order** (polyethylene foam at 30 kg/m³ and $250/m³, about 4 blocks per part at 2 minutes each; all placeholders):

| Void share of crate interior | Foam volume | Foam cost incl. cutting labor | Foam weight |
|---|---|---|---|
| 30% | 0.7 m³ | ≈ $380 | ≈ 22 kg |
| **40%** (likely) | **1.1 m³** | **≈ $480** | **≈ 34 kg** |
| 50% | 1.7 m³ | ≈ $620 | ≈ 51 kg |

The packed units (parts + wrap + box) total 1.69 m³.

**Total packaging for the sample order ≈ $300 (wrap + boxes) + ≈ $480 (foam) ≈ $780, plus ≈ $35 freight on the foam weight.** That is still below wooden cells (A, ≈ $1,010) and far below wooden boxes (B, ≈ $6,710).

The foam cost depends on how compactly the crates are packed. The fuller the crate, the less foam is needed, so the compactness rule (DES-15) now saves money twice: on freight and on foam.

## 9. Update: web-sourced prices and heavy parts (log #25)

**Prices.** The defaults now come from a web search ([Q-12](Questions%20for%20Maxine.md#q-12)): bubble wrap $0.70/m², ECT-48 double-wall boxes $2.00/m² + $2 per box, and 2.2 lb polyethylene foam at 35 kg/m³ and $360/m³. Rough effect on the sample order:

| | §8 (placeholders) | §9 (web prices) |
|---|---|---|
| Wrap + boxes | ≈ $300 | ≈ $355 |
| Foam (1.1 m³ incl. cutting labor) | ≈ $480 · 34 kg | ≈ $600 · 39 kg |
| **Total packaging** | **≈ $780** | **≈ $955** |

**Heavy parts.** 20 of the 33 parts are over 15 kg, so phase 1 gives each of them **wooden blocking** (cleats screwed to the deck on four sides) plus a hold-down. That gives each heavy box a wooden cell of its own without full plywood dividers. The blocking cost is in the crate, not in this table. Full compartments (A) or shaft saddles (E) are open as [Q-13](Questions%20for%20Maxine.md#q-13).
