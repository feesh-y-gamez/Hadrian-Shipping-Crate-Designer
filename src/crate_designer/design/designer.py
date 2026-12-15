"""design_order(order, settings) -> Design.

M3: each crate's layout is the cheapest of the packer's candidates (tiers, MaxRects).
M4: each crate is built from positioned catalog members and strengthened until every
member carries its load (DES-10); a layout no structure can carry is skipped.
M5: the empty space is filled with labelled foam blocks (DES-18).
PROTOTYPE: one crate per part ID (M8 replaces this with the cost-based splitter).
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from ..config import Settings
from ..cost.calculator import cost_crate
from ..errors import DesignError
from ..model.design import CrateDesign, Design, PackedUnit, Placement, SplitOption
from ..model.order import Order
from . import foam, strength, structure
from .orient import orientation_of
from .packaging import pack_part
from .packer import Item, Layout, candidates

PROTOTYPE_NOTES = [
    "PROTOTYPE: one crate per part ID; the cost-based split comes in M8.",
    "PROTOTYPE: no independent checker yet (M7).",
    "PROTOTYPE: a positive max_crate_gross_kg is loaded but not enforced yet; "
    "the per-crate weight cap comes in M8 (Q-19).",
]


def _crate(
    crate_no: int,
    label: str,
    unit: PackedUnit,
    grid: Layout,
    placements: list[Placement],
    forklift: bool,
    settings: Settings,
) -> CrateDesign:
    """Build, lengthen (DES-05b) and strengthen (DES-10) one crate until it passes.
    Raises DesignError (DES-10) if no catalog item or extra member makes it strong enough."""
    p, d = settings.packaging, settings.design
    n = len(placements)
    tier_z0 = [t.z0 for t in grid.tiers]
    choice = structure.initial_choice(settings, forklift)
    original, extra = placements, 0.0
    while True:
        frame = structure.build(grid.interior, placements, tier_z0, forklift, choice, settings)
        outer = frame.outer
        # DES-05(b), Q-18: a crate is never on end. If the best fit would be as tall as it
        # is long (inside or outside), lengthen it with foam at both ends until it is not.
        # Each pass adds at least the shortfall to the length and none to the height.
        short_by = max(outer[2] - outer[0], grid.interior[2] - grid.interior[0])
        if short_by >= 0:
            step = short_by + p.foam_cut_increment_mm
            extra += step
            ix, iy, iz = grid.interior
            grid = replace(grid, interior=(round(ix + step, 3), iy, iz))
            placements = [pl.model_copy(update={"x": pl.x + extra / 2}) for pl in original]
            continue
        members = frame.members
        lumber_kg = structure.lumber_mass_kg(members, settings)
        ol, ow, oh = (x / 1000 for x in outer)
        fastener_kg = 2 * (ol * ow + ol * oh + ow * oh) * d.fastener_mass_kg_per_crate_m2
        parts_kg = unit.part_mass_kg * n
        # While the structure is still changing, the foam mass is taken from the free volume
        # (foam is light); the foam blocks are cut once the structure passes (DES-18).
        boxes_m3 = sum(pl.size[0] * pl.size[1] * pl.size[2] for pl in placements) / 1e9
        free_m3 = grid.volume_mm3 / 1e9 - boxes_m3 - structure.volume_m3(members, grid.interior)
        blocks = None
        while True:
            foam_m3 = free_m3 if blocks is None else sum(b.volume_m3 for b in blocks)
            pack_kg = unit.packaging_mass_kg * n + foam_m3 * p.foam_density_kg_m3
            gross = parts_kg + pack_kg + lumber_kg + fastener_kg  # DES-11
            checks = strength.check(
                frame, placements, [unit.mass_kg] * n, grid.interior, gross, settings
            )
            failed = [c for c in checks if not c.ok]
            if failed or blocks is not None:
                break
            blocks = foam.fill(grid.interior, placements, members, settings)
        if not failed:
            break
        choice = strength.strengthen(frame, failed[0], placements, grid.interior, settings)
    crate = CrateDesign(
        crate_no=crate_no,
        contents=label,
        interior=grid.interior,
        outer=outer,
        placements=placements,
        units=[unit] * n,
        members=members,
        cut_list=structure.cut_list(members, settings),
        fasteners=structure.fasteners(members, settings),
        strength_checks=checks,
        lift=frame.lift,
        lumber_volume_m3=round(structure.volume_m3(members), 4),
        lumber_mass_kg=round(lumber_kg, 1),
        fastener_mass_kg=round(fastener_kg, 2),
        packaging_mass_kg=round(pack_kg, 1),
        foam_blocks=blocks,
        foam_volume_m3=round(foam_m3, 4),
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
        best, failure = None, None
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
            # DES-08/09: decide the lift from the finished crate's gross weight. A layout
            # no structure can carry (DES-10) is skipped; the splitter avoids it (M8).
            crate = None
            # gross ≥ parts mass, so a crate whose parts alone exceed the person-lift limit
            # needs a forklift: skip building the light version
            lifts = (
                (True,) if part.mass_kg * n > settings.design.person_lift_max_kg else (False, True)
            )
            for forklift in lifts:
                try:
                    built = _crate(
                        len(crates) + 1,
                        f"{n} × {part.name} ({part_id})",
                        unit,
                        layout,
                        placements,
                        forklift,
                        settings,
                    )
                except DesignError as exc:
                    failure = exc
                    continue
                if forklift or built.gross_kg <= settings.design.person_lift_max_kg:
                    crate = built
                    break
            if crate is None:
                continue
            score = (layout.on_end, crate.cost.total, layout.volume_mm3, index)
            if best is None or score < best[0]:
                best = (score, crate)
        if best is None:
            raise DesignError(
                f"part {part_id}: no crate layout passes the strength rules: {failure.message}",
                part_id=part_id,
                rule="DES-10",
            )
        chosen = best[1]
        # the restraint table (DES-07) is only needed for the crate that is kept
        chosen = chosen.model_copy(
            update={
                "restraints": structure.restraints(
                    chosen.placements, chosen.members, settings, chosen.foam_blocks
                )
            }
        )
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
