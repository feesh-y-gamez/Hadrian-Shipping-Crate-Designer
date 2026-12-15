"""design_order(order, settings) -> Design.

M3: each crate's layout is the cheapest of the packer's candidates (tiers, MaxRects).
PROTOTYPE: one crate per part ID (M8 replaces this with the cost-based splitter),
foam as an estimated volume (M5 adds the real foam cut list).
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from ..config import Settings
from ..cost.calculator import cost_crate
from ..model.design import CrateDesign, Design, Lift, PackedUnit, Placement, SplitOption
from ..model.order import Order
from . import structure
from .orient import orientation_of
from .packaging import pack_part
from .packer import Item, Layout, candidates

PROTOTYPE_NOTES = [
    "PROTOTYPE: one crate per part ID; the cost-based split comes in M8.",
    "PROTOTYPE: foam is an estimated volume, not a cut list; the cut list comes in M5.",
    "PROTOTYPE: no strength check and no independent checker yet (M4, M7).",
    "PROTOTYPE: simplified design data: no member positions, fastener schedule or "
    "six-direction securing table yet (M4, M9).",
    "PROTOTYPE: a positive max_crate_gross_kg is loaded but not enforced yet; "
    "the per-crate weight cap comes in M8 (Q-19).",
]


def _crate(
    crate_no: int,
    label: str,
    unit: PackedUnit,
    grid: Layout,
    placements: list[Placement],
    heavy: bool,
    forklift: bool,
    settings: Settings,
) -> CrateDesign:
    p, d = settings.packaging, settings.design
    n = len(placements)
    pieces, outer, lift = structure.build(grid, heavy, forklift, settings)
    # DES-05(b), Q-18: a crate is never on end. If the best fit would be as tall as it
    # is long (inside or outside), lengthen it with foam at both ends until it is not.
    # Each pass adds at least the shortfall to the length and none to the height, so it ends.
    extra = 0.0
    while (short_by := max(outer[2] - outer[0], grid.interior[2] - grid.interior[0])) >= 0:
        step = short_by + p.foam_cut_increment_mm
        extra += step
        ix, iy, iz = grid.interior
        grid = replace(grid, interior=(round(ix + step, 3), iy, iz))
        pieces, outer, lift = structure.build(grid, heavy, forklift, settings)
    if extra:
        placements = [pl.model_copy(update={"x": pl.x + extra / 2}) for pl in placements]
    lumber_kg = structure.lumber_mass_kg(pieces, settings)
    lumber_m3 = structure.piece_volume_m3(pieces)
    inside_m3 = grid.volume_mm3 / 1e9
    boxes_m3 = sum(pl.size[0] * pl.size[1] * pl.size[2] for pl in placements) / 1e9
    taken_m3 = boxes_m3 + structure.piece_volume_m3(pieces, {"floor_bearer", "blocking", "support"})
    foam_m3 = max(inside_m3 - taken_m3, 0.0)
    ol, ow, oh = (x / 1000 for x in outer)
    fastener_kg = 2 * (ol * ow + ol * oh + ow * oh) * d.fastener_mass_kg_per_crate_m2
    parts_kg = unit.part_mass_kg * n
    pack_kg = unit.packaging_mass_kg * n + foam_m3 * p.foam_density_kg_m3
    gross = parts_kg + pack_kg + lumber_kg + fastener_kg  # DES-11
    crate = CrateDesign(
        crate_no=crate_no,
        contents=label,
        interior=grid.interior,
        outer=outer,
        placements=placements,
        units=[unit] * n,
        cut_list=pieces,
        lift=Lift(kind="forklift" if forklift else "handholds", details=lift),
        lumber_volume_m3=round(lumber_m3, 4),
        lumber_mass_kg=round(lumber_kg, 1),
        fastener_mass_kg=round(fastener_kg, 2),
        packaging_mass_kg=round(pack_kg, 1),
        foam_volume_m3=round(foam_m3, 4),
        foam_blocks_est=settings.structure.foam_blocks_per_unit * n
        + settings.structure.foam_blocks_per_crate,
        parts_mass_kg=round(parts_kg, 1),
        gross_kg=round(gross, 2),
        baseline_volume_m3=grid.baseline_volume_mm3 / 1e9,
        lengthened_mm=round(extra, 3),
        waste_ratio=grid.waste_ratio,  # measured before lengthening (exempt, Q-22)
    )
    return crate.model_copy(update={"cost": cost_crate(crate, settings)})


def design_order(order: Order, settings: Settings) -> Design:
    p, st = settings.packaging, settings.structure
    crates: list[CrateDesign] = []
    for part_id in sorted(order.parts):
        part = order.parts[part_id]
        lines = [ln for ln in order.lines if ln.part_id == part_id]
        n = sum(ln.quantity for ln in lines)
        if n == 0:
            continue
        unit = pack_part(part, settings)
        heavy = part.mass_kg > p.foam_only_max_kg
        gap = settings.lumber(st.blocking_item).thickness_mm if heavy else 0.0
        wall = p.foam_min_wall_mm

        base_h = settings.lumber(st.bearer_item).thickness_mm
        # an upper tier stands on bearers on an intermediate deck (DES-06)
        tier_step = settings.lumber(st.deck_item).thickness_mm + base_h
        keys = [(part_id, ln.line_no, k) for ln in lines for k in range(ln.quantity)]
        items = [Item(outer=unit.outer, mass_kg=unit.mass_kg, key=key) for key in keys]
        layouts = candidates(items, wall, gap, base_h, tier_step, settings.design.max_waste_ratio)
        # Spec §4.3 step 5: score each layout by the finished crate's cost. Not-on-end
        # layouts first (DES-05b), then the lowest cost, the smaller interior, the fixed order.
        best = None
        for index, layout in enumerate(layouts):
            placements = [
                Placement(
                    part_id=part_id,
                    instance_no=no,
                    line_no=keys[slot.index][1],
                    orientation=orientation_of(unit.outer, slot.size),
                    size=slot.size,
                    x=slot.x,
                    y=slot.y,
                    z=slot.z,
                    tier=slot.tier,
                    blocked=heavy,
                )
                for no, slot in enumerate(layout.slots, 1)
            ]
            # DES-08/09: decide the lift from the finished crate's gross weight.
            for forklift in (False, True):
                crate = _crate(
                    len(crates) + 1,
                    f"{n} × {part.name} ({part_id})",
                    unit,
                    layout,
                    placements,
                    heavy,
                    forklift,
                    settings,
                )
                if forklift or crate.gross_kg <= settings.design.person_lift_max_kg:
                    break
            score = (layout.on_end, crate.cost.total, layout.volume_mm3, index)
            if best is None or score < best[0]:
                best = (score, crate)
        chosen = best[1]
        crates.append(chosen)
    split = SplitOption(  # PROTOTYPE: the only split until M8 (SPL-06 alternatives)
        description="One crate per part ID",
        crate_count=len(crates),
        total_cost=sum((c.cost.total for c in crates if c.cost), Decimal("0")),
        total_gross_kg=round(sum(c.gross_kg for c in crates), 2),
    )
    return Design(
        order_id=order.order_id,
        config_hash=settings.config_hash,
        crates=crates,
        chosen_split=split,
        notes=PROTOTYPE_NOTES,
    )
