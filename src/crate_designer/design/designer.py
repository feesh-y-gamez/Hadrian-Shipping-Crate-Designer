"""design_order(order, settings) -> Design.

PROTOTYPE: one crate per part ID (M8 replaces this with the cost-based splitter),
one tier per crate, foam as an estimated volume (M5 adds the real foam cut list).
"""

from __future__ import annotations

from ..config import Settings
from ..cost.calculator import cost_crate
from ..model.design import CrateDesign, Design, PackedUnit, Placement
from ..model.order import Order
from . import structure
from .packaging import pack_part
from .packer import Grid, best_grid

PROTOTYPE_NOTES = [
    "PROTOTYPE: one crate per part ID; the cost-based split comes in M8.",
    "PROTOTYPE: one tier per crate (no intermediate decks); tiers come in M3.",
    "PROTOTYPE: foam is an estimated volume, not a cut list; the cut list comes in M5.",
    "PROTOTYPE: no strength check and no independent checker yet (M4, M7).",
    "PROTOTYPE: simplified design data: no member positions, fastener schedule or "
    "six-direction securing table yet (M1, M9).",
]


def _crate(
    crate_no: int,
    label: str,
    unit: PackedUnit,
    grid: Grid,
    placements: list[Placement],
    heavy: bool,
    forklift: bool,
    settings: Settings,
) -> CrateDesign:
    p, d = settings.packaging, settings.design
    n = len(placements)
    pieces, outer, lift = structure.build(grid, heavy, forklift, settings)
    lumber_kg = structure.lumber_mass_kg(pieces, settings)
    ux, uy, uz = grid.unit
    inside_m3 = grid.volume_mm3 / 1e9
    taken_m3 = n * ux * uy * uz / 1e9 + structure.piece_volume_m3(
        pieces, {"floor_bearer", "blocking"}
    )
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
        lift=lift,
        lumber_mass_kg=round(lumber_kg, 1),
        fastener_mass_kg=round(fastener_kg, 2),
        packaging_mass_kg=round(pack_kg, 1),
        foam_volume_m3=round(foam_m3, 4),
        foam_blocks_est=settings.structure.foam_blocks_per_unit * n
        + settings.structure.foam_blocks_per_crate,
        parts_mass_kg=round(parts_kg, 1),
        gross_kg=round(gross, 2),
        baseline_volume_m3=grid.baseline_volume_mm3 / 1e9,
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

        # DES-08/09: decide the lift from the finished crate's gross weight.
        chosen = None
        for forklift in (False, True):
            base_h = settings.lumber(st.bearer_item).thickness_mm
            grid = best_grid(n, unit.outer, wall, gap, base_h)
            placements, instance = [], 0
            ux, uy, _ = grid.unit
            for ln in lines:
                for _ in range(ln.quantity):
                    i, j = instance % grid.nx, instance // grid.nx
                    instance += 1
                    placements.append(
                        Placement(
                            part_id=part_id,
                            instance_no=instance,
                            line_no=ln.line_no,
                            size=grid.unit,
                            x=wall + i * (ux + gap),
                            y=wall + j * (uy + gap),
                            z=base_h,
                            blocked=heavy,
                        )
                    )
            crate = _crate(
                len(crates) + 1,
                f"{n} × {part.name} ({part_id})",
                unit,
                grid,
                placements,
                heavy,
                forklift,
                settings,
            )
            chosen = crate
            if not forklift and crate.gross_kg <= settings.design.person_lift_max_kg:
                break
        crates.append(chosen)
    return Design(
        order_id=order.order_id,
        config_hash=settings.config_hash,
        crates=crates,
        notes=PROTOTYPE_NOTES,
    )
