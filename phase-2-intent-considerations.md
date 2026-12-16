# Phase 2 — intent considerations

Ideas held back from phase 1. Each one needs Maxine's decision before it moves into `intent.md`. Started in [Log #25](Planning_Build_LOG.md#entry-25).

## 1. Restraint of heavy parts (from [Q-11](Questions%20for%20Maxine.md#q-11))

Phase 1 rule: a packed part over `foam_only_max_kg` (15 kg) gets wooden blocking on four sides and a hold-down. Two of the three sample parts are over that limit. For phase 2, consider:

- **Tune the limit** by material or fragility, not mass alone (for example, a ground shaft vs a cast housing).
- **Parts over the box rating.** Today a part over `box_max_part_kg` (30 kg) fails (DES-17). Phase 2 could use a heavier box grade (500 lb double-wall, ≈ 64 kg), a wooden inner box, or direct crating on cradles.
- **Full compartments or saddles** for long or heavy parts (options A and E in [cost-considerations.md](cost-considerations.md); [Q-13](Questions%20for%20Maxine.md#q-13)).
- **Foam bearing check.** Compute the static load on the foam (kg per contact area) against the foam's rated range, and add blocking or thicker or denser foam when it is out of range.

## 2. Packaging materials

- Real supplier prices and stock box sizes ([Q-12](Questions%20for%20Maxine.md#q-12)). Snap boxes to stock sizes rather than custom-cut every box.
- Moulded or contoured foam (a non-goal in phase 1).
- VCI bags or rust inhibitor for long sea shipments.

## 3. Orders and packing

- Many orders, and consolidation across orders (already the phase 2 theme).
- Customer rules for which parts may share a crate (SPL-07).
- Shape-aware packing instead of bounding boxes ([Q-1](Questions%20for%20Maxine.md#q-1)).

## 4. Independent checker: strength and weight (from monitor log #133)

Maxine (#133): *"I'll let you finish this, but push off strength and weight until phase 2 ok ?"* In phase 1 the independent checker (DES-12, M7) re-checks DES-01 to DES-09, DES-17 and DES-18. For phase 2:

- **Strength (DES-10):** the checker's own beam formula and load shares, recomputed per member from the design's positions and masses, compared with the designer's strength checks.
- **Gross weight (DES-11):** the checker's own sum of parts, lumber (volume × density), fastener allowance and packaging, within 0.1 kg.
