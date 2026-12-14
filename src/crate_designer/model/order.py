"""Envelope, Part, OrderLine, Order."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Envelope(_Frozen):
    """Axis-aligned box from the GLB bounds, in mm."""

    l: float  # noqa: E741
    w: float
    h: float

    def dims(self) -> tuple[float, float, float]:
        return (self.l, self.w, self.h)


class Part(_Frozen):
    id: str
    name: str
    material: str
    density_kg_m3: float | None = None
    mass_kg: float
    dimensions_mm: tuple[float, float, float]
    model_path: str
    envelope: Envelope


class OrderLine(_Frozen):
    line_no: int
    part_id: str
    quantity: int


class Order(_Frozen):
    order_id: str
    po_number: str
    customer: str
    manifest_name: str
    parts: dict[str, Part]
    lines: list[OrderLine]
    assumed_fields: list[str] = []

    @property
    def total_parts(self) -> int:
        return sum(line.quantity for line in self.lines)

    @property
    def total_mass_kg(self) -> float:
        return sum(self.parts[line.part_id].mass_kg * line.quantity for line in self.lines)
