"""design_order(order, settings) -> Design.

M3: each crate's layout is the cheapest of the packer's candidates (tiers, MaxRects).
M4: each crate is built from positioned catalog members and strengthened until every
member carries its load (DES-10); a layout no structure can carry is skipped.
M5: the empty space is filled with labelled foam blocks (DES-18).
M8: `design_crate` designs one crate for any mix of part IDs and order lines (SPL-04), and the
splitter (`splitter.py`) chooses which parts share a crate by the lowest total cost (SPL-01..07).
"""

from __future__ import annotations

from dataclasses import replace

from ..config import Settings
from ..cost.calculator import cost_crate
from ..errors import DesignError
from ..model.design import CrateDesign, Design, PackedUnit, Placement
from ..model.order import Order, Part
from . import foam, splitter, strength, structure
from .orient import orientation_of
from .packaging import pack_part
from .packer import Item, Layout, candidates

# The PROTOTYPE notes (spec §3 `notes[]`). All closed: the split and weight cap by M8,
# the checker in the run by M10. The blueprint shows no PROTOTYPE banner when empty.
PROTOTYPE_NOTES: list[str] = []

Key = tuple[str, int, int]  # (part_id, line_no, instance): the fixed order (DES-14)


def _crate(
    crate_no: int,
    label: str,
    units: list[PackedUnit],
    grid: Layout,
    placements: list[Placement],
    forklift: bool,
    settings: Settings,
) -> CrateDesign:
    """Build, lengthen (DES-05b) and strengthen (DES-10) one crate until it passes.
    Raises DesignError (DES-10) if no catalog item or extra member makes it strong enough."""
    p, d = settings.packaging, settings.design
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
        parts_kg = sum(u.part_mass_kg for u in units)
        # While the structure is still changing, the foam mass is taken from the free volume
        # (foam is light); the foam blocks are cut once the structure passes (DES-18).
        boxes_m3 = sum(pl.size[0] * pl.size[1] * pl.size[2] for pl in placements) / 1e9
        free_m3 = grid.volume_mm3 / 1e9 - boxes_m3 - structure.volume_m3(members, grid.interior)
        blocks = None
        while True:
            foam_m3 = free_m3 if blocks is None else sum(b.volume_m3 for b in blocks)
            pack_kg = sum(u.packaging_mass_kg for u in units) + foam_m3 * p.foam_density_kg_m3
            gross = parts_kg + pack_kg + lumber_kg + fastener_kg  # DES-11
            checks = strength.check(
                frame, placements, [u.mass_kg for u in units], grid.interior, gross, settings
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
        units=units,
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
        foam_volume_m3=foam_m3,  # exact: the checker compares it with the blocks (DES-18, Q-47)
        parts_mass_kg=round(parts_kg, 1),
        gross_kg=round(gross, 2),
        baseline_volume_m3=grid.baseline_volume_mm3 / 1e9,
        lengthened_mm=round(extra, 3),
        waste_ratio=grid.waste_ratio,  # measured before lengthening (exempt, Q-22)
    )
    return crate.model_copy(update={"cost": cost_crate(crate, settings)})


def contents_label(keys: list[Key], order: Order) -> str:
    """The crate's contents in words, by part ID: e.g. "8 × Bracket (P1), 2 × Shaft (P2)"."""
    counts: dict[str, int] = {}
    for part_id, _, _ in keys:
        counts[part_id] = counts.get(part_id, 0) + 1
    return ", ".join(f"{n} × {order.parts[pid].name} ({pid})" for pid, n in sorted(counts.items()))


def design_crate(keys: list[Key], order: Order, settings: Settings) -> CrateDesign:
    """Design one crate holding the part instances `keys` (any mix of part IDs and order lines,
    SPL-04): the cheapest packer layout whose structure passes (DES-10) and whose gross weight
    is within `max_crate_gross_kg` (DES-16). The crate is numbered 1 and has no restraint table
    yet (`finish` adds both).

    Raises DesignError: DES-17 for a part over the box rating, DES-16 when every buildable
    layout is over the weight cap, DES-10 when no layout can be made strong enough.
    """
    p, st, ds = settings.packaging, settings.structure, settings.design
    keys = sorted(keys)
    if not keys:
        raise ValueError("a crate needs at least one part")
    parts: dict[str, Part] = {pid: order.parts[pid] for pid, _, _ in keys}
    unit_of = {pid: pack_part(part, settings) for pid, part in sorted(parts.items())}
    heavy = {pid: part.mass_kg > p.foam_only_max_kg for pid, part in parts.items()}
    # one spacing for the crate: room for blocking round every box if any box needs it (DES-07)
    gap = settings.lumber(st.blocking_item).thickness_mm if any(heavy.values()) else 0.0
    wall = p.foam_min_wall_mm
    base_h = settings.lumber(st.bearer_item).thickness_mm
    # an upper tier stands on bearers on an intermediate deck (DES-06)
    tier_step = settings.lumber(st.deck_item).thickness_mm + base_h
    items = [Item(outer=unit_of[k[0]].outer, mass_kg=unit_of[k[0]].mass_kg, key=k) for k in keys]
    layouts = candidates(items, wall, gap, base_h, tier_step, ds.max_waste_ratio)
    parts_kg = sum(parts[k[0]].mass_kg for k in keys)
    label = contents_label(keys, order)
    cap = ds.max_crate_gross_kg
    # Spec §4.3 step 5: score each layout by the finished crate's cost. Not-on-end layouts
    # first (DES-05b), then the lowest cost, the smaller interior, the fixed order.
    best, failure, over_cap = None, None, None
    for index, layout in enumerate(layouts):
        slot_keys = [keys[slot.index] for slot in layout.slots]
        placements = [
            Placement(
                part_id=k[0],
                instance_no=no,
                line_no=k[1],
                orientation=orientation_of(unit_of[k[0]].outer, slot.size),
                size=slot.size,
                x=slot.x,
                y=slot.y,
                z=slot.z,
                tier=slot.tier,
                blocked=heavy[k[0]],
            )
            for no, (k, slot) in enumerate(zip(slot_keys, layout.slots, strict=True), 1)
        ]
        units = [unit_of[k[0]] for k in slot_keys]
        # DES-08/09: decide the lift from the finished crate's gross weight. A layout no
        # structure can carry (DES-10) is skipped. gross ≥ parts mass, so a crate whose parts
        # alone exceed the person-lift limit needs a forklift: skip building the light version.
        lifts = (True,) if parts_kg > ds.person_lift_max_kg else (False, True)
        crate = None
        for forklift in lifts:
            try:
                built = _crate(1, label, units, layout, placements, forklift, settings)
            except DesignError as exc:
                failure = exc
                continue
            if forklift or built.gross_kg <= ds.person_lift_max_kg:
                crate = built
                break
        if crate is None:
            continue
        if cap is not None and crate.gross_kg > cap:
            over_cap = crate  # DES-16: a hard limit, not a cost
            continue
        score = (layout.on_end, crate.cost.total, layout.volume_mm3, index)
        if best is None or score < best[0]:
            best = (score, crate)
    first = keys[0][0]
    if best is None and over_cap is not None:
        raise DesignError(
            f"{label}: the crate weighs {over_cap.gross_kg:g} kg, over the "
            f"max_crate_gross_kg limit of {cap:g} kg",
            part_id=first,
            rule="DES-16",
        )
    if best is None:
        raise DesignError(
            f"{label}: no crate layout passes the strength rules: {failure.message}",
            part_id=first,
            rule="DES-10",
        )
    return best[1]


def finish(crate: CrateDesign, crate_no: int, settings: Settings) -> CrateDesign:
    """Number a kept crate and add its restraint table (DES-07), which is only needed for the
    crates that are kept."""
    return crate.model_copy(
        update={
            "crate_no": crate_no,
            "restraints": structure.restraints(
                crate.placements, crate.members, settings, crate.foam_blocks
            ),
        }
    )


def design_order(order: Order, settings: Settings, parts_per_package: int | None = None) -> Design:
    """Design the whole order: split it into crates by the lowest total cost (SPL-01..06) and
    design each crate. `parts_per_package` caps the parts per crate (SPL-07, test-only in
    phase 1); None means no cap.

    Raises DesignError naming the part and the rule when a part cannot be crated (DES-16).
    """
    result = splitter.split(
        splitter.instances(order),
        lambda keys: design_crate(keys, order, settings),
        settings,
        order,
        parts_per_package,
    )
    crates = [finish(c, no, settings) for no, c in enumerate(result.crates, 1)]
    return Design(
        order_id=order.order_id,
        config_hash=settings.config_hash,
        crates=crates,
        chosen_split=result.chosen,
        alternatives=result.alternatives,
        notes=[*PROTOTYPE_NOTES, *result.notes],
    )
