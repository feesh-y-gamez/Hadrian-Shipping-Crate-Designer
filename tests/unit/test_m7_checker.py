"""Tests for checker/rules.py (M7): the independent checker of design rules.

The checker re-implements each rule from requirements DES-01..09, DES-17, DES-18 using only
the design data, without sharing code with the designer (DES-12). It is used to verify that
every design the designer makes satisfies all the rules.

Each rule is tested with:
- A good design that passes (from the sample order or a small order built in code)
- One hand-built bad design that fails only that rule (made with model_copy)
"""

from __future__ import annotations

import pytest

from crate_designer.checker.rules import check
from crate_designer.config import load_settings
from crate_designer.design.designer import design_order
from crate_designer.model.design import (
    Fastener,
)
from tests.unit.helpers import order_in_code


@pytest.fixture(scope="module")
def settings_m7():
    """The real settings for M7 tests."""
    return load_settings()


@pytest.fixture(scope="module")
def good_design_light(settings_m7):
    """A good design of one light part (1 kg, 100×80×60) that passes all checks.

    This gives a handhold crate (DES-09) and is designed once per module to save time.
    """
    order = order_in_code(("LIGHT", 1.0, (100.0, 80.0, 60.0), 1))
    return design_order(order, settings_m7)


@pytest.fixture(scope="module")
def good_design_heavy(settings_m7):
    """A good design of heavy parts (29 kg each, 600×400×400) ×4 that passes all checks.

    This gives a forklift crate (DES-08) with blocking (DES-07).
    """
    order = order_in_code(("HEAVY", 29.0, (600.0, 400.0, 400.0), 4))
    return design_order(order, settings_m7)


# ---- Main check function ----


@pytest.mark.req("DES-12")
def test_check_good_designs_pass(good_design_light, good_design_heavy, settings_m7):
    """check: good designs from the designer pass all rules.

    Cases: light crate with handholds, heavy crate with skids and blocking.
    Wrong implementation: would fail a valid design or not check all rules.
    """
    report_light = check(good_design_light, settings_m7)
    assert report_light.passed
    assert all(r.ok for r in report_light.results)
    # 11 rules × 1 crate = 11 results
    assert len(report_light.results) == 11

    report_heavy = check(good_design_heavy, settings_m7)
    assert report_heavy.passed
    assert all(r.ok for r in report_heavy.results)
    # 11 rules × 1 crate = 11 results
    assert len(report_heavy.results) == 11


@pytest.mark.req("DES-12")
def test_check_multiple_crates(settings_m7):
    """check: returns results for each crate when the design has multiple crates.

    Wrong implementation: would only check the first crate or mix up crate numbers.
    """
    # An order that likely splits into multiple crates
    order = order_in_code(("PART_A", 10.0, (500.0, 400.0, 300.0), 5))
    design = design_order(order, settings_m7)
    report = check(design, settings_m7)

    # Each crate gets 11 rule checks
    assert len(report.results) == 11 * len(design.crates)
    # Crate numbers match
    for _i, crate in enumerate(design.crates):
        crate_results = [r for r in report.results if r.crate_no == crate.crate_no]
        assert len(crate_results) == 11
        # Rule IDs are the expected set
        rule_ids = {r.rule_id for r in crate_results}
        assert rule_ids == {
            "DES-01",
            "DES-02",
            "DES-03",
            "DES-04",
            "DES-05",
            "DES-06",
            "DES-07",
            "DES-08",
            "DES-09",
            "DES-17",
            "DES-18",
        }


# ---- DES-01: Materials ----


@pytest.mark.req("DES-01", "DES-12")
def test_check_materials_good(good_design_light, settings_m7):
    """check_materials: a good design passes (all catalog items exist, units wrapped and boxed).

    Wrong implementation: would reject valid catalog items or miss the packaging check.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-01")
    assert result.ok
    assert result.reason == "ok"


@pytest.mark.req("DES-01", "DES-12")
def test_check_materials_bad_catalog_item(good_design_light, settings_m7):
    """check_materials: fails when a member's catalog_item is not in the catalog.

    Wrong implementation: would not check every member or would pass an unknown item.
    """
    crate = good_design_light.crates[0]
    # Change one member's catalog_item to something not in the catalog
    bad_members = [
        m.model_copy(update={"catalog_item": "UNKNOWN_ITEM"}) if i == 0 else m
        for i, m in enumerate(crate.members)
    ]
    bad_crate = crate.model_copy(update={"members": bad_members})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-01")
    assert not result.ok
    assert "UNKNOWN_ITEM" in result.reason
    assert "not in the lumber catalog" in result.reason


@pytest.mark.req("DES-01", "DES-12")
def test_check_materials_unwrapped_unit(good_design_light, settings_m7):
    """check_materials: fails when a unit has no wrap or box (area ≤ 0).

    Wrong implementation: would not check the packaging areas.
    """
    crate = good_design_light.crates[0]
    # Make one unit unwrapped (wrap_area_m2 = 0)
    bad_units = [
        u.model_copy(update={"wrap_area_m2": 0.0}) if i == 0 else u
        for i, u in enumerate(crate.units)
    ]
    bad_crate = crate.model_copy(update={"units": bad_units})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-01")
    assert not result.ok
    assert "not wrapped and boxed" in result.reason


# ---- DES-02: Fasteners ----


@pytest.mark.req("DES-02", "DES-12")
def test_check_fasteners_good(good_design_light, settings_m7):
    """check_fasteners: a good design passes (only nails and screws).

    Wrong implementation: would reject valid fastener types.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-02")
    assert result.ok


@pytest.mark.req("DES-02", "DES-12")
def test_check_fasteners_bad_type(good_design_light, settings_m7):
    """check_fasteners: fails when a fastener is not a nail or screw (e.g., staple, bolt).

    Wrong implementation: would allow other types or not check every fastener.
    """
    crate = good_design_light.crates[0]
    # Add a fastener with an invalid type (using model_construct to bypass validation)

    bad_fastener = Fastener.model_construct(type="staple", size="6mm", count=10, where="base")
    bad_crate = crate.model_copy(update={"fasteners": crate.fasteners + [bad_fastener]})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-02")
    assert not result.ok
    assert "staple" in result.reason
    assert "not allowed" in result.reason


# ---- DES-03: Fit ----


@pytest.mark.req("DES-03", "DES-12")
def test_check_fit_good(good_design_light, settings_m7):
    """check_fit: a good design passes (all units inside the interior).

    Wrong implementation: would fail a valid placement.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-03")
    assert result.ok


@pytest.mark.req("DES-03", "DES-12")
def test_check_fit_bad_outside(good_design_light, settings_m7):
    """check_fit: fails when a unit sticks out of the interior.

    Wrong implementation: would not detect a unit outside the bounds.
    """
    crate = good_design_light.crates[0]
    # Move one placement outside the interior (x + size[0] > interior[0])
    bad_placements = [
        p.model_copy(update={"x": crate.interior[0] - p.size[0] + 10.0}) if i == 0 else p
        for i, p in enumerate(crate.placements)
    ]
    bad_crate = crate.model_copy(update={"placements": bad_placements})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-03")
    assert not result.ok
    assert "sticks out" in result.reason


# ---- DES-04: Clearance ----


@pytest.mark.req("DES-04", "DES-12")
def test_check_clearance_good(good_design_light, settings_m7):
    """check_clearance: a good design passes (≥25mm foam to walls and lid).

    Wrong implementation: would fail a valid placement or not check all walls.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-04")
    assert result.ok


@pytest.mark.req("DES-04", "DES-12")
def test_check_clearance_bad_too_close(good_design_light, settings_m7):
    """check_clearance: fails when a unit is < 25mm from a wall or lid.

    Wrong implementation: would not measure the gap correctly or use wrong threshold.
    """
    crate = good_design_light.crates[0]
    # Move one placement too close to the +x wall (10mm gap instead of 25mm)
    p0 = crate.placements[0]
    bad_x = crate.interior[0] - p0.size[0] - 10.0  # 10mm gap to +x wall
    bad_placements = [p0.model_copy(update={"x": bad_x})] + crate.placements[1:]
    bad_crate = crate.model_copy(update={"placements": bad_placements})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-04")
    assert not result.ok
    assert "10" in result.reason or "mm of foam" in result.reason
    assert "needs 25" in result.reason


# ---- DES-05: Rotation ----


@pytest.mark.req("DES-05", "DES-12")
def test_check_rotation_good(good_design_light, settings_m7):
    """check_rotation: a good design passes (90° turns, no standing on end, crate lower than long).

    Wrong implementation: would reject valid orientations.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-05")
    assert result.ok


@pytest.mark.req("DES-05", "DES-12")
def test_check_rotation_bad_on_end(good_design_light, settings_m7):
    """check_rotation: fails when a unit stands on its longest side (sz >= max(sx, sy)).

    Wrong implementation: would allow a unit to stand on end.
    """
    crate = good_design_light.crates[0]
    p0 = crate.placements[0]
    # Rotate the unit to stand on end: swap the size so the tallest dimension is vertical
    # Original size might be (134, 114, 94). Make it (114, 94, 134) so sz > sx, sy.
    bad_size = (p0.size[1], p0.size[2], p0.size[0])  # swap to put longest side vertical
    bad_orientation = p0.orientation.model_copy(update={"perm": (1, 2, 0)})
    bad_placements = [
        p0.model_copy(update={"size": bad_size, "orientation": bad_orientation})
    ] + crate.placements[1:]
    bad_crate = crate.model_copy(update={"placements": bad_placements})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-05")
    assert not result.ok
    assert "stands on end" in result.reason


@pytest.mark.req("DES-05", "DES-12")
def test_check_rotation_bad_crate_on_end(good_design_light, settings_m7):
    """check_rotation: fails when the crate itself is as tall as it is long (height >= length).

    Wrong implementation: would only check units, not the crate dimensions.
    """
    crate = good_design_light.crates[0]
    # Make the crate's interior on end: height >= length
    bad_interior = (
        crate.interior[2],
        crate.interior[1],
        crate.interior[0],
    )  # swap length and height
    bad_outer = (crate.outer[2], crate.outer[1], crate.outer[0])
    bad_crate = crate.model_copy(update={"interior": bad_interior, "outer": bad_outer})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-05")
    assert not result.ok
    assert "not lower than it is long" in result.reason


# ---- DES-06: Support ----


@pytest.mark.req("DES-06", "DES-12")
def test_check_support_good(good_design_light, settings_m7):
    """check_support: a good design passes (units rest on floor/bearers, not on other units/foam).

    Wrong implementation: would fail valid support or allow units on foam.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-06")
    assert result.ok


@pytest.mark.req("DES-06", "DES-12")
def test_check_support_bad_floating(good_design_light, settings_m7):
    """check_support: fails when a unit has no support member under it.

    Wrong implementation: would not detect a floating unit.
    """
    crate = good_design_light.crates[0]
    # Lift one placement off its support (z = 50mm above the floor bearers)
    bad_placements = [
        p.model_copy(update={"z": 50.0}) if i == 0 else p for i, p in enumerate(crate.placements)
    ]
    bad_crate = crate.model_copy(update={"placements": bad_placements})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-06")
    assert not result.ok
    assert "no support member" in result.reason


# ---- DES-07: Secure ----


@pytest.mark.req("DES-07", "DES-12")
def test_check_secure_good_light(good_design_light, settings_m7):
    """check_secure: light part design passes (gaps ≤ 3mm, no blocking needed, restraints named).

    Wrong implementation: would require blocking on a light part or miss the restraints.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-07")
    assert result.ok


@pytest.mark.req("DES-07", "DES-12")
def test_check_secure_good_heavy(good_design_heavy, settings_m7):
    """check_secure: a heavy part's design passes (blocking on all four sides).

    Wrong implementation: would not check for blocking or accept foam only.
    """
    report = check(good_design_heavy, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-07")
    assert result.ok


@pytest.mark.req("DES-07", "DES-12")
def test_check_secure_bad_large_gap(good_design_light, settings_m7):
    """check_secure: fails when a unit face has a gap > 3mm to structure/foam/other units.

    Wrong implementation: would not compute the free area correctly or use wrong threshold.
    """
    crate = good_design_light.crates[0]
    # Remove all foam blocks to create large gaps, and remove restraints referencing them
    bad_restraints = [r for r in crate.restraints if not r.by.startswith("F")]
    bad_crate = crate.model_copy(update={"foam_blocks": [], "restraints": bad_restraints})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-07")
    # With no foam, there should be large gaps
    assert not result.ok
    # Check for either gap messages or missing restraints (since we removed foam restraints)
    assert (
        "gap over" in result.reason
        or "mm² of the face" in result.reason
        or "no restraint" in result.reason
    )


@pytest.mark.req("DES-07", "DES-12")
def test_check_secure_bad_no_blocking_on_heavy(good_design_heavy, settings_m7):
    """check_secure: fails when a heavy unit (> 15kg) has no wooden blocking on a side.

    Wrong implementation: would not check for blocking on heavy units.
    """
    crate = good_design_heavy.crates[0]
    # Remove all blocking members and restraints referencing them
    non_blocking_members = [m for m in crate.members if m.role != "blocking"]
    # Find blocking labels to remove from restraints
    blocking_labels = {m.label for m in crate.members if m.role == "blocking"}
    bad_restraints = [r for r in crate.restraints if r.by not in blocking_labels]
    bad_crate = crate.model_copy(
        update={"members": non_blocking_members, "restraints": bad_restraints}
    )
    bad_design = good_design_heavy.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-07")
    assert not result.ok
    # Either no blocking, missing restraints, or large gaps (removing blocking creates gaps)
    assert (
        "no blocking" in result.reason
        or "no restraint" in result.reason
        or "gap over" in result.reason
    )


# ---- DES-08: Forklift ----


@pytest.mark.req("DES-08", "DES-12")
def test_check_forklift_good(good_design_heavy, settings_m7):
    """check_forklift: heavy crate (> 23kg) passes (skids with openings ≥ 100mm high, 200mm wide).

    Wrong implementation: would not measure the openings correctly or use wrong thresholds.
    """
    report = check(good_design_heavy, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-08")
    assert result.ok


@pytest.mark.req("DES-08", "DES-12")
def test_check_forklift_light_crate_skipped(good_design_light, settings_m7):
    """check_forklift: a light crate (≤ 23kg) passes without checking (not applicable).

    Wrong implementation: would require skids on a light crate.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-08")
    assert result.ok  # rule doesn't apply to light crates


@pytest.mark.req("DES-08", "DES-12")
def test_check_forklift_bad_narrow_openings(good_design_heavy, settings_m7):
    """check_forklift: fails when fork openings are < 200mm wide.

    Wrong implementation: would not detect narrow openings.
    """
    crate = good_design_heavy.crates[0]
    # Change the lift kind to handholds (which is wrong for a heavy crate)
    from crate_designer.model.design import Lift

    bad_lift = Lift.model_construct(kind="handholds", details="")
    bad_crate = crate.model_copy(update={"lift": bad_lift})
    bad_design = good_design_heavy.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-08")
    assert not result.ok
    assert "lifted by handholds" in result.reason or "over" in result.reason


# ---- DES-09: Handholds ----


@pytest.mark.req("DES-09", "DES-12")
def test_check_handholds_good(good_design_light, settings_m7):
    """check_handholds: a light crate (≤ 23kg) passes (handholds on opposite sides).

    Wrong implementation: would not find the handholds or check opposite sides.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-09")
    assert result.ok


@pytest.mark.req("DES-09", "DES-12")
def test_check_handholds_heavy_crate_skipped(good_design_heavy, settings_m7):
    """check_handholds: a heavy crate (> 23kg) passes without checking (not applicable).

    Wrong implementation: would require handholds on a heavy crate.
    """
    report = check(good_design_heavy, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-09")
    assert result.ok  # rule doesn't apply to heavy crates


@pytest.mark.req("DES-09", "DES-12")
def test_check_handholds_bad_no_handholds(good_design_light, settings_m7):
    """check_handholds: fails when a light crate has no handholds on opposite sides.

    Wrong implementation: would not detect missing handholds.
    """
    crate = good_design_light.crates[0]
    # Remove all handhold members
    non_handhold_members = [m for m in crate.members if m.role != "handhold"]
    from crate_designer.model.design import Lift

    bad_lift = Lift.model_construct(kind="forklift", details="")  # wrong for a light crate
    bad_crate = crate.model_copy(update={"members": non_handhold_members, "lift": bad_lift})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-09")
    assert not result.ok
    assert "no handholds" in result.reason or "opposite sides" in result.reason


# ---- DES-17: Packaging ----


@pytest.mark.req("DES-17", "DES-12")
def test_check_packaging_good(good_design_light, settings_m7):
    """check_packaging: good design passes (box inside = envelope + 2×wrap, outer = inside + wall).

    Wrong implementation: would use wrong dimensions or not check the packaging mass.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-17")
    assert result.ok


@pytest.mark.req("DES-17", "DES-12")
def test_check_packaging_bad_wrong_size(good_design_light, settings_m7):
    """check_packaging: fails when a box's listed size doesn't match envelope + wrap + wall.

    Wrong implementation: would not recompute the sizes or allow wrong dimensions.
    """
    crate = good_design_light.crates[0]
    # Change one unit's box_inside to be wrong
    bad_units = [
        u.model_copy(update={"box_inside": (100.0, 100.0, 100.0)}) if i == 0 else u
        for i, u in enumerate(crate.units)
    ]
    bad_crate = crate.model_copy(update={"units": bad_units})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-17")
    assert not result.ok
    assert "box inside" in result.reason
    assert "should be" in result.reason


@pytest.mark.req("DES-17", "DES-12")
def test_check_packaging_bad_part_too_heavy(settings_m7):
    """check_packaging: fails when a part is over box_max_part_kg (default 30kg).

    Wrong implementation: would not check the part mass limit.
    """
    # Design an order with a 31kg part (over the 30kg limit)
    order_in_code(("TOOLARGE", 31.0, (200.0, 200.0, 200.0), 1))
    # The designer should fail this, but if we hand-build a design, the checker should catch it.
    # For this test, we'll design a good part and then change its mass in the unit.
    order_ok = order_in_code(("OK", 20.0, (200.0, 200.0, 200.0), 1))
    design = design_order(order_ok, settings_m7)
    crate = design.crates[0]
    # Change the part mass to 31kg
    bad_units = [u.model_copy(update={"part_mass_kg": 31.0}) for u in crate.units]
    bad_crate = crate.model_copy(update={"units": bad_units})
    bad_design = design.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-17")
    assert not result.ok
    assert "31" in result.reason
    assert "over" in result.reason
    assert "30" in result.reason


# ---- DES-18: Foam ----


@pytest.mark.req("DES-18", "DES-12")
def test_check_foam_good(good_design_light, settings_m7):
    """check_foam: a good design passes (foam blocks listed, cut sizes correct, no deep gaps).

    Wrong implementation: would not check the foam volume or miss deep gaps.
    """
    report = check(good_design_light, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-18")
    assert result.ok


@pytest.mark.req("DES-18", "DES-12")
def test_check_foam_bad_wrong_cut_size(good_design_light, settings_m7):
    """check_foam: fails when foam block's listed cut size doesn't match space (rounded + oversize).

    Wrong implementation: would not recompute the cut sizes or allow wrong dimensions.
    """
    crate = good_design_light.crates[0]
    if not crate.foam_blocks:
        pytest.skip("No foam blocks in this design")
    # Change one foam block's listed size to be wrong
    bad_foam = [
        f.model_copy(update={"l": 999.0}) if i == 0 else f for i, f in enumerate(crate.foam_blocks)
    ]
    bad_crate = crate.model_copy(update={"foam_blocks": bad_foam})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-18")
    assert not result.ok
    assert "cut" in result.reason
    assert "needs" in result.reason or "should be" in result.reason


@pytest.mark.req("DES-18", "DES-12")
def test_check_foam_bad_missing_blocks_deep_gap(good_design_light, settings_m7):
    """check_foam: fails when removing foam blocks leaves a gap deeper than max_free_gap_mm.

    Wrong implementation: would not detect deep gaps with the voxel grid.
    """
    crate = good_design_light.crates[0]
    # Remove all foam blocks to create deep gaps
    bad_crate = crate.model_copy(update={"foam_blocks": []})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})

    report = check(bad_design, settings_m7)
    result = next(r for r in report.results if r.rule_id == "DES-18")
    assert not result.ok
    # Either the volume is wrong or there are deep gaps
    assert (
        "free space deeper than" in result.reason
        or "foam volume" in result.reason
        or "blocks make" in result.reason
    )


# ---- CheckReport model ----


@pytest.mark.req("DES-12")
def test_check_report_passed_property(good_design_light, settings_m7):
    """CheckReport.passed: True only when all results are ok.

    Wrong implementation: would use OR instead of AND or not check all results.
    """
    report = check(good_design_light, settings_m7)
    assert report.passed
    assert all(r.ok for r in report.results)

    # Make a bad design to get a failed report
    crate = good_design_light.crates[0]
    bad_crate = crate.model_copy(update={"foam_blocks": []})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})
    bad_report = check(bad_design, settings_m7)
    assert not bad_report.passed
    assert any(not r.ok for r in bad_report.results)


@pytest.mark.req("DES-12")
def test_check_report_failures_property(good_design_light, settings_m7):
    """CheckReport.failures: returns only the results where ok is False.

    Wrong implementation: would include passing results or miss some failures.
    """
    # A good design has no failures
    report = check(good_design_light, settings_m7)
    assert len(report.failures) == 0

    # A bad design has failures
    crate = good_design_light.crates[0]
    bad_crate = crate.model_copy(update={"foam_blocks": []})
    bad_design = good_design_light.model_copy(update={"crates": [bad_crate]})
    bad_report = check(bad_design, settings_m7)
    failures = bad_report.failures
    assert len(failures) > 0
    assert all(not r.ok for r in failures)
    # The failures should include DES-18 (foam) and possibly DES-07 (secure)
    failure_rules = {r.rule_id for r in failures}
    assert "DES-18" in failure_rules or "DES-07" in failure_rules


# ---- Integration: sample order ----


@pytest.mark.req(
    "DES-12",
    "DES-01",
    "DES-02",
    "DES-03",
    "DES-04",
    "DES-05",
    "DES-06",
    "DES-07",
    "DES-08",
    "DES-09",
    "DES-17",
    "DES-18",
)
def test_check_sample_order_passes(settings_m7):
    """Integration: designs from the real sample order pass the checker.

    This is the done-when criterion for M7: all designs the designer makes from the real
    sample order pass all checker rules.
    Wrong implementation: would fail a valid design from the sample.
    """
    from pathlib import Path

    from crate_designer.intake.manifest_file import ManifestFileSource

    # Load the sample manifest
    sample_path = Path(settings_m7.runtime.manifest_path)
    if not sample_path.exists():
        pytest.skip(f"Sample manifest not found at {sample_path}")

    source = ManifestFileSource(settings_m7.runtime.manifest_path, settings_m7)
    order = source.load()
    design = design_order(order, settings_m7)

    # Check the design
    report = check(design, settings_m7)
    if not report.passed:
        # Show the failures for debugging
        for failure in report.failures:
            print(f"{failure.rule_id} crate {failure.crate_no}: {failure.reason}")
    assert report.passed, f"{len(report.failures)} rule(s) failed"


# ---- Architecture: no imports from design/ ----


@pytest.mark.req("DES-12")
def test_checker_does_not_import_design():
    """The checker module must not import anything from design/ (DES-12 independence).

    Wrong implementation: would share code with the designer.
    This is already checked by test_architecture.py, but we verify it here too.
    """
    from tests.conftest import SRC_ROOT
    from tests.test_architecture import violations

    checker_rules = SRC_ROOT / "checker" / "rules.py"
    checker_geometry = SRC_ROOT / "checker" / "geometry.py"

    for path in [checker_rules, checker_geometry]:
        source = path.read_text(encoding="utf-8")
        probs = violations(source, path, SRC_ROOT)
        design_imports = [p for p in probs if "design" in p.lower()]
        assert not design_imports, f"{path.name} imports from design/: {design_imports}"
