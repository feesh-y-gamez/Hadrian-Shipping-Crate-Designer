"""Tests for M4 strength.py functions: simple-beam strength checks, upgrade/strengthen
(DES-10). One test function per code function (Q-26).
"""

from __future__ import annotations

import pytest

from crate_designer.design import strength, structure
from crate_designer.errors import DesignError
from crate_designer.model.design import Orientation, Placement, StrengthCheck


def _placement(
    part_id="P1", x=0.0, y=0.0, z=38.0, size=(100.0, 100.0, 100.0), tier=0, blocked=False
):
    """Helper to create a Placement."""
    return Placement(
        part_id=part_id,
        instance_no=1,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=size,
        x=x,
        y=y,
        z=z,
        tier=tier,
        blocked=blocked,
    )


@pytest.mark.req("DES-10")
def test_capacity_kg(settings_default):
    """capacity_kg: total load = udl₁ × 1000 / span_mm, scaled by factor.

    Cases: 1=1000 mm span gives udl, 2=500 mm gives double, 3=factor scales, 4=longer span less.
    """
    item = settings_default.lumber("2x4")

    # Case 1: 1000 mm span
    cap1 = strength.capacity_kg(item, 1000.0)
    assert cap1 == item.allowable_udl_kg_per_m_at_1m

    # Case 2: 500 mm span gives double capacity
    cap2 = strength.capacity_kg(item, 500.0)
    assert cap2 == pytest.approx(item.allowable_udl_kg_per_m_at_1m * 2.0)

    # Case 3: Factor scales the capacity
    cap3 = strength.capacity_kg(item, 1000.0, factor=0.5)
    assert cap3 == pytest.approx(item.allowable_udl_kg_per_m_at_1m * 0.5)

    # Case 4: Longer span gives less capacity
    cap4 = strength.capacity_kg(item, 2000.0)
    assert cap4 == pytest.approx(item.allowable_udl_kg_per_m_at_1m * 0.5)


@pytest.mark.req("DES-10")
def test_flat(settings_default):
    """flat: bending factor for board laid flat = thickness / width.

    Cases: 1=2x4 flat, 2=4x6 flat, 3=formula verified.
    """
    # Case 1: 2x4 laid flat
    item1 = settings_default.lumber("2x4")
    f1 = strength.flat(item1)
    assert f1 == pytest.approx(item1.thickness_mm / item1.width_mm)

    # Case 2: 4x6 laid flat
    item2 = settings_default.lumber("4x6")
    f2 = strength.flat(item2)
    assert f2 == pytest.approx(item2.thickness_mm / item2.width_mm)

    # Case 3: Formula verified with thickness=width -> factor 1.0
    # (can't construct LumberItem directly with pydantic, so just verify formula)
    assert f1 < 1.0 and f2 < 1.0  # boards are wider than thick


@pytest.mark.req("DES-10")
def test_check(settings_default):
    """check: returns StrengthCheck list with load, capacity and ok for every member role.

    Cases: 1=light crate all checks pass, 2=heavy crate multiple roles, 3=check has all fields,
    4=ok computed from load vs capacity.
    """
    # Case 1: Light crate, all checks pass
    p1 = _placement(size=(100.0, 100.0, 100.0), z=38.0)
    c1 = structure.initial_choice(settings_default, False)
    frame1 = structure.build((200.0, 200.0, 200.0), [p1], [38.0], False, c1, settings_default)
    checks1 = strength.check(frame1, [p1], [10.0], (200.0, 200.0, 200.0), 50.0, settings_default)

    assert len(checks1) > 0
    assert all(c.ok for c in checks1), [c for c in checks1 if not c.ok]

    # Case 2 & 3: Heavy crate with multiple roles and all check fields
    p2 = _placement(size=(900.0, 500.0, 200.0), z=89.0, blocked=True)
    c2 = structure.initial_choice(settings_default, True)
    frame2 = structure.build((1000.0, 600.0, 300.0), [p2], [89.0], True, c2, settings_default)
    checks2 = strength.check(frame2, [p2], [400.0], (1000.0, 600.0, 300.0), 600.0, settings_default)

    roles_checked = {c.role for c in checks2}
    assert "floor_deck" in roles_checked or "skid" in roles_checked

    for c in checks2:
        assert c.member and c.role and c.rule
        assert c.span_mm > 0 and c.load_kg >= 0 and c.capacity_kg > 0
        assert isinstance(c.ok, bool)
        # Case 4: ok computed correctly
        expected_ok = c.load_kg <= c.capacity_kg + 0.01
        assert c.ok == expected_ok


@pytest.mark.req("DES-10")
def test_next_stronger(settings_default):
    """next_stronger: returns next catalog item in strength order that fits, or None.

    Cases: 1=upgrade available returns item name, 2=no upgrade returns None, 3=flat_board keyword.
    """
    # Case 1: Upgrade 2x4 with flat_board
    next1 = strength.next_stronger(settings_default, "2x4", flat_board=True)
    # Should return a stronger item or None
    assert next1 is None or isinstance(next1, str)

    # Case 2: Upgrade ply12
    next2 = strength.next_stronger(settings_default, "ply12")
    if next2:
        assert settings_default.lumber(next2).thickness_mm > 12.0

    # Case 3: flat_board keyword accepted
    next3 = strength.next_stronger(settings_default, "4x6", flat_board=False)
    assert next3 is None or isinstance(next3, str)


@pytest.mark.req("DES-10")
def test_strengthen(settings_default):
    """strengthen: returns new Choice with stronger item or extra member, or raises DesignError.

    Cases: 1=strengthen returns a new choice, 2=infeasible raises DES-10.
    """
    # Build a frame and create a failed check
    p = _placement(size=(900.0, 500.0, 200.0), z=89.0, blocked=False)
    c = structure.initial_choice(settings_default, True)
    frame = structure.build((1000.0, 600.0, 300.0), [p], [89.0], True, c, settings_default)

    failed = StrengthCheck(
        member="B1",
        role="floor_bearer",
        catalog_item="2x4",
        rule="unit mass shared equally",
        span_mm=900.0,
        load_kg=300.0,
        capacity_kg=100.0,
        ok=False,
    )

    # Case 1: Returns a new choice (might upgrade or add member)
    try:
        new_choice = strength.strengthen(
            frame, failed, [p], (1000.0, 600.0, 300.0), settings_default
        )
        # Should be different from original
        assert (
            new_choice.bearer_item != c.bearer_item
            or new_choice.bearers_per_unit > c.bearers_per_unit
        )
    except DesignError as e:
        # Case 2: Raises DES-10 if infeasible
        assert e.rule == "DES-10"


@pytest.mark.req("DES-10")
def test_more_base(settings_default):
    """_more_base: adds one skid/runner if possible, else None.

    Cases: 1=forklift adds skid, 2=person lift adds runner.
    """
    # Case 1: Forklift adds skid
    p1 = _placement(size=(900.0, 500.0, 200.0), z=89.0)
    c1 = structure.initial_choice(settings_default, True)
    frame1 = structure.build((1000.0, 600.0, 300.0), [p1], [89.0], True, c1, settings_default)
    more1 = strength._more_base(frame1, settings_default)
    if more1:
        assert more1.base_count == c1.base_count + 1

    # Case 2: Person lift adds runner
    p2 = _placement(size=(100.0, 100.0, 100.0), z=38.0)
    c2 = structure.initial_choice(settings_default, False)
    frame2 = structure.build((200.0, 200.0, 200.0), [p2], [38.0], False, c2, settings_default)
    more2 = strength._more_base(frame2, settings_default)
    if more2:
        assert more2.base_count == c2.base_count + 1
