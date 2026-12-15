"""Simple, explainable strength rules (DES-10, spec §4.3 Strength).

A member's capacity over a span is its catalog rating, the spread load a 1 m simple span
carries (`allowable_udl_kg_per_m_at_1m`), scaled to the span: udl(s) = udl₁ × (1 m / s)²,
so the total load over the span is udl(s) × s = udl₁ × 1000 / s_mm (kg). The catalog
rates boards on edge and sheets flat over their full width, so the capacity is scaled by
the section's bending modulus (physics, not a business value):

- a board laid flat, or pushed across its thickness: × thickness / width;
- a strip of sheet narrower or wider than the catalog sheet: × strip / sheet width.

Load shares (each check says which rule it used):

- Floor deck: spans between the centres of the skids or runners; each span carries the
  bottom-tier units over it, each unit shared by the length of its footprint in the span.
- Bearers: each unit's mass shared equally by the bearers under it, over the shorter of
  the bearer's length and the deck's longest span (they lie on the deck).
- Intermediate decks: the tier's units, across the interior width between the wall cleats.
- Skids and runners: the gross weight shared equally, over `skid_support_span_mm`
  (capped at the skid's length): the crate lifted or set down on two supports.
- Wall and end panels: the contents × `lateral_load_factor_g`, spread over the panel,
  each bay spanning between two vertical cleats.
- Blocking: the heavier neighbouring unit × `lateral_load_factor_g`, over its length.
- Hold-downs: their share of each heavy top unit × `lateral_load_factor_g`, wall to wall.

On a failure, `strengthen` returns the next choice: the next stronger catalog item that
still fits, else one more member. If neither is possible the crate is infeasible:
`DesignError(rule="DES-10")`.
"""

from __future__ import annotations

from ..config import LumberItem, Settings
from ..errors import DesignError
from ..model.design import Member, Placement, StrengthCheck
from .structure import EPS, Choice, Frame, opening_mm, overlap, size_of, span_of, vertical_count


def capacity_kg(item: LumberItem, span_mm: float, factor: float = 1.0) -> float:
    """Total load the member carries over `span_mm` (simple beam rule)."""
    return item.allowable_udl_kg_per_m_at_1m * factor * 1000 / span_mm


def flat(item: LumberItem) -> float:
    """Bending factor of a board laid flat (or pushed across its thickness)."""
    return item.thickness_mm / item.width_mm


def _labels(ms: list[Member]) -> str:
    return ms[0].label if len(ms) == 1 else f"{ms[0].label}–{ms[-1].label}"


def _rng(p: Placement, axis: int) -> tuple[float, float]:
    start = (p.x, p.y, p.z)[axis]
    return start, start + p.size[axis]


def _centres(members: list[Member], axis: int) -> list[float]:
    return sorted({round(sum(span_of(m.box, axis)) / 2, 3) for m in members})


def _panels(pieces: list[Member]) -> list[list[Member]]:
    """Sheet pieces grouped into panels: same thin axis and same position on it."""
    groups: dict[tuple[int, float], list[Member]] = {}
    for m in pieces:
        sz = size_of(m.box)
        n = min(range(3), key=lambda i: sz[i])
        groups.setdefault((n, span_of(m.box, n)[0]), []).append(m)
    return list(groups.values())


def _plane_size(pieces: list[Member]) -> tuple[float, float]:
    """The two in-plane sizes of a panel made of sheet pieces, longer first."""
    sz = size_of(pieces[0].box)
    n = min(range(3), key=lambda i: sz[i])
    sizes = [
        max(span_of(m.box, a)[1] for m in pieces) - min(span_of(m.box, a)[0] for m in pieces)
        for a in range(3)
        if a != n
    ]
    return max(sizes), min(sizes)


def _near(b, p: Placement) -> bool:
    """Cheap pre-filter: the member's box touches or overlaps the unit's footprint."""
    return not (
        b.x1 < p.x - EPS
        or b.x0 > p.x + p.size[0] + EPS
        or b.y1 < p.y - EPS
        or b.y0 > p.y + p.size[1] + EPS
    )


def _beside(m: Member, p: Placement) -> bool:
    """A blocking piece against one of a unit's four sides."""
    for axis in (0, 1):
        lo, hi = span_of(m.box, axis)
        u0, u1 = _rng(p, axis)
        other = 1 - axis
        if (abs(hi - u0) < EPS or abs(lo - u1) < EPS) and overlap(
            *span_of(m.box, other), *_rng(p, other)
        ) > EPS:
            return True
    return False


def check(
    frame: Frame,
    placements: list[Placement],
    masses: list[float],
    interior: tuple[float, float, float],
    gross_kg: float,
    settings: Settings,
) -> list[StrengthCheck]:
    """Every DES-10 check for one built crate, in a fixed order."""
    s, g = settings, settings.design.lateral_load_factor_g
    L, W, _ = interior
    mass = {id(p): m for p, m in zip(placements, masses, strict=True)}
    by_role: dict[str, list[Member]] = {}
    for m in frame.members:
        by_role.setdefault(m.role, []).append(m)
    out: list[StrengthCheck] = []

    def add(member: str, role: str, item: LumberItem, rule: str, span, load, factor) -> None:
        out.append(
            StrengthCheck(
                member=member,
                role=role,
                catalog_item=item.id,
                rule=rule,
                span_mm=round(span, 1),
                load_kg=round(load, 2),
                capacity_kg=round(capacity_kg(item, span, factor), 2),
            )
        )

    # Floor deck between the base members
    base = by_role.get("skid", []) + by_role.get("runner", [])
    axis = 1 if frame.base_along_x else 0  # the deck spans across the base members
    centres = _centres(base, axis)
    deck = by_role["floor_deck"]
    strip = max(span_of(m.box, 1 - axis)[1] for m in deck) - min(
        span_of(m.box, 1 - axis)[0] for m in deck
    )
    item = s.lumber(deck[0].catalog_item)
    bottom = [p for p in placements if p.tier == 0]
    for c0, c1 in zip(centres, centres[1:], strict=False):
        load = sum(mass[id(p)] * overlap(*_rng(p, axis), c0, c1) / p.size[axis] for p in bottom)
        add(_labels(deck), "floor_deck", item, "bottom-tier units over this span, by footprint",
            c1 - c0, load, strip / item.width_mm)  # fmt: skip
    longest = max((c1 - c0 for c0, c1 in zip(centres, centres[1:], strict=False)), default=L)

    # Bearers: each unit shared equally by the bearers under it
    bearers = by_role.get("floor_bearer", [])
    under = {
        id(p): [
            m
            for m in bearers
            if abs(m.box.z1 - p.z) < EPS
            and overlap(*span_of(m.box, 0), *_rng(p, 0)) > EPS
            and overlap(*span_of(m.box, 1), *_rng(p, 1)) > EPS
        ]
        for p in placements
    }
    bearer_load: dict[int, float] = {}
    for p in placements:
        for m in under[id(p)]:
            bearer_load[id(m)] = bearer_load.get(id(m), 0.0) + mass[id(p)] / len(under[id(p)])
    for m in bearers:
        item = s.lumber(m.catalog_item)
        load = bearer_load.get(id(m), 0.0)
        span = min(m.length_mm, longest if abs(m.box.z0) < EPS else W)
        add(m.label, "floor_bearer", item, "units on it, shared by the bearers under each",
            span, load, flat(item))  # fmt: skip

    # Intermediate decks, one check per upper tier
    decks = [m for m in by_role.get("support", []) if m.label.startswith("I")]
    for k in sorted({p.tier for p in placements if p.tier > 0}):
        units = [p for p in placements if p.tier == k]
        below = min(min(m.box.z1 for m in under[id(p)]) for p in units if under[id(p)])
        mine = [m for m in decks if abs(m.box.z1 - (below - _thick(s, under, units))) < EPS]
        if not mine:
            continue
        item = s.lumber(mine[0].catalog_item)
        add(_labels(mine), "support", item, f"tier {k + 1} units, wall cleat to wall cleat",
            W, sum(mass[id(p)] for p in units), L / item.width_mm)  # fmt: skip

    # Skids or runners: the gross weight shared equally
    for m in base:
        item = s.lumber(m.catalog_item)
        span = min(m.length_mm, s.structure.skid_support_span_mm)
        factor = 1.0 if m.role == "skid" else flat(item)  # skids on edge, runners flat
        add(m.label, m.role, item, "gross weight shared equally, lifted on two supports",
            span, gross_kg / len(centres), factor)  # fmt: skip

    # Wall and end panels: one bay between two vertical cleats
    contents = sum(masses)
    cw = s.lumber(s.structure.cleat_item).width_mm
    for role in ("wall_panel", "end_panel"):
        for panel in _panels(by_role.get(role, [])):
            long_len, short_len = _plane_size(panel)
            bay = (long_len - cw) / (vertical_count(s, frame.choice, long_len) - 1)
            item = s.lumber(panel[0].catalog_item)
            add(_labels(panel), role, item,
                "contents × lateral g over the panel, one bay between vertical cleats",
                bay, contents * g * bay / long_len, short_len / item.width_mm)  # fmt: skip

    # Blocking: the heavier neighbouring unit × lateral g, pushed across its thickness
    heavy = [p for p in placements if p.blocked]
    for m in by_role.get("blocking", []):
        item = s.lumber(m.catalog_item)
        near = [mass[id(p)] for p in heavy if _near(m.box, p) and _beside(m, p)]
        add(m.label, "blocking", item, "heavier neighbouring unit × lateral g",
            m.length_mm, max(near, default=0.0) * g, flat(item))  # fmt: skip

    # Hold-downs, laid flat: each heavy top unit shared by the hold-downs across it
    holds = by_role.get("hold_down", [])
    top = max((p.tier for p in placements), default=0)
    hold_load: dict[int, float] = {}
    for p in heavy:
        if p.tier != top:
            continue  # lower tiers are held down by the intermediate deck above them
        across = [h for h in holds if overlap(h.box.x0, h.box.x1, p.x, p.x + p.size[0]) > EPS]
        for h in across:
            hold_load[id(h)] = hold_load.get(id(h), 0.0) + mass[id(p)] * g / len(across)
    for h in holds:
        item = s.lumber(h.catalog_item)
        add(h.label, "hold_down", item, "heavy top units × lateral g, shared by hold-downs",
            h.length_mm, hold_load.get(id(h), 0.0), flat(item))  # fmt: skip
    return out


def _thick(settings: Settings, under: dict, units: list[Placement]) -> float:
    """Thickness of the bearers the tier stands on (the deck lies just below them)."""
    for p in units:
        if under[id(p)]:
            return settings.lumber(under[id(p)][0].catalog_item).thickness_mm
    return 0.0


def _strength(item: LumberItem, flat_board: bool) -> float:
    return item.allowable_udl_kg_per_m_at_1m * (flat(item) if flat_board else 1.0)


def next_stronger(
    settings: Settings, current: str, *, flat_board: bool = False, fits=lambda i: True
) -> str | None:
    """The weakest catalog item of the same kind that is stronger than `current` and fits."""
    cur = settings.lumber(current)
    options = [
        i
        for i in settings.lumber_catalog
        if i.kind == cur.kind and fits(i) and _strength(i, flat_board) > _strength(cur, flat_board)
    ]
    if not options:
        return None
    return min(options, key=lambda i: (_strength(i, flat_board), i.id)).id


def strengthen(
    frame: Frame,
    failed: StrengthCheck,
    placements: list[Placement],
    interior: tuple[float, float, float],
    settings: Settings,
) -> Choice:
    """The next choice after `failed`: a stronger catalog item, else one more member.
    Raises DesignError (DES-10) when neither fits."""
    s, c = settings, frame.choice
    L, W, _ = interior
    role = failed.role
    same_t = s.lumber(failed.catalog_item).thickness_mm

    def same_thickness(i: LumberItem) -> bool:
        return abs(i.thickness_mm - same_t) < EPS

    nxt: Choice | None = None
    if role == "floor_deck":
        better = next_stronger(s, c.deck_item)
        nxt = c.with_(deck_item=better) if better else _more_base(frame, s)
    elif role == "floor_bearer":
        better = next_stronger(s, c.bearer_item, flat_board=True, fits=same_thickness)
        w = s.lumber(c.bearer_item).width_mm
        if better:
            nxt = c.with_(bearer_item=better)
        elif all((c.bearers_per_unit + 1) * w <= p.size[1] + EPS for p in placements):
            nxt = c.with_(bearers_per_unit=c.bearers_per_unit + 1)
    elif role == "skid":
        high = s.design.fork_opening_min_height_mm
        better = next_stronger(s, c.skid_item, fits=lambda i: i.width_mm >= high)
        nxt = c.with_(skid_item=better) if better else _more_base(frame, s)
    elif role == "runner":
        nxt = _more_base(frame, s)
    elif role in ("wall_panel", "end_panel"):
        better = next_stronger(s, c.panel_item)
        cw = s.lumber(s.structure.cleat_item).width_mm
        if better:
            nxt = c.with_(panel_item=better)
        elif failed.span_mm > 2 * cw:  # one more vertical still leaves room between them
            nxt = c.with_(extra_verticals=c.extra_verticals + 1)
    elif role == "blocking":
        better = next_stronger(s, c.blocking_item, flat_board=True, fits=same_thickness)
        nxt = c.with_(blocking_item=better) if better else None
    elif role == "hold_down":
        room = s.packaging.foam_min_wall_mm
        better = next_stronger(
            s, c.hold_down_item, flat_board=True, fits=lambda i: i.thickness_mm <= room
        )
        w = s.lumber(c.hold_down_item).width_mm
        heavy = [p for p in placements if p.blocked]
        if better:
            nxt = c.with_(hold_down_item=better)
        elif all((c.hold_downs_per_unit + 1) * w <= p.size[0] + EPS for p in heavy):
            nxt = c.with_(hold_downs_per_unit=c.hold_downs_per_unit + 1)
    # "support" (intermediate deck): its thickness sets the tier height, so nothing fits
    if nxt is None:
        raise DesignError(
            f"{failed.member} ({failed.catalog_item}, {role.replace('_', ' ')}) carries "
            f"{failed.load_kg:.1f} kg over {failed.span_mm:.0f} mm but is rated "
            f"{failed.capacity_kg:.1f} kg, and no stronger catalog item or extra member "
            "fits (DES-10)",
            rule="DES-10",
        )
    return nxt


def _more_base(frame: Frame, settings: Settings) -> Choice | None:
    """One more skid or runner, if the fork openings stay wide enough (DES-08)."""
    c = frame.choice
    deck = [m for m in frame.members if m.role == "floor_deck"]
    out_l = max(m.box.x1 for m in deck) - min(m.box.x0 for m in deck)
    out_w = max(m.box.y1 for m in deck) - min(m.box.y0 for m in deck)
    n = c.base_count + 1
    if frame.forklift:
        t = settings.lumber(c.skid_item).thickness_mm
        need = settings.design.fork_opening_min_width_mm
        if max(opening_mm(out_l, n, t), opening_mm(out_w, n, t)) < need:
            return None
    else:
        w = settings.lumber(settings.structure.runner_item).width_mm
        if n * w > out_w + EPS:
            return None
    return c.with_(base_count=n)
