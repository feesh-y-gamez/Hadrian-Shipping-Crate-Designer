"""Builds the crate around its packed units (DES-01, DES-06..09): base (skids or runners),
floor deck, bearers, intermediate decks for upper tiers, walls, ends, lid, cleats,
handholds, wooden blocking and hold-downs. Every member is a catalog item with a position.

Coordinates (mm): the interior's min corner is (0, 0, 0); x runs along the length, y across,
z up. The floor deck lies below z = 0, the walls outside 0..L and 0..W, the lid above H.
Sheets are cut into pieces no larger than the catalog sheet, and boards no longer than the
catalog board (DES-01). Every member choice comes from the `[structure]` config section;
`Choice` holds the ones the strength rules may change (DES-10, `strength.py`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from ..config import Settings
from ..model.design import Box3, CutPiece, Fastener, FoamBlock, Lift, Member, Placement, Restraint

EPS = 1e-6
Range = tuple[float, float]


@dataclass(frozen=True)
class Choice:
    """The member choices that the strength rules may change (spec §4.3, DES-10)."""

    deck_item: str
    skid_item: str
    panel_item: str
    bearer_item: str
    blocking_item: str
    hold_down_item: str
    base_count: int  # skids (forklift) or runners (person lift)
    bearers_per_unit: int
    extra_verticals: int  # vertical panel cleats added beyond the spacing rule
    hold_downs_per_unit: int

    def with_(self, **changes) -> Choice:
        return replace(self, **changes)


def initial_choice(settings: Settings, forklift: bool) -> Choice:
    st = settings.structure
    return Choice(
        deck_item=st.deck_item,
        skid_item=st.skid_item,
        panel_item=st.panel_item,
        bearer_item=st.bearer_item,
        blocking_item=st.blocking_item,
        hold_down_item=st.hold_down_item,
        base_count=st.skid_count if forklift else 2,  # two runners, one each side
        bearers_per_unit=st.bearers_per_row,
        extra_verticals=0,
        hold_downs_per_unit=1,
    )


@dataclass(frozen=True)
class Frame:
    """A built crate structure."""

    members: list[Member]
    outer: tuple[float, float, float]
    lift: Lift
    choice: Choice
    forklift: bool
    base_along_x: bool  # skids or runners run along x (else along y)


def _box(r: dict[int, Range]) -> Box3:
    return Box3(
        x0=round(r[0][0], 3), y0=round(r[1][0], 3), z0=round(r[2][0], 3),
        x1=round(r[0][1], 3), y1=round(r[1][1], 3), z1=round(r[2][1], 3),
    )  # fmt: skip


def size_of(box: Box3) -> tuple[float, float, float]:
    return (box.x1 - box.x0, box.y1 - box.y0, box.z1 - box.z0)


def span_of(box: Box3, axis: int) -> Range:
    return ((box.x0, box.x1), (box.y0, box.y1), (box.z0, box.z1))[axis]


def overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def _tiles(length: float, limit: float) -> list[Range]:
    """Cut [0, length) into equal pieces no longer than `limit`."""
    n = max(1, math.ceil(length / limit - EPS))
    step = length / n
    return [(i * step, (i + 1) * step) for i in range(n)]


def _evenly(lo: float, hi: float, width: float, n: int) -> list[float]:
    """Start positions of `n` pieces `width` wide, spread evenly from lo to hi."""
    if n == 1:
        return [(lo + hi - width) / 2]
    step = (hi - lo - width) / (n - 1)
    return [lo + i * step for i in range(n)]


class _Builder:
    def __init__(self, settings: Settings) -> None:
        self.s = settings
        self.members: list[Member] = []
        self._n: dict[str, int] = {}

    def _add(self, prefix: str, role: str, item: str, length: float, r: dict) -> None:
        self._n[prefix] = self._n.get(prefix, 0) + 1
        self.members.append(
            Member(
                label=f"{prefix}{self._n[prefix]}",
                role=role,
                catalog_item=item,
                length_mm=round(length, 3),
                box=_box(r),
            )
        )

    def board(self, prefix: str, role: str, item: str, along: int, r: dict[int, Range]) -> None:
        """A board lying along axis `along` (0 = x, 1 = y, 2 = z) over the ranges `r`.
        A board longer than the catalog board is cut into equal pieces (DES-01)."""
        lo, hi = r[along]
        for t0, t1 in _tiles(hi - lo, self.s.lumber(item).max_length_mm):
            self._add(prefix, role, item, t1 - t0, {**r, along: (lo + t0, lo + t1)})

    def sheet(self, prefix: str, role: str, item: str, normal: int, r: dict[int, Range]) -> None:
        """A flat panel, thickness along `normal`, over the ranges `r`, cut into the fewest
        pieces no larger than the catalog sheet (either way round)."""
        cat = self.s.lumber(item)
        a, b = (i for i in range(3) if i != normal)
        da, db = r[a][1] - r[a][0], r[b][1] - r[b][0]
        best = None
        for la, lb in ((cat.max_length_mm, cat.width_mm), (cat.width_mm, cat.max_length_mm)):
            ta, tb = _tiles(da, la), _tiles(db, lb)
            if best is None or len(ta) * len(tb) < len(best[0]) * len(best[1]):
                best = (ta, tb)
        for a0, a1 in best[0]:
            for b0, b1 in best[1]:
                piece = {
                    normal: r[normal],
                    a: (r[a][0] + a0, r[a][0] + a1),
                    b: (r[b][0] + b0, r[b][0] + b1),
                }
                self._add(prefix, role, item, max(a1 - a0, b1 - b0), piece)


def opening_mm(span: float, count: int, thickness: float) -> float:
    """Clear opening between `count` evenly spread skids across `span` (DES-08)."""
    return (span - count * thickness) / (count - 1)


def base_height(settings: Settings, forklift: bool, choice: Choice | None = None) -> float:
    st = settings.structure
    if forklift:
        return settings.lumber(choice.skid_item if choice else st.skid_item).width_mm
    return settings.lumber(st.runner_item).thickness_mm


def vertical_count(settings: Settings, choice: Choice, long_len: float) -> int:
    """Vertical cleats on a panel `long_len` long: at most `cleat_spacing_mm` apart."""
    st = settings.structure
    return max(2, math.ceil(long_len / st.cleat_spacing_mm - EPS) + 1) + choice.extra_verticals


def build(
    interior: tuple[float, float, float],
    placements: list[Placement],
    tier_z0: list[float],
    forklift: bool,
    choice: Choice,
    settings: Settings,
) -> Frame:
    """Every member of the crate, the outer size and the lift (DES-01, DES-06..09).
    `tier_z0[k]` is where tier k's units stand (the top of its bearers)."""
    s, st = settings, settings.structure
    b = _Builder(settings)
    L, W, H = interior
    pt = s.lumber(choice.panel_item).thickness_mm
    cleat = s.lumber(st.cleat_item)
    ct, cw = cleat.thickness_mm, cleat.width_mm
    wall = pt + ct
    out_l, out_w = L + 2 * wall, W + 2 * wall
    dt = s.lumber(choice.deck_item).thickness_mm
    bearer = s.lumber(choice.bearer_item)
    need = s.design.fork_opening_min_width_mm

    # Base under the deck: skids (DES-08) or runners (DES-09)
    if forklift:
        skid = s.lumber(choice.skid_item)
        k = choice.base_count
        along_x = opening_mm(out_w, k, skid.thickness_mm) >= need
        z = (-dt - skid.width_mm, -dt)  # stood on edge: its width is the opening height
        run, cross = ((0, (-wall, L + wall)), (1, (-wall, W + wall)))[:: 1 if along_x else -1]
        for c in _evenly(*cross[1], skid.thickness_mm, k):
            b.board("S", "skid", choice.skid_item, run[0],
                    {run[0]: run[1], cross[0]: (c, c + skid.thickness_mm), 2: z})  # fmt: skip
        opening = opening_mm(out_w if along_x else out_l, k, skid.thickness_mm)
        entry = "both ends" if along_x else "both long sides"
        details = (
            f"Forklift: {k} skids ({choice.skid_item} on edge, {skid.width_mm:.0f} mm high), "
            f"fork openings {opening:.0f} mm wide, entry from {entry}."
        )
        if opening < need:
            details += " WARNING: openings are narrower than the configured minimum."
    else:
        runner = s.lumber(st.runner_item)
        along_x = True
        z = (-dt - runner.thickness_mm, -dt)  # laid flat
        for y in _evenly(-wall, W + wall, runner.width_mm, choice.base_count):
            b.board("R", "runner", st.runner_item, 0,
                    {0: (-wall, L + wall), 1: (y, y + runner.width_mm), 2: z})  # fmt: skip
        details = "Two-person lift: handhold cleats on both end panels."

    # Floor deck over the whole outer footprint
    b.sheet("D", "floor_deck", choice.deck_item, 2,
            {0: (-wall, L + wall), 1: (-wall, W + wall), 2: (-dt, 0.0)})  # fmt: skip

    # DES-06: each upper tier stands on an intermediate deck laid on the tallest unit of the
    # tier below and carried by cleats on the side walls.
    floor_of = [0.0] + [z0 - bearer.thickness_mm for z0 in tier_z0[1:]]  # deck top per tier
    for zf in floor_of[1:]:
        b.sheet("I", "support", choice.deck_item, 2, {0: (0.0, L), 1: (0.0, W), 2: (zf - dt, zf)})
        for y in ((0.0, ct), (W - ct, W)):
            b.board(
                "C", "support", st.cleat_item, 0, {0: (0.0, L), 1: y, 2: (zf - dt - cw, zf - dt)}
            )
    # Bearers along x under every unit, on its tier's deck (DES-06)
    for p in placements:
        zf = floor_of[p.tier]
        n = max(1, min(choice.bearers_per_unit, math.floor(p.size[1] / bearer.width_mm + EPS)))
        for y in _evenly(p.y, p.y + p.size[1], bearer.width_mm, n):
            b.board("B", "floor_bearer", choice.bearer_item, 0, {
                0: (p.x, p.x + p.size[0]),
                1: (y, y + bearer.width_mm),
                2: (zf, zf + bearer.thickness_mm),
            })  # fmt: skip

    # Side panels overlap the ends; all cleats outside
    for y_panel, y_cleat in (((-pt, 0.0), (-wall, -pt)), ((W, W + pt), (W + pt, W + wall))):
        b.sheet(
            "W", "wall_panel", choice.panel_item, 1, {0: (-pt, L + pt), 1: y_panel, 2: (0.0, H)}
        )
        _panel_cleats(b, choice, "wall_cleat", 1, y_cleat, {0: (-pt, L + pt), 2: (0.0, H)})
    for x_panel, x_cleat in (((-pt, 0.0), (-wall, -pt)), ((L, L + pt), (L + pt, L + wall))):
        b.sheet("E", "end_panel", choice.panel_item, 0, {0: x_panel, 1: (0.0, W), 2: (0.0, H)})
        _panel_cleats(b, choice, "wall_cleat", 0, x_cleat, {1: (0.0, W), 2: (0.0, H)})
    extra_l = 0.0
    if not forklift:  # DES-09: a handhold cleat on the outside of each end
        hh = s.lumber(st.handhold_item)
        hl = min(st.handhold_length_mm, W)
        y0 = (W - hl) / 2
        for x in ((-wall - hh.thickness_mm, -wall), (L + wall, L + wall + hh.thickness_mm)):
            b.board("H", "handhold", st.handhold_item, 1,
                    {0: x, 1: (y0, y0 + hl), 2: (H - hh.width_mm, H)})  # fmt: skip
        extra_l = 2 * hh.thickness_mm

    # Lid over the walls, cleats on top
    b.sheet(
        "L",
        "lid",
        choice.panel_item,
        2,
        {0: (-wall, L + wall), 1: (-wall, W + wall), 2: (H, H + pt)},
    )
    _panel_cleats(b, choice, "lid_cleat", 2, (H + pt, H + pt + ct),
                  {0: (-wall, L + wall), 1: (-wall, W + wall)})  # fmt: skip

    # DES-07: wooden blocking round every heavy unit; hold-downs over the top heavy units
    _blocking(b, choice, placements, floor_of)
    _hold_downs(b, choice, placements, interior)

    out_h = base_height(s, forklift, choice) + dt + H + pt + ct
    outer = (round(out_l + extra_l), round(out_w), round(out_h))
    lift = Lift(kind="forklift" if forklift else "handholds", details=details)
    return Frame(b.members, outer, lift, choice, forklift, along_x)


def _panel_cleats(
    b: _Builder, choice: Choice, role: str, normal: int, at: Range, r: dict[int, Range]
) -> None:
    """Two cleats along a panel's long side, at its edges, and verticals across it at most
    `cleat_spacing_mm` apart (plus any the strength rules add)."""
    st = b.s.structure
    cw = b.s.lumber(st.cleat_item).width_mm
    a, c = sorted(r, key=lambda i: (-(r[i][1] - r[i][0]), i))  # a = long axis, c = short
    (a0, a1), (c0, c1) = r[a], r[c]
    for e in (c0, c1 - cw):
        b.board("C", role, st.cleat_item, a, {normal: at, a: (a0, a1), c: (e, e + cw)})
    length = max(c1 - c0 - 2 * cw, st.min_cleat_length_mm)
    mid = (c0 + c1) / 2
    for p in _evenly(a0, a1, cw, vertical_count(b.s, choice, a1 - a0)):
        b.board("C", role, st.cleat_item, c,
                {normal: at, a: (p, p + cw), c: (mid - length / 2, mid + length / 2)})  # fmt: skip


@dataclass
class _Piece:
    along: int  # axis the piece runs along (0 = x, 1 = y)
    thin: Range  # its thickness range on the other floor axis
    lo: float
    hi: float
    deck_top: float


def _blocking(b: _Builder, choice: Choice, placements: list[Placement], floor_of) -> None:
    """Blocking on edge on all four sides of every heavy unit, standing on its deck and
    screwed to it (DES-07). A piece two units share (the same gap) is made once."""
    cat = b.s.lumber(choice.blocking_item)
    t, h = cat.thickness_mm, cat.width_mm
    pieces: list[_Piece] = []
    for p in sorted(placements, key=lambda q: (q.tier, q.x, q.y, q.instance_no)):
        if not p.blocked:
            continue
        x0, y0, x1, y1 = p.x, p.y, p.x + p.size[0], p.y + p.size[1]
        zf = floor_of[p.tier]
        for new in (
            _Piece(1, (x0 - t, x0), y0, y1, zf),
            _Piece(1, (x1, x1 + t), y0, y1, zf),
            _Piece(0, (y0 - t, y0), x0, x1, zf),
            _Piece(0, (y1, y1 + t), x0, x1, zf),
        ):
            for q in pieces:
                if (
                    q.along == new.along
                    and abs(q.deck_top - zf) < EPS
                    and overlap(*q.thin, *new.thin) > EPS
                    and min(q.hi, new.hi) - max(q.lo, new.lo) >= -EPS
                ):
                    q.lo, q.hi = min(q.lo, new.lo), max(q.hi, new.hi)
                    break
            else:
                pieces.append(new)
    for q in pieces:
        r = {q.along: (q.lo, q.hi), 1 - q.along: q.thin, 2: (q.deck_top, q.deck_top + h)}
        b.board("K", "blocking", choice.blocking_item, q.along, r)


def _hold_downs(b: _Builder, choice: Choice, placements: list[Placement], interior) -> None:
    """Hold-downs laid flat on the top foam, from side wall to side wall, over every heavy
    unit in the top tier (DES-07): they press through the foam, never on the box."""
    L, W, H = interior
    top = max((p.tier for p in placements), default=0)
    heavy = sorted((p for p in placements if p.blocked and p.tier == top), key=lambda q: q.x)
    if not heavy:
        return
    cat = b.s.lumber(choice.hold_down_item)
    w, t = cat.width_mm, cat.thickness_mm
    placed: list[float] = []
    for p in heavy:
        for x in _evenly(p.x, p.x + p.size[0], min(w, p.size[0]), choice.hold_downs_per_unit):
            x = min(max(x, 0.0), L - w)
            if all(overlap(x, x + w, q, q + w) <= EPS for q in placed):
                placed.append(x)
    for x in sorted(placed):
        b.board(
            "T", "hold_down", choice.hold_down_item, 1, {0: (x, x + w), 1: (0.0, W), 2: (H - t, H)}
        )


def cut_list(members: list[Member], settings: Settings) -> list[CutPiece]:
    """Identical members grouped into cut-list rows, in member order (BLP-04, BLP-06)."""
    rows: dict[tuple, list[str]] = {}
    for m in members:
        cat = settings.lumber(m.catalog_item)
        dims = list(size_of(m.box))
        dims.remove(min(dims, key=lambda d: abs(d - cat.thickness_mm)))
        dims.remove(min(dims, key=lambda d: abs(d - m.length_mm)))
        key = (m.role, m.catalog_item, round(m.length_mm), round(dims[0]), cat.thickness_mm)
        rows.setdefault(key, []).append(m.label)
    out = []
    for (role, item, length, width, thick), labels in rows.items():
        if len(labels) <= 2:
            label = ", ".join(labels)
        else:
            label = f"{labels[0]}–{labels[-1]}"
        out.append(
            CutPiece(
                label=label,
                role=role,
                catalog_item=item,
                length_mm=length,
                width_mm=width,
                thickness_mm=thick,
                qty=len(labels),
            )
        )
    return out


def volume_m3(members: list[Member], inside: tuple[float, float, float] | None = None) -> float:
    """Total member volume, or only the part inside the interior box if `inside` is given."""
    total = 0.0
    for m in members:
        if inside is None:
            total += math.prod(size_of(m.box))
        else:
            total += math.prod(overlap(*span_of(m.box, i), 0.0, inside[i]) for i in range(3))
    return total / 1e9


def lumber_mass_kg(members: list[Member], settings: Settings) -> float:
    """Member volume × catalog density (DES-11)."""
    return sum(
        math.prod(size_of(m.box)) / 1e9 * settings.lumber(m.catalog_item).density_kg_m3
        for m in members
    )


def fasteners(members: list[Member], settings: Settings) -> list[Fastener]:
    """The fastener schedule from the per-joint rules in `[fasteners]` (DES-02, BLP-07).
    Only types in `materials.fastener_types` are used: a joint whose preferred type is not
    allowed uses the first allowed type."""
    f = settings.fasteners
    allowed = settings.materials.fastener_types
    by_role: dict[str, list[Member]] = {}
    for m in members:
        by_role.setdefault(m.role, []).append(m)

    def role(*names: str) -> list[Member]:
        return [m for n in names for m in by_role.get(n, [])]

    def along(ms: list[Member]) -> int:  # one nail every nail_spacing_mm, both ends
        return sum(math.ceil(m.length_mm / f.nail_spacing_mm - EPS) + 1 for m in ms)

    rows: list[tuple[str, int, str]] = []

    def add(preferred: str, count: int, where: str) -> None:
        if count > 0:
            rows.append((preferred if preferred in allowed else allowed[0], count, where))

    add("nail", along(role("skid", "runner")), "floor deck D to the skids or runners")
    add("nail", along(role("floor_bearer")), "bearers B to their deck")
    add("nail", along(role("wall_cleat")), "wall and end panels W, E to their cleats C")
    add("nail", along(role("lid_cleat")), "lid L to its cleats C")
    support_cleats = [m for m in role("support") if m.label.startswith("C")]
    add("nail", 2 * along(support_cleats),
        "deck-support cleats C to the side walls, and intermediate decks I onto them")  # fmt: skip
    walls = role("wall_panel", "end_panel")
    bottom = sum(max(size_of(m.box)[0], size_of(m.box)[1]) for m in walls if m.box.z0 <= EPS)
    add("nail", math.ceil(bottom / f.nail_spacing_mm - EPS), "walls to the floor deck, bottom edge")
    lids = role("lid")
    if lids:
        lx = max(m.box.x1 for m in lids) - min(m.box.x0 for m in lids)
        ly = max(m.box.y1 for m in lids) - min(m.box.y0 for m in lids)
        add("screw", math.ceil(2 * (lx + ly) / f.lid_screw_spacing_mm - EPS),
            "lid to the walls, round the edge (screwed so it can be opened)")  # fmt: skip
    add("screw", f.screws_per_blocking * len(role("blocking")), "blocking K to its deck")
    add("screw", f.screws_per_hold_down * len(role("hold_down")), "hold-downs T to the side walls")
    add("screw", f.screws_per_handhold * len(role("handhold")), "handholds H to the end panels")
    size = {"nail": f.nail_size, "screw": f.screw_size}
    return [Fastener(type=t, size=size[t], count=n, where=w) for t, n, w in rows]


def unit_label(p: Placement) -> str:
    return f"{p.part_id}#{p.instance_no}"


_FACES = (("+x", 0, 1), ("-x", 0, -1), ("+y", 1, 1), ("-y", 1, -1), ("+z", 2, 1), ("-z", 2, -1))


def restraints(
    placements: list[Placement],
    members: list[Member],
    settings: Settings,
    foam_blocks: list[FoamBlock] = (),
) -> list[Restraint]:
    """What stops each unit moving in each of the six directions (DES-07): the label of a
    member, a neighbouring unit or a foam block within `max_free_gap_mm`. Down: a bearer.
    Up: an intermediate deck or a hold-down (through the top foam, up to
    `foam_min_wall_mm` away). Sideways: blocking, then a touching unit. Otherwise the foam
    block with the largest contact area (DES-18, M5); "none" if nothing is there."""
    gap = settings.packaging.max_free_gap_mm
    room = max(gap, settings.packaging.foam_min_wall_mm)
    pools = {
        2: {
            -1: [m for m in members if m.role == "floor_bearer"],
            1: [m for m in members if m.role == "hold_down" or m.label.startswith("I")],
        },
    }
    blocking = [m for m in members if m.role == "blocking"]

    def rng(p: Placement, axis: int) -> Range:
        start = (p.x, p.y, p.z)[axis]
        return start, start + p.size[axis]

    def touches(p: Placement, axis: int, sign: int, other, reach: float = gap) -> bool:
        face = rng(p, axis)[1 if sign > 0 else 0]
        near = other(axis)[0 if sign > 0 else 1]
        if not -EPS <= (near - face) * sign <= reach + EPS:
            return False
        return all(overlap(*rng(p, i), *other(i)) > EPS for i in range(3) if i != axis)

    out: list[Restraint] = []
    for p in sorted(placements, key=lambda q: q.instance_no):
        for direction, axis, sign in _FACES:
            pool = pools[2][sign] if axis == 2 else blocking
            # a hold-down presses through the top foam, so it may sit up to the foam room away
            reach = room if direction == "+z" else gap
            by = next(
                (
                    m.label
                    for m in pool
                    if touches(p, axis, sign, lambda i, m=m: span_of(m.box, i), reach)
                ),
                None,
            )
            if by is None and direction != "-z":
                by = next(
                    (
                        unit_label(q)
                        for q in placements
                        if q is not p and touches(p, axis, sign, lambda i, q=q: rng(q, i))
                    ),
                    None,
                )
            if by is None:
                best = 0.0
                for f in foam_blocks:
                    if touches(p, axis, sign, lambda i, f=f: span_of(f.box, i)):
                        area = math.prod(
                            overlap(*rng(p, i), *span_of(f.box, i)) for i in range(3) if i != axis
                        )
                        if area > best + EPS:
                            best, by = area, f.label
            out.append(
                Restraint(
                    part_id=p.part_id,
                    instance_no=p.instance_no,
                    direction=direction,
                    by=by or "none",
                )
            )
    return out
