"""design_order(order, settings) -> Design.

PROTOTYPE: one crate per part ID (M8 replaces this with the cost-based splitter),
one tier per crate, foam as an estimated volume (M5 adds the real foam cut list).
"""

from __future__ import annotations

from ..config import Settings
from ..cost.calculator import cost_crate
from ..model.design import CrateDesign, Design, Placement
from ..model.order import Order
from . import structure
from .orient import lowest_height
from .packaging import pack_part
from .packer import best_grid

PROTOTYPE_NOTES = [
    "PROTOTYPE: one crate per part ID; the cost-based split comes in M8.",
    "PROTOTYPE: one tier per crate (no intermediate decks); tiers come in M3.",
    "PROTOTYPE: foam is an estimated volume, not a cut list; the cut list comes in M5.",
    "PROTOTYPE: no strength check and no independent checker yet (M4, M7).",
]


def design_order(order: Order, settings: Settings) -> Design:
    p = settings.packaging
    bearer_h = settings.lumber(structure.BEARER).thickness_mm
    crates: list[CrateDesign] = []
    for crate_no, part_id in enumerate(sorted(order.parts), start=1):
        part = order.parts[part_id]
        lines = [ln for ln in order.lines if ln.part_id == part_id]
        n = sum(ln.quantity for ln in lines)
        if n == 0:
            continue
        unit = pack_part(part, settings)
        oriented = lowest_height(unit.outer)
        grid = best_grid(n, oriented, p.foam_min_wall_mm)
        ux, uy, uz = grid.unit
        ex, ey, _ = grid.extent
        wall = p.foam_min_wall_mm
        interior = (round(ex + 2 * wall), round(ey + 2 * wall), round(bearer_h + uz + wall))

        heavy = part.mass_kg > p.foam_only_max_kg
        placements: list[Placement] = []
        instance = 0
        for ln in lines:
            for _ in range(ln.quantity):
                i, j = instance % grid.nx, instance // grid.nx
                instance += 1
                placements.append(
                    Placement(
                        part_id=part_id,
                        instance_no=instance,
                        line_no=ln.line_no,
                        size=(ux, uy, uz),
                        x=wall + i * ux,
                        y=wall + j * uy,
                        z=bearer_h,
                        blocked=heavy,
                    )
                )

        parts_kg = part.mass_kg * n
        pack_kg = unit.packaging_mass_kg * n
        pieces, outer, lift = structure.build(
            interior, grid.ny, grid.nx, heavy, parts_kg + pack_kg, settings
        )
        lumber_kg = structure.lumber_mass_kg(pieces, settings)
        units_m3 = n * ux * uy * uz / 1e9
        bearers_m3 = (
            sum(
                pc.length_mm * pc.width_mm * pc.thickness_mm * pc.qty
                for pc in pieces
                if pc.role == "floor_bearer"
            )
            / 1e9
        )
        L, W, H = interior
        foam_m3 = max(L * W * H / 1e9 - units_m3 - bearers_m3, 0.0)
        foam_kg = foam_m3 * p.foam_density_kg_m3
        crate = CrateDesign(
            crate_no=crate_no,
            contents=f"{n} × {part.name} ({part_id})",
            interior=interior,
            outer=outer,
            placements=placements,
            units=[unit] * n,
            cut_list=pieces,
            lift=lift,
            lumber_mass_kg=round(lumber_kg, 1),
            packaging_mass_kg=round(pack_kg + foam_kg, 1),
            foam_volume_m3=round(foam_m3, 3),
            foam_blocks_est=4 * n + 6,
            parts_mass_kg=round(parts_kg, 1),
            gross_kg=round(parts_kg + pack_kg + foam_kg + lumber_kg, 1),
        )
        crates.append(crate.model_copy(update={"cost": cost_crate(crate, settings)}))
    return Design(
        order_id=order.order_id,
        config_hash=settings.config_hash,
        crates=crates,
        notes=PROTOTYPE_NOTES,
    )
