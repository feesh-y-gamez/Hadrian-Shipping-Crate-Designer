"""Design data types: the blueprint's only input (BLP-16).

Prototype subset of spec §3. M1 completes it (orientation labels, restraints,
fasteners, split alternatives).
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Box3(_Frozen):
    x0: float
    y0: float
    z0: float
    x1: float
    y1: float
    z1: float


class PackedUnit(_Frozen):
    """A part wrapped in bubble wrap, in its own cardboard box (DES-17)."""

    part_id: str
    envelope: tuple[float, float, float]
    box_inside: tuple[float, float, float]
    outer: tuple[float, float, float]
    wrap_area_m2: float
    box_area_m2: float
    part_mass_kg: float
    packaging_mass_kg: float


class Placement(_Frozen):
    part_id: str
    instance_no: int
    line_no: int
    size: tuple[float, float, float]  # oriented packed-unit size (x, y, z)
    x: float
    y: float
    z: float
    blocked: bool  # heavy unit: wooden blocking on four sides (DES-07)


class CutPiece(_Frozen):
    label: str
    role: str
    catalog_item: str
    length_mm: float
    width_mm: float
    thickness_mm: float
    qty: int


class CrateCost(_Frozen):
    """Exact Decimal values; rounded to the cent only for display (CST-08)."""

    material: Decimal
    fastener_allowance: Decimal
    labor: Decimal
    packaging: Decimal
    freight: Decimal
    oversize: Decimal
    overweight: Decimal
    total: Decimal


class CrateDesign(_Frozen):
    crate_no: int
    contents: str
    interior: tuple[float, float, float]
    outer: tuple[float, float, float]
    placements: list[Placement]
    units: list[PackedUnit]
    cut_list: list[CutPiece]
    lift: str
    lumber_mass_kg: float
    fastener_mass_kg: float
    packaging_mass_kg: float
    foam_volume_m3: float
    foam_blocks_est: int
    parts_mass_kg: float
    gross_kg: float
    baseline_volume_m3: float  # DES-15(a) limit for this crate
    lengthened_mm: float = 0.0  # DES-05(b)/Q-18: end-foam length added so it is not on end
    waste_ratio: float = 0.0  # DES-15(b)/Q-22: empty-slot volume / interior, before lengthening
    cost: CrateCost | None = None


class Design(_Frozen):
    order_id: str
    config_hash: str
    crates: list[CrateDesign]
    notes: list[str] = []

    @property
    def total_cost(self) -> Decimal:
        return sum((c.cost.total for c in self.crates if c.cost), Decimal("0"))

    @property
    def total_gross_kg(self) -> float:
        return sum(c.gross_kg for c in self.crates)
