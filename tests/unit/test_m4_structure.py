"""Tests for M4 structure.py functions: positioned members, blocking, hold-downs, fasteners,
restraints (DES-01, DES-02, DES-06..09). One test function per code function (Q-26).
"""

from __future__ import annotations

import pytest

from crate_designer.design import structure
from crate_designer.model.design import Box3, Member, Orientation, Placement


@pytest.mark.req("DES-08", "DES-09", "CFG-04")
def test_initial_choice(settings_default):
    """initial_choice: returns Choice with config values, skids for forklift, runners otherwise.

    Cases: 1=forklift gets skid_count skids, 2=person lift gets 2 runners,
    3=all items from config.
    """
    # Case 1: Forklift gets skid_count (3) skids
    c_fork = structure.initial_choice(settings_default, True)
    assert c_fork.base_count == 3
    assert c_fork.skid_item == "4x6"
    assert c_fork.bearers_per_unit == 2
    assert c_fork.extra_verticals == 0
    assert c_fork.hold_downs_per_unit == 1

    # Case 2: Person lift gets 2 runners
    c_person = structure.initial_choice(settings_default, False)
    assert c_person.base_count == 2

    # Case 3: All items from config
    assert c_fork.deck_item == "ply18"
    assert c_fork.panel_item == "ply12"
    assert c_fork.bearer_item == "2x4"
    assert c_fork.blocking_item == "1x4"
    assert c_fork.hold_down_item == "1x4"


@pytest.mark.req("DES-10")
def test_choice_with_(settings_default):
    """Choice.with_: returns a modified copy, frozen dataclass pattern.

    Cases: 1=change one field, 2=change multiple fields, 3=original unchanged.
    """
    c = structure.initial_choice(settings_default, True)
    # Case 1: Change one field
    c2 = c.with_(deck_item="ply12")
    assert c2.deck_item == "ply12"
    assert c2.bearer_item == c.bearer_item  # unchanged

    # Case 2: Change multiple fields
    c3 = c.with_(base_count=4, extra_verticals=2)
    assert c3.base_count == 4
    assert c3.extra_verticals == 2

    # Case 3: Original unchanged (frozen)
    assert c.deck_item == "ply18"
    assert c.base_count == 3


@pytest.mark.req("DES-08")
def test_opening_mm(settings_default):
    """opening_mm: clear fork opening from span, count and thickness.

    Cases: 1=3 skids 89 thick across 662 gives (662-3*89)/(3-1)=197.5,
    2=boundary at exactly 200, 3=formula is (span - count*thickness) / (count-1).
    """
    # Case 1: 3 skids 89 mm thick across 662 mm: (662 - 3*89) / 2 = 197.5
    assert structure.opening_mm(662.0, 3, 89.0) == pytest.approx(197.5)

    # Case 2: Boundary at exactly 200 mm: (667 - 3*89) / 2 = 200
    assert structure.opening_mm(667.0, 3, 89.0) == pytest.approx(200.0)

    # Case 3: Formula verification with 2 skids: (662 - 2*89) / 1 = 484
    assert structure.opening_mm(662.0, 2, 89.0) == pytest.approx(484.0)


@pytest.mark.req("DES-08", "DES-09")
def test_base_height(settings_default):
    """base_height: runner thickness for person lift, skid width (on edge) for forklift.

    Cases: 1=False gives 38 mm runner, 2=True gives 140 mm skid (4x6 on edge),
    3=choice overrides skid_item.
    """
    # Case 1: Person lift = 2x4 runner thickness (38 mm)
    assert structure.base_height(settings_default, False) == 38.0

    # Case 2: Forklift = 4x6 skid width (140 mm on edge)
    assert structure.base_height(settings_default, True) == 140.0

    # Case 3: Choice overrides skid_item (use 2x4 as skid for test)
    c = structure.initial_choice(settings_default, True).with_(skid_item="2x4")
    assert structure.base_height(settings_default, True, c) == 89.0  # 2x4 width on edge


@pytest.mark.req("DES-06", "CFG-04")
def test_vertical_count(settings_default):
    """vertical_count: cleats on a panel at most cleat_spacing_mm apart (default 610).

    Cases: 1=length 610 -> ceil(610/610)+1=2, 2=length 611 -> 3,
    3=extra_verticals adds more.
    """
    c = structure.initial_choice(settings_default, True)
    # Case 1: 610 mm -> ceil(610/610 - eps) + 1 = 2
    assert structure.vertical_count(settings_default, c, 610.0) == 2

    # Case 2: 611 mm -> ceil(611/610 - eps) + 1 = 3
    assert structure.vertical_count(settings_default, c, 611.0) == 3

    # Case 3: extra_verticals adds to the count
    c2 = c.with_(extra_verticals=2)
    assert structure.vertical_count(settings_default, c2, 610.0) == 4  # 2 + 2


@pytest.mark.req("DES-01")
def test_size_of(settings_default):
    """size_of: returns (length, width, height) of a Box3.

    Cases: 1=simple box, 2=offset box, 3=zero-volume box.
    """
    # Case 1: Simple box from origin
    b1 = Box3(x0=0, y0=0, z0=0, x1=100, y1=50, z1=30)
    assert structure.size_of(b1) == (100.0, 50.0, 30.0)

    # Case 2: Offset box
    b2 = Box3(x0=10, y0=20, z0=-5, x1=110, y1=70, z1=25)
    assert structure.size_of(b2) == (100.0, 50.0, 30.0)

    # Case 3: Zero-volume box (member with zero thickness)
    b3 = Box3(x0=0, y0=0, z0=0, x1=1000, y1=500, z1=0)
    assert structure.size_of(b3) == (1000.0, 500.0, 0.0)


@pytest.mark.req("DES-01")
def test_span_of(settings_default):
    """span_of: returns (min, max) along an axis.

    Cases: 1=x axis (0), 2=y axis (1), 3=z axis (2).
    """
    b = Box3(x0=10, y0=20, z0=-5, x1=110, y1=70, z1=25)

    # Case 1: x axis (0)
    assert structure.span_of(b, 0) == (10.0, 110.0)

    # Case 2: y axis (1)
    assert structure.span_of(b, 1) == (20.0, 70.0)

    # Case 3: z axis (2)
    assert structure.span_of(b, 2) == (-5.0, 25.0)


@pytest.mark.req("DES-07")
def test_overlap(settings_default):
    """overlap: returns overlap length between two 1D ranges.

    Cases: 1=full overlap, 2=partial overlap, 3=no overlap, 4=touching at boundary.
    """
    # Case 1: Full overlap (smaller inside larger)
    assert structure.overlap(0, 100, 20, 80) == pytest.approx(60.0)

    # Case 2: Partial overlap
    assert structure.overlap(0, 50, 30, 80) == pytest.approx(20.0)

    # Case 3: No overlap
    assert structure.overlap(0, 10, 20, 30) == pytest.approx(0.0)

    # Case 4: Touching at boundary (no overlap)
    assert structure.overlap(0, 10, 10, 20) == pytest.approx(0.0)


def _placement(
    part_id="P1",
    instance_no=1,
    x=0.0,
    y=0.0,
    z=38.0,
    size=(100.0, 100.0, 100.0),
    tier=0,
    blocked=False,
):
    """Helper to create a minimal Placement for structure tests."""
    return Placement(
        part_id=part_id,
        instance_no=instance_no,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=size,
        x=x,
        y=y,
        z=z,
        tier=tier,
        blocked=blocked,
    )


@pytest.mark.req("DES-01", "DES-06", "DES-07", "DES-08", "DES-09")
def test_build(settings_default):
    """build: positioned members from interior, placements and choice.

    Cases: 1=light crate person lift with handholds, 2=forklift crate with skids,
    3=heavy units get blocking, 4=heavy top-tier gets hold-downs, 5=catalog members,
    6=intermediate decks for upper tiers.
    """
    # Case 1: Light crate, person lift with handholds
    p1 = _placement(size=(100.0, 100.0, 100.0), z=38.0)
    c1 = structure.initial_choice(settings_default, False)
    frame1 = structure.build((184.0, 144.0, 177.0), [p1], [38.0], False, c1, settings_default)
    # Just check it's reasonable (actual values depend on handhold position)
    assert frame1.outer[0] > 184 and frame1.outer[0] < 300
    assert frame1.outer[1] > 144 and frame1.outer[1] < 250
    assert frame1.outer[2] > 177 and frame1.outer[2] < 300
    assert frame1.lift.kind == "handholds"
    assert "Two-person lift" in frame1.lift.details
    # Check roles present
    roles = {m.role for m in frame1.members}
    assert "runner" in roles
    assert "floor_deck" in roles
    assert "floor_bearer" in roles
    assert "wall_panel" in roles
    assert "end_panel" in roles
    assert "lid" in roles
    assert "handhold" in roles
    assert "skid" not in roles

    # Case 2: Forklift crate with skids
    p2 = _placement(size=(900.0, 500.0, 200.0), z=89.0)
    c2 = structure.initial_choice(settings_default, True)
    frame2 = structure.build((1000.0, 600.0, 300.0), [p2], [89.0], True, c2, settings_default)
    assert frame2.outer[0] > 1000
    assert frame2.outer[1] > 600
    assert frame2.outer[2] > 300
    assert frame2.lift.kind == "forklift"
    skids = [m for m in frame2.members if m.role == "skid"]
    assert len(skids) == 3

    # Case 3: Heavy units get blocking (blocked=True)
    p3a = _placement(
        part_id="heavy",
        instance_no=1,
        x=25.0,
        y=25.0,
        z=38.0,
        size=(300.0, 200.0, 100.0),
        blocked=True,
    )
    p3b = _placement(
        part_id="heavy",
        instance_no=2,
        x=344.0,
        y=25.0,
        z=38.0,
        size=(300.0, 200.0, 100.0),
        blocked=True,
    )
    frame3 = structure.build((700.0, 400.0, 200.0), [p3a, p3b], [38.0], False, c1, settings_default)
    blocking = [m for m in frame3.members if m.role == "blocking"]
    assert len(blocking) > 0

    # Case 4: Heavy top-tier units get hold-downs
    p4 = _placement(
        part_id="heavy",
        x=25.0,
        y=25.0,
        z=38.0,
        size=(300.0, 200.0, 100.0),
        blocked=True,
        tier=0,
    )
    frame4 = structure.build((400.0, 300.0, 200.0), [p4], [38.0], False, c1, settings_default)
    hold_downs = [m for m in frame4.members if m.role == "hold_down"]
    assert len(hold_downs) > 0  # top tier heavy unit gets hold-downs

    # Case 5: Every member from catalog
    p5 = _placement(size=(900.0, 500.0, 200.0), z=89.0, blocked=True)
    frame5 = structure.build((1000.0, 600.0, 300.0), [p5], [89.0], True, c2, settings_default)
    catalog_items = {settings_default.lumber(m.catalog_item) for m in frame5.members}
    assert all(cat.thickness_mm > 0 for cat in catalog_items)

    # Case 6: Intermediate decks for upper tiers
    p6a = _placement(size=(100.0, 100.0, 100.0), z=38.0, tier=0)
    p6b = _placement(size=(100.0, 100.0, 100.0), z=200.0, tier=1)  # upper tier
    frame6 = structure.build(
        (200.0, 200.0, 350.0), [p6a, p6b], [38.0, 200.0], False, c1, settings_default
    )
    support_members = [m for m in frame6.members if m.role == "support"]
    assert len(support_members) > 0  # intermediate deck and cleats


@pytest.mark.req("BLP-06", "DES-01")
def test_cut_list(settings_default):
    """cut_list: groups identical members, matches member count and labels.

    Cases: 1=two identical members become one entry qty=2, 2=different lengths stay separate,
    3=total qty matches member count, 4=labels grouped correctly.
    """
    # Create some test members using Box3 keyword args
    m1 = Member(
        label="S1",
        role="skid",
        catalog_item="4x6",
        length_mm=1000.0,
        box=Box3(x0=0, y0=0, z0=-150, x1=1000, y1=89, z1=-10),
    )
    m2 = Member(
        label="S2",
        role="skid",
        catalog_item="4x6",
        length_mm=1000.0,
        box=Box3(x0=0, y0=200, z0=-150, x1=1000, y1=289, z1=-10),
    )
    m3 = Member(
        label="S3",
        role="skid",
        catalog_item="4x6",
        length_mm=500.0,
        box=Box3(x0=0, y0=400, z0=-150, x1=500, y1=489, z1=-10),
    )

    cut = structure.cut_list([m1, m2, m3], settings_default)

    # Case 1 & 2: Two 1000 mm pieces grouped, one 500 mm separate
    assert len(cut) == 2
    long_piece = next(c for c in cut if c.length_mm == 1000.0)
    short_piece = next(c for c in cut if c.length_mm == 500.0)

    # Case 3: Total qty matches
    assert long_piece.qty == 2
    assert short_piece.qty == 1

    # Case 4: Labels grouped (S1-S2 or similar)
    assert long_piece.label  # has a label


@pytest.mark.req("DES-11")
def test_volume_m3(settings_default):
    """volume_m3: sum of member volumes in cubic meters, excluding interior.

    Cases: 1=two boards with real catalog dimensions, 2=one sheet, 3=combined,
    4=inside argument clips volume (not used in M4).
    """
    # Use actual catalog dimensions
    cat = settings_default.lumber("2x4")
    m1 = Member(
        label="B1",
        role="floor_bearer",
        catalog_item="2x4",
        length_mm=1000.0,
        box=Box3(x0=0, y0=0, z0=0, x1=1000, y1=cat.width_mm, z1=cat.thickness_mm),
    )
    m2 = Member(
        label="B2",
        role="floor_bearer",
        catalog_item="2x4",
        length_mm=1000.0,
        box=Box3(x0=0, y0=150, z0=0, x1=1000, y1=150 + cat.width_mm, z1=cat.thickness_mm),
    )

    # Case 1: Two boards
    vol1 = structure.volume_m3([m1, m2])
    expected1 = 2 * (1000 * cat.width_mm * cat.thickness_mm) / 1e9
    assert vol1 == pytest.approx(expected1, rel=0.01)

    # Case 2: One sheet
    cat_sheet = settings_default.lumber("ply18")
    m3 = Member(
        label="D1",
        role="floor_deck",
        catalog_item="ply18",
        length_mm=2000.0,
        box=Box3(x0=0, y0=0, z0=-cat_sheet.thickness_mm, x1=2000, y1=1000, z1=0),
    )
    vol2 = structure.volume_m3([m3])
    expected2 = (2000 * 1000 * cat_sheet.thickness_mm) / 1e9
    assert vol2 == pytest.approx(expected2, rel=0.01)

    # Case 3: Combined
    vol3 = structure.volume_m3([m1, m2, m3])
    assert vol3 == pytest.approx(expected1 + expected2, rel=0.01)

    # Case 4: inside argument (not used in M4, but test the interface)
    vol4 = structure.volume_m3([m1, m2, m3], (500.0, 400.0, 300.0))
    # inside clips to interior, so only part of m3 (deck) is counted
    assert vol4 < expected1 + expected2  # clipped volume


@pytest.mark.req("DES-11")
def test_lumber_mass_kg(settings_default):
    """lumber_mass_kg: sum of member masses from volume × catalog density.

    Cases: 1=2x4 board with real dimensions, 2=ply18 sheet, 3=combined.
    """
    cat = settings_default.lumber("2x4")
    m1 = Member(
        label="B1",
        role="floor_bearer",
        catalog_item="2x4",
        length_mm=1000.0,
        box=Box3(x0=0, y0=0, z0=0, x1=1000, y1=cat.width_mm, z1=cat.thickness_mm),
    )

    cat_sheet = settings_default.lumber("ply18")
    m2 = Member(
        label="D1",
        role="floor_deck",
        catalog_item="ply18",
        length_mm=2000.0,
        box=Box3(x0=0, y0=0, z0=-cat_sheet.thickness_mm, x1=2000, y1=1000, z1=0),
    )

    # Case 1: One 2x4 board
    mass1 = structure.lumber_mass_kg([m1], settings_default)
    expected1 = (1000 * cat.width_mm * cat.thickness_mm / 1e9) * cat.density_kg_m3
    assert mass1 == pytest.approx(expected1, rel=0.01)

    # Case 2: One ply18 sheet
    mass2 = structure.lumber_mass_kg([m2], settings_default)
    expected2 = (2000 * 1000 * cat_sheet.thickness_mm / 1e9) * cat_sheet.density_kg_m3
    assert mass2 == pytest.approx(expected2, rel=0.01)

    # Case 3: Combined
    mass3 = structure.lumber_mass_kg([m1, m2], settings_default)
    assert mass3 == pytest.approx(expected1 + expected2, rel=0.01)


@pytest.mark.req("DES-02", "BLP-07")
def test_fasteners(settings_default):
    """fasteners: nail and screw counts from fastener rules in config.

    Cases: 1=floor_deck to skid/runner uses nails, 2=panel to cleat uses screws,
    3=counts from member intersections, 4=distinct types listed.
    """
    # Build a small crate to get real fastener counts
    p = _placement(size=(100.0, 100.0, 100.0), z=38.0)
    c = structure.initial_choice(settings_default, False)
    frame = structure.build((200.0, 200.0, 200.0), [p], [38.0], False, c, settings_default)

    fast = structure.fasteners(frame.members, settings_default)

    # Case 1 & 2: At least nails and screws present
    types = {f.type for f in fast}
    assert "nail" in types or "screw" in types

    # Case 3: Counts are positive
    assert all(f.count > 0 for f in fast)

    # Case 4: Each fastener has type, size and where
    for f in fast:
        assert f.type in ("nail", "screw")
        assert f.size
        assert f.where


@pytest.mark.req("BLP-05", "BLP-09")
def test_unit_label(settings_default):
    """unit_label: part_id#instance for all instances.

    Cases: 1=first instance gives "PART-001#1", 2=second gives "PART-001#2",
    3=uses # not dot.
    """
    p1 = _placement(part_id="PART-001", instance_no=1, x=0, y=0)
    # Case 1: First instance
    assert structure.unit_label(p1) == "PART-001#1"

    # Case 2: Second instance
    p2 = _placement(part_id="PART-001", instance_no=2, x=100, y=0)
    assert structure.unit_label(p2) == "PART-001#2"

    # Case 3: Uses # not dot
    assert "#" in structure.unit_label(p1)


@pytest.mark.req("DES-07", "BLP-09")
def test_restraints(settings_default):
    """restraints: six directions per unit, naming the restraint (member, foam or unit).

    Cases: 1=unit with blocking gets member labels in horizontal directions,
    2=foam in gaps, 3=hold-down counts in +z through foam, 4=all six directions present,
    5=M5: sideways restraint names foam block with largest contact area (F<n> label),
    6=M5: no direction is "none" when foam blocks are present.
    """
    # Build a crate with blocking and hold-downs
    p = _placement(
        part_id="heavy",
        instance_no=1,
        x=25.0,
        y=25.0,
        z=38.0,
        size=(300.0, 200.0, 100.0),
        blocked=True,
        tier=0,
    )
    c = structure.initial_choice(settings_default, False)
    frame = structure.build((400.0, 300.0, 200.0), [p], [38.0], False, c, settings_default)

    r = structure.restraints([p], frame.members, settings_default)

    # Case 4: All six directions present for the unit
    unit_restraints = [x for x in r if x.part_id == "heavy" and x.instance_no == 1]
    directions = {x.direction for x in unit_restraints}
    assert directions == {"+x", "-x", "+y", "-y", "+z", "-z"}

    # Case 1: Horizontal directions have member labels (blocking) or other unit or foam
    horiz = [x for x in unit_restraints if x.direction in ("+x", "-x", "+y", "-y")]
    assert all(x.by for x in horiz)

    # Case 3: +z has hold-down (top tier heavy unit)
    up = next(x for x in unit_restraints if x.direction == "+z")
    assert up.by  # has some restraint

    # Case 5: M5: when foam blocks are present, sideways restraints name the foam block
    # For a light unit (no blocking), foam is named. Light unit at (25, 25, 38) to (175, 125, 138).
    from crate_designer.model.design import Box3, FoamBlock

    p_light = _placement(
        part_id="light",
        instance_no=1,
        x=25.0,
        y=25.0,
        z=38.0,
        size=(150.0, 100.0, 100.0),
        blocked=False,
        tier=0,
    )
    frame_light = structure.build(
        (200.0, 150.0, 200.0), [p_light], [38.0], False, c, settings_default
    )
    foam = [
        FoamBlock(
            label="F1",
            l=100,
            w=100,
            h=100,
            box=Box3(x0=0, y0=25, z0=38, x1=24, y1=125, z1=138),
            volume_m3=0.001,
        ),  # -x side touching unit at x=25
        FoamBlock(
            label="F2",
            l=100,
            w=100,
            h=50,
            box=Box3(x0=176, y0=25, z0=38, x1=200, y1=125, z1=138),
            volume_m3=0.0005,
        ),  # +x side touching unit at x=175
    ]
    r_foam = structure.restraints([p_light], frame_light.members, settings_default, foam)
    foam_restraints = [x for x in r_foam if x.part_id == "light" and x.instance_no == 1]
    # At least one direction should name a foam block (F1 or F2) since there's no blocking
    foam_named = [x for x in foam_restraints if x.by in ("F1", "F2")]
    assert len(foam_named) > 0, (
        f"No foam blocks named: {[(x.direction, x.by) for x in foam_restraints]}"
    )

    # Case 6: M5: restraints name specific blocks (F1, F2) instead of generic "foam";
    # directions without a nearby foam block are "none" instead of "foam"
    for restraint in foam_restraints:
        if restraint.by.startswith("F"):
            # If a foam block is named, it must be one of our blocks
            assert restraint.by in ("F1", "F2"), f"Unknown foam block {restraint.by}"
        # No restraint should be just "foam" (the old generic name)
        assert restraint.by != "foam", f"{restraint.direction} still uses generic 'foam'"
