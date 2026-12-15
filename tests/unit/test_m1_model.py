"""M1 model tests: new types are frozen, have validation limits, JSON round-trip."""

from __future__ import annotations

import json
from decimal import Decimal

import pytest
from pydantic import ValidationError

from crate_designer.model.design import (
    Box3,
    CrateCost,
    CrateDesign,
    Design,
    Fastener,
    FoamBlock,
    Lift,
    Member,
    Orientation,
    PackedUnit,
    Placement,
    Restraint,
    SplitOption,
)


@pytest.mark.req("CFG-01")
def test_orientation_is_frozen():
    """Orientation is immutable (frozen=True)."""
    o = Orientation(perm=(0, 1, 2), label="R0")
    with pytest.raises((ValidationError, AttributeError)):
        o.perm = (1, 0, 2)  # type: ignore
    with pytest.raises((ValidationError, AttributeError)):
        o.label = "Z90"  # type: ignore


@pytest.mark.req("CFG-01")
def test_member_is_frozen_and_validates_positive_length():
    """Member is frozen and length must be positive."""
    box = Box3(x0=0, y0=0, z0=0, x1=100, y1=50, z1=20)
    m = Member(label="S1", role="skid", catalog_item="4x6", length_mm=1000, box=box)
    with pytest.raises((ValidationError, AttributeError)):
        m.length_mm = 2000  # type: ignore
    # Negative or zero length rejected
    with pytest.raises(ValidationError):
        Member(label="S1", role="skid", catalog_item="4x6", length_mm=0, box=box)
    with pytest.raises(ValidationError):
        Member(label="S1", role="skid", catalog_item="4x6", length_mm=-100, box=box)


@pytest.mark.req("CFG-01")
def test_foam_block_is_frozen_and_validates_volume():
    """FoamBlock is frozen and volume must be non-negative."""
    box = Box3(x0=10, y0=20, z0=30, x1=110, y1=120, z1=130)
    fb = FoamBlock(label="F1", l=100, w=100, h=100, box=box, volume_m3=0.001)
    with pytest.raises((ValidationError, AttributeError)):
        fb.volume_m3 = 0.002  # type: ignore
    # Negative volume rejected
    with pytest.raises(ValidationError):
        FoamBlock(label="F1", l=100, w=100, h=100, box=box, volume_m3=-0.001)


@pytest.mark.req("CFG-01")
def test_fastener_validates_count():
    """Fastener count must be non-negative."""
    f = Fastener(type="nail", size="3in", count=100, where="floor to skids")
    assert f.count == 100
    with pytest.raises(ValidationError):
        Fastener(type="nail", size="3in", count=-1, where="floor")


@pytest.mark.req("CFG-01")
def test_restraint_direction_is_literal():
    """Restraint direction must be one of the six directions."""
    r = Restraint(part_id="P-1", instance_no=0, direction="+x", by="W1")
    assert r.direction == "+x"
    for d in ["+x", "-x", "+y", "-y", "+z", "-z"]:
        Restraint(part_id="P-1", instance_no=0, direction=d, by="W1")  # type: ignore
    with pytest.raises(ValidationError):
        Restraint(part_id="P-1", instance_no=0, direction="north", by="W1")  # type: ignore


@pytest.mark.req("CFG-01")
def test_lift_kind_is_literal():
    """Lift kind must be 'forklift' or 'handholds'."""
    Lift(kind="forklift", details="Two opposite sides")
    Lift(kind="handholds", details="End panels")
    with pytest.raises(ValidationError):
        Lift(kind="crane", details="Top hook")  # type: ignore


@pytest.mark.req("CFG-01")
def test_packed_unit_mass_kg_is_computed():
    """PackedUnit.mass_kg = part_mass_kg + packaging_mass_kg."""
    unit = PackedUnit(
        part_id="P-1",
        envelope=(100, 80, 60),
        box_inside=(120, 100, 80),
        outer=(134, 114, 94),
        wrap_area_m2=0.05,
        box_area_m2=0.08,
        part_mass_kg=5.0,
        packaging_mass_kg=0.3,
    )
    assert abs(unit.mass_kg - 5.3) < 1e-9


@pytest.mark.req("CFG-01")
def test_placement_tier_must_be_non_negative():
    """Placement.tier must be >= 0."""
    p = Placement(
        part_id="P-1",
        instance_no=0,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(100, 80, 60),
        x=50,
        y=50,
        z=0,
        tier=0,
        blocked=False,
    )
    assert p.tier == 0
    with pytest.raises(ValidationError):
        Placement(
            part_id="P-1",
            instance_no=0,
            line_no=1,
            orientation=Orientation(perm=(0, 1, 2), label="R0"),
            size=(100, 80, 60),
            x=50,
            y=50,
            z=0,
            tier=-1,
            blocked=False,
        )


@pytest.mark.req("CFG-01")
def test_crate_design_validates_non_negative_volumes():
    """CrateDesign lumber_volume_m3 must be non-negative."""
    unit = PackedUnit(
        part_id="P-1",
        envelope=(100, 80, 60),
        box_inside=(120, 100, 80),
        outer=(134, 114, 94),
        wrap_area_m2=0.05,
        box_area_m2=0.08,
        part_mass_kg=5.0,
        packaging_mass_kg=0.3,
    )
    placement = Placement(
        part_id="P-1",
        instance_no=0,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(134, 114, 94),
        x=50,
        y=50,
        z=0,
        tier=0,
        blocked=False,
    )
    cost = CrateCost(
        material=Decimal("50.00"),
        fastener_allowance=Decimal("2.50"),
        labor=Decimal("30.00"),
        packaging=Decimal("15.00"),
        freight=Decimal("20.00"),
        oversize=Decimal("0"),
        overweight=Decimal("0"),
        total=Decimal("117.50"),
    )
    with pytest.raises(ValidationError):
        CrateDesign(
            crate_no=1,
            contents="1 × P-1",
            interior=(300, 300, 200),
            outer=(350, 350, 250),
            placements=[placement],
            units=[unit],
            cut_list=[],
            lift=Lift(kind="handholds", details="End panels"),
            lumber_volume_m3=-0.01,  # negative not allowed
            lumber_mass_kg=5.0,
            fastener_mass_kg=0.5,
            packaging_mass_kg=0.3,
            foam_volume_m3=0.02,
            foam_blocks_est=4,
            parts_mass_kg=5.0,
            gross_kg=11.0,
            baseline_volume_m3=0.03,
            cost=cost,
        )


@pytest.mark.req("CFG-01")
def test_split_option_crate_count_must_be_positive():
    """SplitOption.crate_count must be >= 1."""
    SplitOption(
        description="One crate",
        crate_count=1,
        total_cost=Decimal("100.00"),
        total_gross_kg=10.0,
    )
    with pytest.raises(ValidationError):
        SplitOption(
            description="Zero crates",
            crate_count=0,
            total_cost=Decimal("0"),
            total_gross_kg=0,
        )


@pytest.mark.req("CFG-01", "BLP-16")
def test_full_design_json_round_trip():
    """A complete Design serializes to JSON and back without loss."""
    # Build a minimal but complete Design
    unit = PackedUnit(
        part_id="P-1",
        envelope=(100.0, 80.0, 60.0),
        box_inside=(120.0, 100.0, 80.0),
        outer=(134.0, 114.0, 94.0),
        wrap_area_m2=0.05,
        box_area_m2=0.08,
        part_mass_kg=5.0,
        packaging_mass_kg=0.3,
    )
    placement = Placement(
        part_id="P-1",
        instance_no=0,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(134.0, 114.0, 94.0),
        x=50.0,
        y=50.0,
        z=0.0,
        tier=0,
        blocked=False,
    )
    box = Box3(x0=0, y0=0, z0=0, x1=100, y1=50, z1=20)
    member = Member(label="S1", role="skid", catalog_item="4x6", length_mm=1000.0, box=box)
    foam = FoamBlock(
        label="F1",
        l=100.0,
        w=100.0,
        h=50.0,
        box=Box3(x0=200, y0=200, z0=0, x1=300, y1=300, z1=50),
        volume_m3=0.0005,
    )
    fastener = Fastener(type="nail", size="3in", count=24, where="floor to skids")
    restraint = Restraint(part_id="P-1", instance_no=0, direction="+x", by="W1")
    cost = CrateCost(
        material=Decimal("50.00"),
        fastener_allowance=Decimal("2.50"),
        labor=Decimal("30.00"),
        packaging=Decimal("15.00"),
        freight=Decimal("20.00"),
        oversize=Decimal("0"),
        overweight=Decimal("0"),
        total=Decimal("117.50"),
    )
    crate = CrateDesign(
        crate_no=1,
        contents="1 × P-1",
        interior=(300.0, 300.0, 200.0),
        outer=(350.0, 350.0, 250.0),
        placements=[placement],
        units=[unit],
        members=[member],
        cut_list=[],
        foam_blocks=[foam],
        fasteners=[fastener],
        restraints=[restraint],
        lift=Lift(kind="handholds", details="End panels"),
        lumber_volume_m3=0.01,
        lumber_mass_kg=5.0,
        fastener_mass_kg=0.5,
        packaging_mass_kg=0.3,
        foam_volume_m3=0.0005,
        foam_blocks_est=1,
        parts_mass_kg=5.0,
        gross_kg=11.0,
        baseline_volume_m3=0.03,
        waste_ratio=0.05,
        lengthened_mm=0.0,
        cost=cost,
    )
    split = SplitOption(
        description="One crate",
        crate_count=1,
        total_cost=Decimal("117.50"),
        total_gross_kg=11.0,
    )
    design = Design(
        order_id="ORD-1234567890",
        config_hash="abc123def456",
        crates=[crate],
        chosen_split=split,
        alternatives=[],
        notes=["Test design"],
    )
    # Serialize to JSON
    json_text = design.model_dump_json()
    data = json.loads(json_text)
    # Round-trip
    design2 = Design.model_validate(data)
    # Check key fields survived
    assert design2.order_id == "ORD-1234567890"
    assert design2.config_hash == "abc123def456"
    assert len(design2.crates) == 1
    assert design2.crates[0].crate_no == 1
    assert design2.crates[0].contents == "1 × P-1"
    assert design2.crates[0].interior == (300.0, 300.0, 200.0)
    assert len(design2.crates[0].placements) == 1
    assert design2.crates[0].placements[0].part_id == "P-1"
    assert design2.crates[0].placements[0].orientation.label == "R0"
    assert design2.crates[0].placements[0].tier == 0
    assert len(design2.crates[0].members) == 1
    assert design2.crates[0].members[0].label == "S1"
    assert design2.crates[0].members[0].role == "skid"
    assert len(design2.crates[0].foam_blocks) == 1
    assert design2.crates[0].foam_blocks[0].label == "F1"
    assert len(design2.crates[0].fasteners) == 1
    assert design2.crates[0].fasteners[0].type == "nail"
    assert len(design2.crates[0].restraints) == 1
    assert design2.crates[0].restraints[0].direction == "+x"
    assert design2.crates[0].lift.kind == "handholds"
    assert design2.crates[0].lumber_volume_m3 == 0.01
    assert design2.chosen_split.crate_count == 1
    assert design2.chosen_split.total_cost == Decimal("117.50")
    # Decimal values survive the round-trip
    assert isinstance(design2.crates[0].cost.material, Decimal)
    assert design2.crates[0].cost.material == Decimal("50.00")
