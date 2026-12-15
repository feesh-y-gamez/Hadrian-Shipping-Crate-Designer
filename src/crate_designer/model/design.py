"""Design data types: the blueprint's only input (BLP-16). All types of spec §3, frozen.

Some fields are filled by later milestones and stay empty until then (plan.md P0 table):
`members`, `fasteners` and `restraints` (M4), `foam_blocks` (M5), `alternatives` (M8).
Until M4 the cut list is the prototype `CutPiece` list (no member positions).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Box3(_Frozen):
    """An axis-aligned box in crate coordinates (mm): min corner, max corner."""

    x0: float
    y0: float
    z0: float
    x1: float
    y1: float
    z1: float


class Orientation(_Frozen):
    """A 90° turn of a box (DES-05): `perm[i]` is the index into the box's (l, w, h)
    that lies along crate axis i (x, y, z). `label` names the turn, e.g. "Z90"."""

    perm: tuple[int, int, int]
    label: str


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

    @computed_field
    @property
    def mass_kg(self) -> float:
        """The packed unit's mass: the part plus its wrap and box."""
        return self.part_mass_kg + self.packaging_mass_kg


class Placement(_Frozen):
    """One packed unit in a crate. x, y, z is the min corner of the PACKED UNIT (mm,
    crate-interior coordinates); `size` is its oriented (x, y, z) size."""

    part_id: str
    instance_no: int
    line_no: int
    orientation: Orientation
    size: tuple[float, float, float]
    x: float
    y: float
    z: float
    tier: int = Field(ge=0)  # 0 = the bottom tier (DES-06)
    blocked: bool  # heavy unit: wooden blocking on four sides (DES-07)


MemberRole = Literal[
    "skid",
    "runner",
    "floor_deck",
    "floor_bearer",
    "wall_panel",
    "wall_cleat",
    "end_panel",
    "lid",
    "lid_cleat",
    "support",
    "blocking",
    "hold_down",
    "handhold",
]


class Member(_Frozen):
    """One wooden piece with its position in crate coordinates (DES-01). Filled in M4."""

    label: str  # e.g. "S1", "F3", "W2", "B7"
    role: MemberRole
    catalog_item: str
    length_mm: float = Field(gt=0)
    box: Box3


class CutPiece(_Frozen):
    """A cut-list row: identical members grouped, with their labels (M4: derived from
    `members`, so the cut list and the positioned members always agree, BLP-06)."""

    label: str
    role: str
    catalog_item: str
    length_mm: float
    width_mm: float
    thickness_mm: float
    qty: int


class FoamBlock(_Frozen):
    """One labelled foam block (DES-18). l, w, h are the cut size incl. oversize. Filled in M5."""

    label: str  # "F1" … "Fn"
    l: float  # noqa: E741
    w: float
    h: float
    box: Box3
    volume_m3: float = Field(ge=0)


class Fastener(_Frozen):
    """A fastener schedule row (DES-01: nails and screws only). Filled in M4."""

    type: Literal["nail", "screw"]
    size: str
    count: int = Field(ge=0)
    where: str


Direction = Literal["+x", "-x", "+y", "-y", "+z", "-z"]


class Restraint(_Frozen):
    """What stops one unit instance moving in one direction (DES-07): the label of a
    member, foam block or other unit. A list, not spec §3's mapping, so the design
    JSON has plain keys (BLP-16). Filled in M4/M5."""

    part_id: str
    instance_no: int
    direction: Direction
    by: str


class StrengthCheck(_Frozen):
    """One simple-beam check (DES-10): the load a member carries over its span against
    the allowable load of its catalog item (spec §4.3 Strength)."""

    member: str  # member label, e.g. "D1" or "S2"
    role: str
    catalog_item: str
    rule: str  # how the load was shared, in words
    span_mm: float = Field(gt=0)
    load_kg: float = Field(ge=0)
    capacity_kg: float = Field(gt=0)

    @computed_field
    @property
    def ok(self) -> bool:
        return self.load_kg <= self.capacity_kg


class Lift(_Frozen):
    """How the crate is lifted (DES-08 forklift, DES-09 person lift)."""

    kind: Literal["forklift", "handholds"]
    details: str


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
    contents: str  # display text, e.g. "8 × Bracket (P1)"
    interior: tuple[float, float, float]
    outer: tuple[float, float, float]
    placements: list[Placement]
    units: list[PackedUnit]  # one per placement, same order
    members: list[Member] = []  # M4
    cut_list: list[CutPiece]  # members grouped (M4)
    foam_blocks: list[FoamBlock] = []  # M5
    fasteners: list[Fastener] = []  # M4
    restraints: list[Restraint] = []  # M4 (foam blocks named "foam" until M5)
    strength_checks: list[StrengthCheck] = []  # M4 (DES-10)
    lift: Lift
    lumber_volume_m3: float = Field(ge=0)
    lumber_mass_kg: float
    fastener_mass_kg: float
    packaging_mass_kg: float
    foam_volume_m3: float  # PROTOTYPE estimate until M5
    foam_blocks_est: int  # PROTOTYPE estimate until M5
    parts_mass_kg: float
    gross_kg: float
    baseline_volume_m3: float  # DES-15(a) limit for this crate (log #37)
    lengthened_mm: float = 0.0  # DES-05(b)/Q-18: end-foam length added so it is not on end
    waste_ratio: float = 0.0  # DES-15(b)/Q-22: empty-slot volume / interior, before lengthening
    cost: CrateCost | None = None


class SplitOption(_Frozen):
    """One way of splitting the order into crates, with its total (SPL-06)."""

    description: str
    crate_count: int = Field(ge=1)
    total_cost: Decimal
    total_gross_kg: float


class Design(_Frozen):
    order_id: str
    config_hash: str
    crates: list[CrateDesign]
    chosen_split: SplitOption
    alternatives: list[SplitOption] = []  # M8: at least the single-crate option (SPL-06)
    notes: list[str] = []

    @computed_field
    @property
    def costs(self) -> list[CrateCost]:
        """One cost per crate, in crate order (spec §3 `costs[]`)."""
        return [c.cost for c in self.crates if c.cost]

    @property
    def total_cost(self) -> Decimal:
        return sum((c.total for c in self.costs), Decimal("0"))

    @property
    def total_gross_kg(self) -> float:
        return sum(c.gross_kg for c in self.crates)
