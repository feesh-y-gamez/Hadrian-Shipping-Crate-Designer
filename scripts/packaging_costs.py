"""Rough cost/weight comparison of per-part packaging options for the sample order.

Feeds cost-considerations.md. Every rate below is an ASSUMED PLACEHOLDER (crate rates
from requirements Appendix A; cardboard and bubble-wrap rates are Claude's estimates).
Costs are the EXTRA cost of each option on top of the crate itself. Wooden blocking
that holds each part (or box) in place is required in every option (DES-07), so it is
not counted here.

Run:  python scripts/packaging_costs.py
"""

# Crate placeholders (requirements Appendix A)
MAT_PER_SQFT = 6.00       # material $/sq ft of cut-list face area
FASTENER_PCT = 0.05
LABOR_PER_H = 45.0
MIN_PER_PIECE = 6         # labor minutes per wooden piece
FREIGHT_PER_LB = 0.45
DIM_DIVISOR = 139         # in^3 per lb
CLEARANCE_MM = 25
PLY_MM, PLY_DENSITY = 12, 600
B1X4_KG_M = 0.019 * 0.089 * 450

# Cardboard + bubble-wrap assumptions (Claude's estimates)
CB_PER_M2 = 1.50          # double-wall corrugated, $/m^2
CB_PER_BOX = 2.00         # make-up / custom-size charge per box
CB_KG_M2 = 0.75
BW_PER_M2 = 0.60          # bubble wrap $/m^2
BW_LAYERS = 2
BW_KG_M2 = 0.05
PACK_MIN = 5              # minutes to wrap + box one part
WRAP_MM, WALL_MM = 10, 7  # bubble-wrap thickness, box wall thickness

SQFT, IN3, LB = 10.7639, 61023.7, 2.20462
PARTS = {  # id: ((l, w, h) mm lying flat, mass kg, qty in sample order)
    "PART-001 bracket": ((360, 258, 220), 21.5, 13),
    "PART-002 shaft": ((1530, 172, 172), 27.0, 7),
    "PART-003 housing": ((445, 435, 254), 11.8, 13),
}


def _area(l, w, h):
    return 2 * (l * w + l * h + w * h)


def _freight(added_kg, added_m3):
    return max(added_kg * LB, added_m3 * IN3 / DIM_DIVISOR) * FREIGHT_PER_LB


def _wood(area_m2, pieces):
    return area_m2 * SQFT * MAT_PER_SQFT * (1 + FASTENER_PCT) + pieces * MIN_PER_PIECE / 60 * LABOR_PER_H


def options(dims_mm):
    l, w, h = (x / 1000 for x in dims_mm)
    c, p = CLEARANCE_MM / 1000, PLY_MM / 1000
    base_m3 = (l + c) * (w + c) * (h + c)            # clearance-inflated envelope in today's spec
    ply_kg = p * PLY_DENSITY

    # (a) wooden compartment: one shared plywood divider + 2 cleats
    cl, ch = l + 2 * c, h + 2 * c
    a_kg = cl * ch * ply_kg + 2 * ch * B1X4_KG_M
    a = _wood(cl * ch + 2 * ch * 0.089, 3) + _freight(a_kg, p * cl * ch)

    # (b) inner plywood box: 6 panels + 12 edge cleats
    bl, bw, bh = (x + 2 * c + 2 * p for x in (l, w, h))
    b_kg = _area(bl, bw, bh) * ply_kg + 4 * (bl + bw + bh) * B1X4_KG_M
    b = _wood(_area(bl, bw, bh) + 4 * (bl + bw + bh) * 0.089, 18) + _freight(b_kg, bl * bw * bh - base_m3)

    # (d) bubble wrap + own cardboard box; boxes may touch (clearance moves inside the box)
    g = 2 * (WRAP_MM + WALL_MM) / 1000
    dl, dw, dh = l + g, w + g, h + g
    A = _area(dl, dw, dh)
    d_kg = A * CB_KG_M2 + A * BW_LAYERS * BW_KG_M2
    d = (A * CB_PER_M2 + CB_PER_BOX + A * BW_LAYERS * BW_PER_M2 + PACK_MIN / 60 * LABOR_PER_H
         + _freight(d_kg, dl * dw * dh - base_m3))
    return {"a": (a, a_kg), "b": (b, b_kg), "d": (d, d_kg)}


def main():
    totals = {k: [0.0, 0.0] for k in "abd"}
    print(f"{'part':18}{'qty':>4}  {'(a) wood cells':>16}  {'(b) wood boxes':>16}  {'(d) bubble+box':>16}   per part")
    for name, (dims, _mass, qty) in PARTS.items():
        res = options(dims)
        cells = []
        for k in "abd":
            cost, kg = res[k]
            totals[k][0] += cost * qty
            totals[k][1] += kg * qty
            cells.append(f"${cost:5.0f} {kg:5.1f} kg")
        print(f"{name:18}{qty:>4}  " + "  ".join(f"{x:>16}" for x in cells))
    print("ORDER (33 parts)      " + "  ".join(f"{'$%.0f %.0f kg' % tuple(totals[k]):>16}" for k in "abd"))


if __name__ == "__main__":
    main()
