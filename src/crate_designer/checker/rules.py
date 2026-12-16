"""The independent checker: `check(design, settings) -> CheckReport` (M7, DES-12).

Each rule of spec §4.5 is re-implemented here from the requirements, using only the raw
design data (positions, sizes, masses, catalog items) and the configuration. Nothing is
imported from `design/` or `cost/` (spec §2.2; `tests/test_architecture.py`). The checker
recomputes the geometry, the gaps and the packaging instead of trusting the figures stored in
the design.

Not in phase 1 (Maxine, monitor log #133): the checker's own re-checks of strength (DES-10,
load against capacity per member) and gross weight (DES-11). They move to phase 2; until
then the designer's own strength checks and weight stand alone.

There is one result per rule per crate: `ok`, and a reason that names what failed (the first
few problems, then how many more).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict, computed_field

from crate_designer.checker import geometry as g
from crate_designer.config import LumberItem, Settings
from crate_designer.model.design import (
    CrateDesign,
    Design,
    FoamBlock,
    Member,
    PackedUnit,
    Placement,
)

GEOM_TOL_MM = 0.01  # positions and sizes computed by the designer agree with ours to this
WEIGHT_TOL_KG = 0.1  # packaging masses agree with ours to this (DES-17)
REL_TOL = 0.01  # areas and listed volumes agree with ours within 1 %
MAX_REASONS = 3  # problems spelled out per result; the rest are counted

SUPPORT_ROLES = {"floor_deck", "floor_bearer", "support"}  # what a unit may rest on (DES-06)
ROTATIONS = {(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)}


class CheckResult(BaseModel):
    """One rule's verdict for one crate."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    crate_no: int
    ok: bool
    reason: str


class CheckReport(BaseModel):
    """Every rule's verdict for every crate; `passed` only when all are ok (DES-12)."""

    model_config = ConfigDict(frozen=True)

    results: list[CheckResult]

    @computed_field
    @property
    def passed(self) -> bool:
        return all(r.ok for r in self.results)

    @property
    def failures(self) -> list[CheckResult]:
        return [r for r in self.results if not r.ok]


@dataclass
class _Unit:
    name: str  # "PART-001#1": the name restraints use for a unit
    placement: Placement
    unit: PackedUnit
    box: g.Box


@dataclass
class _Crate:
    """One crate's raw data as the checker's own boxes."""

    crate: CrateDesign
    units: list[_Unit]
    members: list[tuple[Member, g.Box]]
    foam: list[tuple[FoamBlock, g.Box]]
    interior: tuple[float, float, float]
    catalog: dict[str, LumberItem]
    walls: list[g.Box] = field(default_factory=list)

    def solids(self, *, exclude: _Unit | None = None) -> list[g.Box]:
        """Everything a unit face can rest against: other units, members, foam, walls."""
        return (
            [u.box for u in self.units if u is not exclude]
            + [b for _, b in self.members]
            + [b for _, b in self.foam]
            + self.walls
        )

    def by_role(self, *roles: str) -> list[tuple[Member, g.Box]]:
        return [(m, b) for m, b in self.members if m.role in roles]


def _crate_view(crate: CrateDesign, settings: Settings) -> _Crate:
    units = [
        _Unit(f"{p.part_id}#{p.instance_no}", p, u, g.placed_box(p))
        for p, u in zip(crate.placements, crate.units, strict=False)
    ]
    view = _Crate(
        crate=crate,
        units=units,
        members=[(m, g.box_of(m.box)) for m in crate.members],
        foam=[(f, g.box_of(f.box)) for f in crate.foam_blocks],
        interior=crate.interior,
        catalog={item.id: item for item in settings.lumber_catalog},
    )
    view.walls = g.outside_walls(crate.interior)
    return view


def _close(a: float, b: float, rel: float = REL_TOL, abs_tol: float = 0.01) -> bool:
    return abs(a - b) <= max(abs_tol, rel * max(abs(a), abs(b)))


# ---- the rules: each returns the list of problems it found in one crate ----


def check_materials(c: _Crate, settings: Settings) -> list[str]:
    """DES-01: every member is a catalog item, cut to a size the item allows; the cut list
    names only catalog items; every packed unit is wrapped and boxed (packaging items)."""
    problems = []
    for m, b in c.members:
        item = c.catalog.get(m.catalog_item)
        if item is None:
            problems.append(f"{m.label}: '{m.catalog_item}' is not in the lumber catalog")
            continue
        d = g.dims(b)
        if item.kind == "sheet":
            thick, side, long_side = sorted(d)
            if not _close(thick, item.thickness_mm, 0, GEOM_TOL_MM):
                problems.append(
                    f"{m.label}: {thick:g} mm thick, {item.id} is {item.thickness_mm:g}"
                )
            if not (
                side <= min(item.width_mm, item.max_length_mm) + GEOM_TOL_MM
                and long_side <= max(item.width_mm, item.max_length_mm) + GEOM_TOL_MM
            ):
                problems.append(
                    f"{m.label}: {side:g} × {long_side:g} mm is larger than a sheet of {item.id}"
                )
            continue
        # a board: its length is the side that matches length_mm (it can be shorter than wide)
        along = min(g.AXES, key=lambda k: abs(d[k] - m.length_mm))
        thick, wide = sorted(d[k] for k in g.AXES if k != along)
        if not _close(d[along], m.length_mm, 0, GEOM_TOL_MM):
            problems.append(f"{m.label}: listed {m.length_mm:g} mm long, its box has no such side")
        if not _close(thick, item.thickness_mm, 0, GEOM_TOL_MM):
            problems.append(f"{m.label}: {thick:g} mm thick, {item.id} is {item.thickness_mm:g}")
        if not _close(wide, item.width_mm, 0, GEOM_TOL_MM):
            problems.append(f"{m.label}: {wide:g} mm wide, {item.id} is {item.width_mm:g}")
        if m.length_mm > item.max_length_mm + GEOM_TOL_MM:
            problems.append(
                f"{m.label}: {m.length_mm:g} mm is longer than {item.id} comes "
                f"({item.max_length_mm:g})"
            )
    for row in c.crate.cut_list:
        if row.catalog_item not in c.catalog:
            problems.append(f"cut list {row.label}: '{row.catalog_item}' is not in the catalog")
    for u in c.units:
        if u.unit.wrap_area_m2 <= 0 or u.unit.box_area_m2 <= 0:
            problems.append(f"{u.name}: not wrapped and boxed")
    return problems


def check_fasteners(c: _Crate, settings: Settings) -> list[str]:
    """DES-02: the fastener schedule holds only the allowed types (nails, screws)."""
    allowed = set(settings.materials.fastener_types) & {"nail", "screw"}
    return [
        f"fastener '{f.type}' ({f.where}) is not allowed"
        for f in c.crate.fasteners
        if f.type not in allowed
    ]


def check_fit(c: _Crate, settings: Settings) -> list[str]:
    """DES-03: every packed unit lies wholly inside the interior."""
    room: g.Box = (0.0, 0.0, 0.0, *c.interior)
    return [
        f"{u.name} sticks out of the interior"
        for u in c.units
        if not g.inside(u.box, room, GEOM_TOL_MM)
    ]


def check_clearance(c: _Crate, settings: Settings) -> list[str]:
    """DES-04: at least `foam_min_wall_mm` from every unit to each wall and the lid."""
    need = settings.packaging.foam_min_wall_mm
    length, width, height = c.interior
    problems = []
    for u in c.units:
        b = u.box
        room = {
            "-x wall": b[0],
            "+x wall": length - b[3],
            "-y wall": b[1],
            "+y wall": width - b[4],
            "lid": height - b[5],
        }
        for where, gap in room.items():
            if gap < need - GEOM_TOL_MM:
                problems.append(f"{u.name}: {gap:g} mm of foam to the {where}, needs {need:g}")
    return problems


def check_rotation(c: _Crate, settings: Settings) -> list[str]:
    """DES-05: (a) each orientation is a 90° turn and the placed size is the turned box;
    (b) no unit stands on its longest side unless all sides are equal, and the crate is lower
    than it is long, inside and outside."""
    problems = []
    for u in c.units:
        perm = tuple(u.placement.orientation.perm)
        if perm not in ROTATIONS:
            problems.append(f"{u.name}: orientation {perm} is not a 90° turn")
            continue
        turned = tuple(u.unit.outer[i] for i in perm)
        if any(
            not _close(a, b, 0, GEOM_TOL_MM) for a, b in zip(turned, u.placement.size, strict=True)
        ):
            problems.append(
                f"{u.name}: placed size {u.placement.size} is not its box "
                f"{u.unit.outer} turned by {perm}"
            )
        sx, sy, sz = u.placement.size
        if sz >= max(sx, sy) - GEOM_TOL_MM and not (
            _close(sx, sy, 0, GEOM_TOL_MM) and _close(sy, sz, 0, GEOM_TOL_MM)
        ):
            problems.append(f"{u.name}: stands on end ({sz:g} mm high, sides {sx:g} × {sy:g})")
    for name, (length, _w, height) in (("inside", c.interior), ("outside", c.crate.outer)):
        if height >= length - GEOM_TOL_MM:
            problems.append(
                f"the crate is not lower than it is long {name} ({height:g} mm high, "
                f"{length:g} mm long)"
            )
    return problems


def check_support(c: _Crate, settings: Settings) -> list[str]:
    """DES-06: each unit's weight rests on crate structure, never on another unit or foam:
    support members (floor, bearers, intermediate deck) touch its base, their contact runs
    the full length of the base along x or y, and no other unit is under it."""
    problems = []
    for u in c.units:
        z0 = u.box[2]
        under = [
            b
            for _, b in c.by_role(*SUPPORT_ROLES)
            if abs(b[5] - z0) <= GEOM_TOL_MM and g.overlap_area(b, u.box, 0, 1) > 0
        ]
        if not under:
            problems.append(f"{u.name}: no support member under its base (z = {z0:g})")
            continue
        spans = [
            any(
                g.overlap(b[k], b[k + 3], u.box[k], u.box[k + 3])
                >= g.extent(u.box, k) - GEOM_TOL_MM
                for b in under
            )
            for k in (0, 1)
        ]
        if not any(spans):
            problems.append(f"{u.name}: its supports do not run the length of its base")
        for other in c.units:
            if (
                other is not u
                and abs(other.box[5] - z0) <= GEOM_TOL_MM
                and g.overlap_area(other.box, u.box, 0, 1) > 0
            ):
                problems.append(f"{u.name}: rests on {other.name}")
    return problems


FACES = ((0, 1, "+x"), (0, -1, "-x"), (1, 1, "+y"), (1, -1, "-y"), (2, 1, "+z"), (2, -1, "-z"))


def check_secure(c: _Crate, settings: Settings) -> list[str]:
    """DES-07: every face of every unit is within `max_free_gap_mm` of structure, foam or
    another unit; units over `foam_only_max_kg` have wooden blocking on their four sides;
    the restraint table names, for each unit, what holds each of the six directions."""
    gap = settings.packaging.max_free_gap_mm
    heavy_kg = settings.packaging.foam_only_max_kg
    blocking = [b for _, b in c.by_role("blocking")]
    names = (
        {m.label for m, _ in c.members} | {f.label for f, _ in c.foam} | {u.name for u in c.units}
    )
    held: dict[str, set[str]] = {}
    problems = []
    for r in c.crate.restraints:
        held.setdefault(f"{r.part_id}#{r.instance_no}", set()).add(r.direction)
        if r.by not in names:
            problems.append(
                f"{r.part_id}#{r.instance_no} {r.direction}: held by '{r.by}', "
                "which is not in the crate"
            )
    for u in c.units:
        solids = c.solids(exclude=u)
        for axis, sign, label in FACES:
            free = g.uncovered_area(u.box, axis, sign, solids, gap)
            if free > 1.0:  # mm²: more than rounding
                problems.append(
                    f"{u.name} {label}: {free:.0f} mm² of the face has a gap over {gap:g} mm"
                )
        heavy = u.unit.mass_kg > heavy_kg
        if heavy != u.placement.blocked:
            problems.append(f"{u.name}: {u.unit.mass_kg:g} kg but blocked = {u.placement.blocked}")
        if heavy:
            for axis, sign, label in FACES[:4]:
                if (
                    g.uncovered_area(u.box, axis, sign, blocking, gap)
                    >= g.extent(u.box, g.other_axes(axis)[0]) * g.extent(u.box, 2) - 1.0
                ):
                    problems.append(f"{u.name}: {u.unit.mass_kg:g} kg, no blocking at {label}")
        missing = {lbl for _, _, lbl in FACES} - held.get(u.name, set())
        if missing:
            problems.append(f"{u.name}: no restraint named for {', '.join(sorted(missing))}")
    return problems


def _skid_openings(skids: list[g.Box]) -> tuple[int, list[float], float]:
    """The axis the skids run along, the clear openings between neighbours, the lowest skid."""
    along = 0 if g.extent(skids[0], 0) >= g.extent(skids[0], 1) else 1
    across = 1 - along
    ordered = sorted(skids, key=lambda b: b[across])
    openings = [b[across] - a[across + 3] for a, b in zip(ordered, ordered[1:], strict=False)]
    return along, openings, min(g.extent(b, 2) for b in skids)


def check_forklift(c: _Crate, settings: Settings) -> list[str]:
    """DES-08: a crate over `person_lift_max_kg` stands on skids that leave fork openings of
    at least the minimum height and width, through from one side to the opposite one."""
    d = settings.design
    if c.crate.gross_kg <= d.person_lift_max_kg:
        return []
    skids = [b for _, b in c.by_role("skid")]
    if c.crate.lift.kind != "forklift":
        return [
            f"{c.crate.gross_kg:g} kg is over {d.person_lift_max_kg:g} kg but the crate "
            f"is lifted by {c.crate.lift.kind}"
        ]
    if len(skids) < 2:
        return [f"{len(skids)} skid(s): no fork opening"]
    _, openings, height = _skid_openings(skids)
    problems = []
    if height < d.fork_opening_min_height_mm - GEOM_TOL_MM:
        problems.append(f"fork openings {height:g} mm high, need {d.fork_opening_min_height_mm:g}")
    wide = [o for o in openings if o >= d.fork_opening_min_width_mm - GEOM_TOL_MM]
    if len(wide) < 2:
        problems.append(
            f"{len(wide)} fork opening(s) at least {d.fork_opening_min_width_mm:g} "
            f"mm wide (openings {', '.join(f'{o:g}' for o in openings)}); a fork "
            "needs two"
        )
    return problems


def check_handholds(c: _Crate, settings: Settings) -> list[str]:
    """DES-09: a crate at or under `person_lift_max_kg` has handholds on opposite sides."""
    limit = settings.design.person_lift_max_kg
    if c.crate.gross_kg > limit:
        return []
    holds = [b for _, b in c.by_role("handhold")]
    length, width, _ = c.interior
    sides = {
        "-x": any(b[3] <= 0 + GEOM_TOL_MM for b in holds),
        "+x": any(b[0] >= length - GEOM_TOL_MM for b in holds),
        "-y": any(b[4] <= 0 + GEOM_TOL_MM for b in holds),
        "+y": any(b[1] >= width - GEOM_TOL_MM for b in holds),
    }
    if c.crate.lift.kind != "handholds" or not (
        (sides["-x"] and sides["+x"]) or (sides["-y"] and sides["+y"])
    ):
        return [
            f"{c.crate.gross_kg:g} kg, at or under {limit:g} kg, but no handholds on two "
            f"opposite sides (found on {', '.join(s for s, ok in sides.items() if ok) or 'none'})"
        ]
    return []


def check_packaging(c: _Crate, settings: Settings) -> list[str]:
    """DES-17: one part per box; box inside = envelope + 2 × wrap, outer = inside + 2 × wall;
    wrap and box areas and the packaging mass follow; no part over `box_max_part_kg`."""
    p = settings.packaging
    problems = []
    if len(c.crate.placements) != len(c.crate.units):
        problems.append(f"{len(c.crate.placements)} placements but {len(c.crate.units)} units")
    for u in c.units:
        unit = u.unit
        if unit.part_id != u.placement.part_id:
            problems.append(f"{u.name}: its box holds {unit.part_id}")
        inside = tuple(e + 2 * p.wrap_thickness_mm for e in unit.envelope)
        outer = tuple(i + 2 * p.box_wall_mm for i in inside)
        if any(
            not _close(a, b, 0, GEOM_TOL_MM) for a, b in zip(inside, unit.box_inside, strict=True)
        ):
            problems.append(f"{u.name}: box inside {unit.box_inside}, should be {inside}")
        if any(not _close(a, b, 0, GEOM_TOL_MM) for a, b in zip(outer, unit.outer, strict=True)):
            problems.append(f"{u.name}: box outer {unit.outer}, should be {outer}")
        wrap = g.surface_m2(inside) * p.wrap_layers
        box_area = g.surface_m2(outer)
        if not _close(wrap, unit.wrap_area_m2, REL_TOL, 1e-3):
            problems.append(f"{u.name}: wrap {unit.wrap_area_m2:g} m², should be {wrap:.4f}")
        if not _close(box_area, unit.box_area_m2, REL_TOL, 1e-3):
            problems.append(f"{u.name}: box {unit.box_area_m2:g} m², should be {box_area:.4f}")
        mass = wrap * p.wrap_kg_per_m2 + box_area * p.box_kg_per_m2
        if abs(mass - unit.packaging_mass_kg) > WEIGHT_TOL_KG:
            problems.append(
                f"{u.name}: packaging {unit.packaging_mass_kg:g} kg, should be {mass:.3f}"
            )
        if unit.part_mass_kg > p.box_max_part_kg:
            problems.append(
                f"{u.name}: {unit.part_mass_kg:g} kg is over the "
                f"{p.box_max_part_kg:g} kg a box may hold"
            )
    return problems


def _cut(size: float, settings: Settings) -> float:
    p = settings.packaging
    steps = -(-round(size, 6) // p.foam_cut_increment_mm)  # ceil, after float noise
    return steps * p.foam_cut_increment_mm + p.foam_oversize_mm


def check_foam(c: _Crate, settings: Settings) -> list[str]:
    """DES-18: every foam block is listed (unique labels, cut sizes rounded up plus the
    oversize, volumes adding up to the crate's foam volume) and lies in the interior; and the
    checker's own voxel grid (`checker_grid_mm`) finds no free space deeper than
    `max_free_gap_mm` at any unit face."""
    room: g.Box = (0.0, 0.0, 0.0, *c.interior)
    problems = []
    labels = [f.label for f, _ in c.foam]
    if len(set(labels)) != len(labels):
        problems.append("foam block labels repeat")
    for f, b in c.foam:
        if not g.inside(b, room, GEOM_TOL_MM):
            problems.append(f"foam {f.label} sticks out of the interior")
        want = sorted(_cut(s, settings) for s in g.dims(b))
        if any(
            not _close(a, w, 0, GEOM_TOL_MM)
            for a, w in zip(sorted((f.l, f.w, f.h)), want, strict=True)
        ):
            problems.append(
                f"foam {f.label}: cut {f.l:g} × {f.w:g} × {f.h:g}, its space needs "
                f"{' × '.join(f'{w:g}' for w in want)}"
            )
        if not _close(f.l * f.w * f.h / 1e9, f.volume_m3, REL_TOL, 1e-9):
            problems.append(f"foam {f.label}: volume {f.volume_m3:g} m³ is not its cut size")
    total = sum(f.volume_m3 for f, _ in c.foam)
    if not _close(total, c.crate.foam_volume_m3, REL_TOL, 1e-9):
        problems.append(
            f"foam volume {c.crate.foam_volume_m3:g} m³, the listed blocks make {total:.4f} m³"
        )
    gap, step = settings.packaging.max_free_gap_mm, settings.design.checker_grid_mm
    for u in c.units:
        solids = c.solids(exclude=u)
        for axis, sign, label in FACES:
            free = g.free_columns_at_face(u.box, axis, sign, gap, step, solids, c.interior)
            if free:
                problems.append(
                    f"{u.name} {label}: free space deeper than {gap:g} mm at "
                    f"{free} point(s) of the {step:g} mm grid"
                )
    return problems


RULES: list[tuple[str, Callable[[_Crate, Settings], list[str]]]] = [
    ("DES-01", check_materials),
    ("DES-02", check_fasteners),
    ("DES-03", check_fit),
    ("DES-04", check_clearance),
    ("DES-05", check_rotation),
    ("DES-06", check_support),
    ("DES-07", check_secure),
    ("DES-08", check_forklift),
    ("DES-09", check_handholds),
    ("DES-17", check_packaging),
    ("DES-18", check_foam),
]


def _reason(problems: list[str]) -> str:
    if not problems:
        return "ok"
    more = len(problems) - MAX_REASONS
    return "; ".join(problems[:MAX_REASONS]) + (f"; and {more} more" if more > 0 else "")


def check(design: Design, settings: Settings) -> CheckReport:
    """Every rule of spec §4.5 on every crate of the design (DES-12)."""
    results = []
    for crate in design.crates:
        view = _crate_view(crate, settings)
        for rule_id, rule in RULES:
            problems = rule(view, settings)
            results.append(
                CheckResult(
                    rule_id=rule_id,
                    crate_no=crate.crate_no,
                    ok=not problems,
                    reason=_reason(problems),
                )
            )
    return CheckReport(results=results)
