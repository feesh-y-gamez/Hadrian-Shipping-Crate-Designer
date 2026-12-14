"""Part -> PackedUnit: bubble wrap + its own cardboard box (DES-17)."""

from __future__ import annotations

from ..config import Settings
from ..errors import DesignError
from ..model.design import PackedUnit
from ..model.order import Part


def _surface_m2(dims: tuple[float, float, float]) -> float:
    a, b, c = (x / 1000.0 for x in dims)
    return 2 * (a * b + a * c + b * c)


def pack_part(part: Part, settings: Settings) -> PackedUnit:
    p = settings.packaging
    if part.mass_kg > p.box_max_part_kg:
        raise DesignError(
            f"{part.mass_kg} kg is over the box rating of {p.box_max_part_kg} kg",
            part_id=part.id,
            rule="DES-17",
        )
    env = part.envelope.dims()
    inside = tuple(round(x + 2 * p.wrap_thickness_mm, 3) for x in env)
    outer = tuple(round(x + 2 * p.box_wall_mm, 3) for x in inside)
    wrap_area = _surface_m2(inside) * p.wrap_layers
    box_area = _surface_m2(outer)
    pack_mass = wrap_area * p.wrap_kg_per_m2 + box_area * p.box_kg_per_m2
    return PackedUnit(
        part_id=part.id,
        envelope=env,
        box_inside=inside,
        outer=outer,
        wrap_area_m2=round(wrap_area, 4),
        box_area_m2=round(box_area, 4),
        part_mass_kg=part.mass_kg,
        packaging_mass_kg=round(pack_mass, 3),
    )
