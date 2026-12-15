"""cost_crate(crate, settings) -> CrateCost, all Decimal (CST-01..11)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..config import Settings
from ..model.design import CrateCost, CrateDesign
from ..units import IN3_PER_M3, d, kg_to_lb, mm2_to_sqft, mm_to_in

CENT = Decimal("0.01")


def money(x: Decimal) -> Decimal:
    """Round to the cent for display only (CST-08)."""
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def cost_crate(crate: CrateDesign, settings: Settings) -> CrateCost:
    c, p = settings.cost, settings.packaging
    pieces = sum(pc.qty for pc in crate.cut_list)
    sqft = sum(d(mm2_to_sqft(pc.length_mm * pc.width_mm)) * pc.qty for pc in crate.cut_list)
    material = sqft * c.material_cost_per_sqft
    fasteners = material * c.fastener_allowance_pct / 100
    labor = d(pieces) * c.labor_minutes_per_piece / 60 * c.labor_rate_per_hour

    boxes = sum(d(u.box_area_m2) * p.box_cost_per_m2 + p.box_cost_per_box for u in crate.units)
    wrap = sum(d(u.wrap_area_m2) * p.wrap_cost_per_m2 for u in crate.units)
    foam = d(crate.foam_volume_m3) * p.foam_cost_per_m3
    pack_labor = (
        (
            p.pack_minutes_per_part * len(crate.units)
            + p.foam_minutes_per_block * len(crate.foam_blocks)
        )
        / 60
        * c.labor_rate_per_hour
    )
    packaging = boxes + wrap + foam + pack_labor

    gross_lb = d(kg_to_lb(crate.gross_kg))
    ol, ow, oh = crate.outer
    in3 = d(ol * ow * oh / 1e9 * IN3_PER_M3)
    freight = max(gross_lb, in3 / c.dim_weight_divisor) * c.freight_rate_per_lb
    longest_ft = d(mm_to_in(max(crate.outer)) / 12)
    oversize = c.oversize_surcharge if longest_ft > c.oversize_length_ft else Decimal("0")
    overweight = c.overweight_surcharge if gross_lb > c.overweight_lb else Decimal("0")

    total = material + fasteners + labor + packaging + freight + oversize + overweight
    return CrateCost(  # exact values: rounded to the cent only for display (CST-08)
        material=material,
        fastener_allowance=fasteners,
        labor=labor,
        packaging=packaging,
        freight=freight,
        oversize=oversize,
        overweight=overweight,
        total=total,
    )
