"""render(design, order, settings) -> one self-contained HTML blueprint (BLP-01..12, A6).

The page is built from the design data only (BLP-16): header (BLP-02), order summary and parts
per crate (BLP-11), split rationale (SPL-06), one page per crate (BLP-03..09), cost (CST-07),
wood specification (BLP-12) and assumed values (CFG-05, CST-09). CSS and SVG are inline; there
are no links, scripts or fonts (spec §4.6).
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from jinja2 import Environment, PackageLoader, select_autoescape

from ..config import Settings
from ..cost.calculator import display_lines, total_of
from ..model.design import CrateDesign, Design, Member, SplitOption
from ..model.order import Order
from ..units import kg_to_lb, mm_to_in
from .svg_views import crate_views, label_key

_env = Environment(
    loader=PackageLoader("crate_designer.blueprint", "templates"),
    autoescape=select_autoescape(["html", "j2"]),
)

DIRECTIONS = ("-x", "+x", "-y", "+y", "-z", "+z")
EPS = 1e-6
Z_TOL_MM = 1.0  # members and tier floors are matched by height within this


def cents(value: Decimal) -> str:
    """Display rounding to the cent; values stay exact in the design data (CST-08)."""
    return str(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


_env.filters["money"] = cents


def _mm_in(dims: tuple[float, ...]) -> str:
    mm = " × ".join(f"{x:.0f}" for x in dims)
    inch = " × ".join(f"{mm_to_in(x):.1f}" for x in dims)
    return f"{mm} mm ({inch} in)"


def compress(labels: list[str]) -> str:
    """Labels as a short list, runs of three or more written as ranges: B1–B4, B7, B9–B12."""
    out: list[str] = []
    run: list[tuple[str, int, str]] = []

    def flush() -> None:
        if len(run) > 2:
            out.append(f"{run[0][2]}–{run[-1][2]}")
        else:
            out.extend(r[2] for r in run)
        run.clear()

    for label in sorted(set(labels), key=label_key):
        head, num, _ = label_key(label)
        if run and (head != run[-1][0] or num != run[-1][1] + 1 or not num):
            flush()
        run.append((head, num, label))
    flush()
    return ", ".join(out)


def _width_of(m: Member, settings: Settings) -> float:
    """A member's width: the side that is neither its catalog thickness nor its length."""
    box = m.box
    dims = [box.x1 - box.x0, box.y1 - box.y0, box.z1 - box.z0]
    dims.remove(min(dims, key=lambda d: abs(d - settings.lumber(m.catalog_item).thickness_mm)))
    dims.remove(min(dims, key=lambda d: abs(d - m.length_mm)))
    return dims[0]


def cut_rows(crate: CrateDesign, settings: Settings) -> list[dict]:
    """The cut list with every member label of each row (BLP-05).

    The design's row label is a first–last range, which can take in labels of another size in
    between; the page lists the actual labels, found by matching each member to its row.
    """
    groups: dict[tuple, list[str]] = defaultdict(list)
    for m in crate.members:
        thick = settings.lumber(m.catalog_item).thickness_mm
        key = (m.role, m.catalog_item, round(m.length_mm), round(_width_of(m, settings)), thick)
        groups[key].append(m.label)
    rows = []
    for p in crate.cut_list:
        key = (p.role, p.catalog_item, round(p.length_mm), round(p.width_mm), p.thickness_mm)
        labels = groups.get(key, [])
        rows.append({"p": p, "labels": compress(labels) if len(labels) == p.qty else p.label})
    return rows


def packing_rows(crate: CrateDesign, order: Order) -> list[dict]:
    """One packing-list row per part ID in the crate, in part-ID order (BLP-05, BLP-11).

    A crate may hold several part IDs and order lines; `units[i]` belongs to `placements[i]`."""
    by_part: dict[str, list[int]] = defaultdict(list)
    for i, p in enumerate(crate.placements):
        by_part[p.part_id].append(i)
    rows = []
    for pid in sorted(by_part):
        idx = by_part[pid]
        unit = crate.units[idx[0]]
        part = order.parts.get(pid)
        rows.append(
            {
                "part_id": pid,
                "name": part.name if part else "",
                "qty": len(idx),
                "lines": ", ".join(map(str, sorted({crate.placements[i].line_no for i in idx}))),
                "instances": compress([f"#{crate.placements[i].instance_no}" for i in idx]),
                "outer": _mm_in(unit.outer),
                "inside": _mm_in(unit.box_inside),
                "wrap_m2": unit.wrap_area_m2,
                "box_m2": unit.box_area_m2,
            }
        )
    return rows


def securing_rows(crate: CrateDesign) -> list[dict]:
    """Per packed unit, what holds it in each direction (BLP-09, DES-07)."""
    held: dict[tuple[str, int], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for r in crate.restraints:
        held[(r.part_id, r.instance_no)][r.direction].append(r.by)
    rows = []
    for p in sorted(crate.placements, key=lambda p: (p.part_id, p.instance_no)):
        by = held.get((p.part_id, p.instance_no), {})
        rows.append(
            {
                "unit": f"{p.part_id} #{p.instance_no}",
                "tier": p.tier + 1,
                "cells": [", ".join(by.get(d, [])) or "—" for d in DIRECTIONS],
            }
        )
    return rows


def _labels(crate: CrateDesign, *roles: str) -> list[str]:
    return [m.label for m in crate.members if m.role in roles]


def _tier_floors(crate: CrateDesign, tiers: list[int]) -> list[float]:
    """The z of each tier's floor: 0 for the bottom tier, else the top of the highest support
    member below the tier's lowest box (its intermediate deck)."""
    floors = []
    for t in tiers:
        bottom = min(p.z for p in crate.placements if p.tier == t)
        decks = [m.box.z1 for m in crate.members if m.role == "support" and m.box.z1 <= bottom]
        floors.append(max(decks) if t and decks else 0.0)
    return floors


def _tier_index(z0: float, floors: list[float]) -> int:
    """The tier a member standing at height z0 belongs to: the highest floor at or below it."""
    return max((i for i, f in enumerate(floors) if z0 >= f - Z_TOL_MM), default=0)


def assembly_steps(crate: CrateDesign, order: Order, settings: Settings) -> list[str]:
    """Numbered steps in build order (BLP-08, spec §4.6), naming the members and foam blocks by
    label: wrap and box, base, floor, bearers and blocking, load the units, foam, walls, top
    foam, hold-downs, lid.

    The walls go up before the hold-downs, because the fastener schedule screws the hold-downs to
    the side walls, and before an upper tier, whose deck rests on cleats on the side walls."""
    pk, fa = settings.packaging, settings.fasteners
    steps: list[str] = []
    parts = ", ".join(f"{r['qty']} × {r['part_id']}" for r in packing_rows(crate, order))
    steps.append(
        f"Wrap each part ({parts}) in {pk.wrap_layers} layers of bubble wrap and put it alone in "
        f"its own box, as the packing list says. Tape the box shut and write the part ID and "
        f"instance number on it."
    )
    skids, runners = _labels(crate, "skid"), _labels(crate, "runner")
    if skids:
        steps.append(f"Lay the skids {compress(skids)} on edge, parallel, as the end views show.")
    elif runners:
        steps.append(f"Lay the runners {compress(runners)} flat, parallel, as the end views show.")
    base = "skid" if skids else "runner"
    steps.append(
        f"Nail the floor deck {compress(_labels(crate, 'floor_deck'))} onto the base, every "
        f"{fa.nail_spacing_mm:.0f} mm along each {base}."
    )
    tiers = sorted({p.tier for p in crate.placements})
    floors = _tier_floors(crate, tiers)
    handholds = _labels(crate, "handhold")
    has_walls = bool(_labels(crate, "wall_panel", "end_panel"))
    wall_step = (
        f"Fasten the side panels {compress(_labels(crate, 'wall_panel'))} and the end panels "
        f"{compress(_labels(crate, 'end_panel'))}, with their cleats "
        f"{compress(_labels(crate, 'wall_cleat'))} on the outside, and nail along the bottom "
        f"edge into the deck."
        + (f" Screw the handholds {compress(handholds)} to the end panels." if handholds else "")
    )
    walls_done = False
    for i, t in enumerate(tiers):
        if i:
            if has_walls and not walls_done:
                steps.append(
                    wall_step + " The walls go up now, because the next deck rests on them."
                )
                walls_done = True
            sup = [m for m in crate.members if m.role == "support"]
            deck = [m.label for m in sup if abs(m.box.z1 - floors[i]) < Z_TOL_MM]
            cleats = [m.label for m in sup if m.box.z1 < floors[i] - Z_TOL_MM]
            steps.append(
                f"Nail the support cleats {compress(cleats) or '—'} to the side walls and lay the "
                f"intermediate deck {compress(deck) or '—'} on them, over tier {i}."
            )
        for role, text in (
            ("floor_bearer", "Nail the bearers {} for tier {} along the deck, under the boxes "
             "as the plan view shows."),
            ("blocking", "Screw the blocking {} for tier {} to the deck "
             f"({fa.screws_per_blocking} screws each). It holds every box over "
             f"{pk.foam_only_max_kg:.0f} kg on all four sides."),
        ):  # fmt: skip
            here = [
                m.label
                for m in crate.members
                if m.role == role and _tier_index(m.box.z0, floors) == i
            ]
            if here:
                steps.append(text.format(compress(here), i + 1))
        load: dict[str, int] = defaultdict(int)
        for p in crate.placements:
            if p.tier == t:
                load[p.part_id] += 1
        listed = ", ".join(f"{n} × {pid}" for pid, n in sorted(load.items()))
        steps.append(
            f"Set the boxes of tier {i + 1} on the bearers as the loading plan shows ({listed})."
        )
    unit_top = max((p.z + p.size[2] for p in crate.placements), default=0.0)
    holds = _labels(crate, "hold_down")
    hold_z = min((m.box.z0 for m in crate.members if m.role == "hold_down"), default=None)
    side = [f.label for f in crate.foam_blocks if f.box.z0 < unit_top - EPS]
    top = [f for f in crate.foam_blocks if f.box.z0 >= unit_top - EPS]
    under = [f.label for f in top if hold_z is not None and f.box.z1 <= hold_z + EPS]
    over = [f.label for f in top if f.label not in under]
    if side:
        steps.append(
            f"Cut the foam blocks from the foam cut list and fit, by label, {compress(side)} "
            f"between and around the boxes. No box may move."
        )
    if has_walls and not walls_done:
        steps.append(wall_step)
    if under:
        steps.append(f"Lay the top foam {compress(under)} on the boxes.")
    if holds:
        steps.append(
            f"Lay the hold-downs {compress(holds)} across the top foam, wall to wall, and screw "
            f"each to the side walls ({fa.screws_per_hold_down} screws each). They press through "
            f"the foam, never on the boxes."
        )
    if over:
        what = "the rest of the top foam" if under else "the top foam"
        steps.append(f"Fit {what} {compress(over)}.")
    steps.append(
        f"Put on the lid {compress(_labels(crate, 'lid'))} with its cleats "
        f"{compress(_labels(crate, 'lid_cleat'))} on top, and screw it down every "
        f"{fa.lid_screw_spacing_mm:.0f} mm round the edge."
    )
    steps.append(
        f"Mark crate {crate.crate_no} with the order ID, its gross weight "
        f"({crate.gross_kg:.1f} kg, {kg_to_lb(crate.gross_kg):.0f} lb) and how it is lifted."
    )
    return steps


def lifting(crate: CrateDesign, settings: Settings) -> str:
    """How the crate is lifted (BLP-09, DES-08, DES-09)."""
    limit = settings.design.person_lift_max_kg
    gross = f"Gross {crate.gross_kg:.1f} kg ({kg_to_lb(crate.gross_kg):.0f} lb)"
    if crate.lift.kind == "forklift":
        return (
            f"{crate.lift.details} {gross}, over the {limit:.0f} kg person-lift limit: lift only "
            f"with a forklift or pallet jack, forks fully under the crate between the skids."
        )
    hh = compress(_labels(crate, "handhold")) or "on the end panels"
    return (
        f"{crate.lift.details} {gross}, within the {limit:.0f} kg person-lift limit: two people "
        f"lift it by the handholds {hh}."
    )


def split_rationale(design: Design) -> dict:
    """The chosen split against every recorded alternative (SPL-06)."""
    chosen = design.chosen_split
    others: list[SplitOption] = [
        a
        for a in design.alternatives
        if (a.description, a.total_cost) != (chosen.description, chosen.total_cost)
    ]
    rows = [{"o": chosen, "chosen": True, "diff": None}]
    rows += [{"o": a, "chosen": False, "diff": a.total_cost - chosen.total_cost} for a in others]
    return {
        "chosen": chosen,
        "rows": rows,
        "others": others,
        "cheapest": all(chosen.total_cost <= a.total_cost for a in others),
    }


def wood_rows(design: Design, settings: Settings) -> list[dict]:
    """Every catalog item the crates use, with how many pieces (BLP-12)."""
    counts: dict[str, int] = defaultdict(int)
    for c in design.crates:
        for m in c.members:
            counts[m.catalog_item] += 1
    return [{"item": settings.lumber(name), "count": counts[name]} for name in sorted(counts)]


def render(
    design: Design, order: Order, settings: Settings, generated: datetime | None = None
) -> str:
    generated = generated or datetime.now(timezone.utc)
    crates = []
    line_crates: dict[int, set[int]] = defaultdict(set)
    for c in design.crates:
        for p in c.placements:
            line_crates[p.line_no].add(c.crate_no)
        views = crate_views(c)
        wanted = {m.label for m in c.members} | {f.label for f in c.foam_blocks}
        crates.append(
            {
                "c": c,
                "interior": _mm_in(c.interior),
                "outer": _mm_in(c.outer),
                "gross_lb": kg_to_lb(c.gross_kg),
                "views": views,
                "label_counts": (len({m.label for m in c.members}), len(c.foam_blocks)),
                "missing_labels": compress(sorted(wanted - views.labels)),
                "packing": packing_rows(c, order),
                "cut_rows": cut_rows(c, settings),
                "securing": securing_rows(c),
                "lifting": lifting(c, settings),
                "steps": assembly_steps(c, order, settings),
                "cost_lines": display_lines(c.cost) if c.cost else [],
            }
        )
    return _env.get_template("blueprint.html.j2").render(
        design=design,
        order=order,
        settings=settings,
        crates=crates,
        line_crates={k: ", ".join(map(str, sorted(v))) for k, v in line_crates.items()},
        packed_total=sum(len(c.placements) for c in design.crates),  # = order total (SPL-01)
        split=split_rationale(design),
        wood=wood_rows(design, settings),
        prototype=any(n.startswith("PROTOTYPE") for n in design.notes),
        generated=generated.strftime("%Y-%m-%d %H:%M UTC"),
        total_gross_lb=kg_to_lb(design.total_gross_kg),
        assumed=settings.assumed_values(),
        cur=settings.cost.currency,
        total_lines=display_lines(total_of(design.costs)) if design.costs else [],
    )
