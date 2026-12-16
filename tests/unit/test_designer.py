"""Tests for design/designer.py (SPL-01, DES-05/07/08/09/11/14/15/17, DES-13, ORD-10)."""

from __future__ import annotations

import math
from collections import Counter

import pytest

from crate_designer.design.designer import design_order
from crate_designer.errors import DesignError
from tests.unit.helpers import order_in_code, settings_with

SMALL = ("T-1", 2.0, (100.0, 80.0, 60.0), 1)


@pytest.mark.req("DES-11", "DES-09", "DES-17", "DES-15", "DES-05")
def test_single_light_part_end_to_end_by_hand(settings_default):
    """100 x 80 x 60 mm, 2 kg, qty 1. Box 134 x 114 x 94. M3 chooses cheapest candidate.
    Check properties: not on end, handholds, gross weight components, clearance.
    M5: foam blocks are real (F1…Fn), volume equals sum of block cut volumes."""
    (c,) = design_order(order_in_code(SMALL), settings_default).crates
    # DES-05(b): not on end
    assert c.interior[2] < c.interior[0] and c.outer[2] < c.outer[0], "On end"
    # DES-17: packed size is 134 x 114 x 94 (some permutation)
    assert len(c.placements) == 1
    assert sorted(c.placements[0].size) == [94.0, 114.0, 134.0]
    # DES-04: clearance ≥ 25 mm to walls/lid
    p = c.placements[0]
    assert p.x >= 25.0 and p.y >= 25.0
    assert p.x + p.size[0] <= c.interior[0] - 25.0
    assert p.y + p.size[1] <= c.interior[1] - 25.0
    assert p.z + p.size[2] <= c.interior[2] - 25.0
    # DES-11: gross weight = parts + packaging + lumber + fasteners
    assert c.parts_mass_kg == 2.0
    assert c.gross_kg == pytest.approx(
        c.parts_mass_kg + c.packaging_mass_kg + c.lumber_mass_kg + c.fastener_mass_kg, abs=0.1
    )
    # DES-09: handholds for light crate
    assert c.lift.kind == "handholds" and c.lift.details.startswith("Two-person")
    assert c.gross_kg <= 23
    assert c.cost is not None and c.cost.total > 0
    assert c.contents == "1 × Part T-1 (T-1)"
    # M5: foam blocks are real, labelled F1…Fn, volume equals sum of block cut volumes
    assert len(c.foam_blocks) > 0, "No foam blocks"
    assert all(f.label.startswith("F") for f in c.foam_blocks), "Foam labels not F1…Fn"
    expected = [f"F{i + 1}" for i in range(len(c.foam_blocks))]
    assert [f.label for f in c.foam_blocks] == expected, "Foam labels not sequential"
    block_volume_sum = sum(f.volume_m3 for f in c.foam_blocks)
    # foam_volume_m3 is rounded to 4 decimals in designer.py, so allow that tolerance
    assert c.foam_volume_m3 == pytest.approx(block_volume_sum, abs=1e-4)


@pytest.mark.req("DES-09", "DES-08")
def test_lift_decision_boundary_at_person_lift_limit(tmp_path, settings_default):
    """Gross is compared with <=: limit == gross -> handholds; limit just below -> skids."""
    g = design_order(order_in_code(SMALL), settings_default).crates[0].gross_kg
    at = settings_with(tmp_path, ("person_lift_max_kg = 23", f"person_lift_max_kg = {g}"))
    roles_at = {p.role for p in design_order(order_in_code(SMALL), at).crates[0].cut_list}
    assert "handhold" in roles_at and "skid" not in roles_at
    under = settings_with(
        tmp_path, ("person_lift_max_kg = 23", f"person_lift_max_kg = {g - 0.01}"), name="u.toml"
    )
    crate = design_order(order_in_code(SMALL), under).crates[0]
    assert "skid" in {p.role for p in crate.cut_list} and "handhold" not in {
        p.role for p in crate.cut_list
    }
    assert crate.gross_kg > g  # skids are heavier than runners, so the gross weight was recomputed


@pytest.mark.req("DES-07", "CFG-04")
def test_blocking_threshold_is_strictly_above_foam_only_limit(settings_default):
    """foam_only_max_kg = 15: a 15 kg part is foam-only, 15.01 kg gets blocking."""
    light = design_order(
        order_in_code(("A", 15.0, (100.0, 80.0, 60.0), 1)), settings_default
    ).crates[0]
    heavy = design_order(
        order_in_code(("A", 15.01, (100.0, 80.0, 60.0), 1)), settings_default
    ).crates[0]
    assert not light.placements[0].blocked
    assert not any(p.role == "blocking" for p in light.cut_list)
    assert heavy.placements[0].blocked
    assert any(p.role == "blocking" for p in heavy.cut_list)
    assert any(p.role == "hold_down" for p in heavy.cut_list)


@pytest.mark.req("SPL-01", "ORD-10")
def test_every_instance_placed_once_with_line_numbers(settings_default):
    """Part A on two lines (qty 3 and 2) + part B qty 1: 6 placements, each line's count kept
    whatever the split (M8), numbered 1..n in each crate."""
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 3), ("B", 3.0, (120.0, 90.0, 70.0), 1))
    order = order.model_copy(
        update={
            "lines": [*order.lines, order.lines[0].model_copy(update={"line_no": 3, "quantity": 2})]
        }
    )
    d = design_order(order, settings_default)
    assert [c.crate_no for c in d.crates] == list(range(1, len(d.crates) + 1))
    placed = Counter((p.part_id, p.line_no) for c in d.crates for p in c.placements)
    assert placed == {("A", 1): 3, ("A", 3): 2, ("B", 2): 1}
    for c in d.crates:
        assert [p.instance_no for p in c.placements] == list(range(1, len(c.placements) + 1))
    assert all(len(c.units) == len(c.placements) for c in d.crates)  # one unit per placement


@pytest.mark.req("SPL-01")
def test_line_with_zero_quantity_makes_no_crate(settings_default):
    d = design_order(
        order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 0), ("B", 2.0, (100.0, 80.0, 60.0), 1)),
        settings_default,
    )
    assert [c.contents.split("(")[-1] for c in d.crates] == ["B)"]


@pytest.mark.req("DES-03", "DES-04", "DES-15")
def test_placements_fit_with_wall_clearance_and_no_overlap(settings_default):
    d = design_order(order_in_code(("A", 20.0, (300.0, 200.0, 100.0), 6)), settings_default)
    c = d.crates[0]
    L, W, H = c.interior
    for p in c.placements:
        assert p.x >= 25 and p.y >= 25  # foam_min_wall_mm to the walls
        assert p.x + p.size[0] <= L - 25 + 1e-6 and p.y + p.size[1] <= W - 25 + 1e-6
        assert p.z + p.size[2] <= H - 25 + 1e-6  # and to the lid
        assert p.z == 38  # on the bearers
    for i, a in enumerate(c.placements):
        for b in c.placements[i + 1 :]:
            assert (
                a.x + a.size[0] <= b.x or b.x + b.size[0] <= a.x
                or a.y + a.size[1] <= b.y or b.y + b.size[1] <= a.y
            )  # fmt: skip
    # heavy: blocking gap of 19 mm between neighbours along a row
    xs = sorted({p.x for p in c.placements})
    assert all(
        b - a == pytest.approx(c.placements[0].size[0] + 19)
        for a, b in zip(xs, xs[1:], strict=False)
    )


@pytest.mark.req("DES-05", "DES-15")
# Copy everything from test_designer.py up to line 129, then fix the docstrings

# (I'll use sed/awk to fix this more reliably)
@pytest.mark.req("DES-05", "DES-15")
def test_cube_part_is_lengthened_not_rejected(settings_default):
    """100 mm cube lengthened to avoid standing on end.

    Interior 184x184x197 becomes 202x184x197, outer 302x246x284 (M4: handholds in outer).
    Height 284 > length initially, needs 18 mm lengthening.
    """
    (c,) = design_order(order_in_code(("CUBE-1", 2.0, (100.0,) * 3, 1)), settings_default).crates
    assert c.lengthened_mm == 18.0
    assert c.interior == (202.0, 184.0, 197.0) and c.outer == (302.0, 246.0, 284.0)
    assert c.interior[2] < c.interior[0] and c.outer[2] < c.outer[0]
    assert c.placements[0].x == pytest.approx(34.0)  # wall 25 + extra / 2
    # right end foam: interior 202 - (34 + 134) = 34
    assert pytest.approx(202 - (c.placements[0].x + 134)) == c.placements[0].x


@pytest.mark.req("DES-05", "DES-15")
def test_near_cube_is_lengthened_and_foam_includes_the_extra_length(settings_default):
    """100x100x90 part lengthened to avoid standing on end.

    Interior 192x184x187, outer 292x246x274 (M4: handholds in outer).
    Needs 8 mm lengthening. M5: foam volume is cut volumes (grid volumes + oversize).
    """
    (c,) = design_order(order_in_code(("N", 2.0, (100.0, 100.0, 90.0), 1)), settings_default).crates
    assert c.lengthened_mm == 8.0
    assert c.interior == (192.0, 184.0, 187.0) and c.outer == (292.0, 246.0, 274.0)
    assert c.placements[0].x == pytest.approx(29.0)  # 25 + 8 / 2
    # M5: foam blocks are real (9 blocks with cut oversize); lengthening adds end foam
    assert len(c.foam_blocks) == 9
    assert c.foam_volume_m3 == pytest.approx(0.0048, abs=1e-4)


@pytest.mark.req("DES-05", "DES-15")
def test_crate_that_needs_no_lengthening_has_zero_lengthened_mm(settings_default):
    """100x80x60 mm qty 3: no lengthening needed.

    Interior 332x184x177, outer 432x246x264 (M4: handholds in outer).
    264 < 432: lengthened_mm 0, parts at 25, 119, 213 (pitch 94), DES-15(a) holds.
    """
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 3))
    (c,) = design_order(order, settings_default).crates
    assert c.lengthened_mm == 0.0
    assert c.interior == (332.0, 184.0, 177.0) and c.outer == (432.0, 246.0, 264.0)
    assert [p.x for p in c.placements] == [25.0, 119.0, 213.0]
    assert 332 * 184 * 177 / 1e9 <= c.baseline_volume_m3


@pytest.mark.req("DES-05")
def test_every_crate_is_lower_than_long_inside_and_outside(settings_default):
    """DES-05(b): for parts from tiny to near-cube to long, both heights are below both lengths."""
    for dims in [(100.0, 80.0, 60.0), (100.0,) * 3, (100.0, 100.0, 90.0), (60.0, 60.0, 60.0),
                 (200.0, 150.0, 140.0), (1500.0, 170.0, 170.0)]:  # fmt: skip
        for qty in (1, 2, 3, 6):
            (c,) = design_order(order_in_code(("P", 2.0, dims, qty)), settings_default).crates
            assert c.interior[2] < c.interior[0] and c.outer[2] < c.outer[0], (dims, qty)
            assert c.lengthened_mm >= 0
            assert c.lengthened_mm == 0 or c.lengthened_mm >= 5  # at least one foam increment


@pytest.mark.req("DES-15", "DES-05")
def test_lengthened_crate_stays_within_baseline_when_end_foam_is_not_counted(settings_default):
    """DES-15(a) (Q-18): the length added for DES-05(b) is not counted against the cap.
    M3 may or may not need lengthening depending on candidate chosen. If lengthened,
    pre-lengthening volume ≤ baseline, even if full interior > baseline."""
    (c,) = design_order(order_in_code(SMALL), settings_default).crates
    full_vol = math.prod(c.interior) / 1e9
    if c.lengthened_mm > 0:
        # Pre-lengthening volume should be ≤ baseline
        pre_len_vol = (c.interior[0] - c.lengthened_mm) * c.interior[1] * c.interior[2] / 1e9
        assert pre_len_vol <= c.baseline_volume_m3 * (1 + 1e-6)
        # Full volume may exceed baseline (lengthening is exempt)
        # This is allowed by DES-15(a)
    else:
        # If not lengthened, full volume should be ≤ baseline
        assert full_vol <= c.baseline_volume_m3 * (1 + 1e-6)


@pytest.mark.req("DES-07", "DES-11")
def test_foam_blocks_drive_pack_labour(tmp_path, settings_default):
    """M5: pack labour scales with the real foam block count. Pack labour = (5 min × units +
    2 min × blocks) / 60 × $45/h; setting foam_minutes_per_block to 0 removes (2 × blocks ×
    45 / 60). The cost difference = blocks × $1.50 proves labour is per block, not per unit."""
    no_block_time = settings_with(
        tmp_path, ("foam_minutes_per_block = 2", "foam_minutes_per_block = 0")
    )
    # Test with qty 1 and qty 6 (different block counts: 9 and 10)
    for qty in (1, 6):
        order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), qty))
        (with_time,) = design_order(order, settings_default).crates
        (without,) = design_order(order, no_block_time).crates
        blocks = len(with_time.foam_blocks)
        d_pack = with_time.cost.packaging - without.cost.packaging
        # Labour cost difference = (2 min/block × blocks) / 60 × $45/h = blocks × 1.5
        expected = blocks * 1.5
        assert float(d_pack) == pytest.approx(expected, abs=0.01)
        assert with_time.cost.total - without.cost.total == d_pack  # only packing changes
        # A constant per-unit estimate (e.g. 4 blocks/unit) would give 4×qty×1.5, which
        # would be 6.00 for qty 1 and 36.00 for qty 6. Real blocks give different values.


@pytest.mark.req("DES-06", "DES-15")
def test_placement_order_three_boxes_in_a_two_by_two_grid(tmp_path):
    """3 boxes: bearer 4x4 (89 mm), part 66 x 46 x 6 -> box 100 x 80 x 40.
    M3 places them deterministically. Check instance_no order and z coordinate."""
    cfg = settings_with(tmp_path, ('bearer_item = "2x4"', 'bearer_item = "4x4"'))
    (c,) = design_order(order_in_code(("A", 1.0, (66.0, 46.0, 6.0), 3)), cfg).crates
    # DES-14: deterministic placement order by instance_no
    assert len(c.placements) == 3
    assert [p.instance_no for p in c.placements] == [1, 2, 3]
    # DES-06: all on floor bearers (z = bearer thickness 89 mm)
    assert all(p.z == 89.0 for p in c.placements)
    # DES-04: all have wall clearance
    for p in c.placements:
        assert p.x >= 25.0 and p.y >= 25.0
        assert p.x + p.size[0] <= c.interior[0] - 25.0
        assert p.y + p.size[1] <= c.interior[1] - 25.0
    # M3 chooses cheapest layout, so interior may differ from old grid
    assert c.interior[2] < c.interior[0]  # not on end


@pytest.mark.req("DES-14", "DES-15")
def test_gross_cap_note_says_positive_cap_is_not_enforced_yet(settings_default):
    """Q-19, M8: the max_crate_gross_kg cap is enforced now, so the PROTOTYPE note is gone."""
    d = design_order(order_in_code(SMALL), settings_default)
    assert not any("max_crate_gross_kg" in n for n in d.notes)


@pytest.mark.req("DES-17", "DES-16")
def test_part_over_box_rating_is_rejected(settings_default):
    with pytest.raises(DesignError) as info:
        design_order(order_in_code(("BIG", 31.0, (400.0, 300.0, 200.0), 1)), settings_default)
    assert info.value.rule == "DES-17" and info.value.part_id == "BIG"


@pytest.mark.req("DES-13")
def test_crate_grows_with_the_part(settings_default):
    """A part 10 mm longer gives an interior longer by at least 10 mm (no fixed sizes)."""
    a = design_order(order_in_code(("A", 5.0, (400.0, 200.0, 100.0), 1)), settings_default).crates[
        0
    ]
    b = design_order(order_in_code(("A", 5.0, (410.0, 200.0, 100.0), 1)), settings_default).crates[
        0
    ]
    assert b.interior[0] - a.interior[0] >= 10 - 1e-6


@pytest.mark.req("DES-14", "ORD-10")
def test_deterministic_for_code_built_order(settings_default):
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 7), ("B", 22.0, (500.0, 300.0, 200.0), 2))
    first = design_order(order, settings_default)
    assert all(design_order(order, settings_default) == first for _ in range(5))
    assert first.model_dump_json() == design_order(order, settings_default).model_dump_json()


@pytest.mark.req("DES-15", "DES-05")
def test_all_crates_compact_and_not_on_end_for_varied_orders(settings_default):
    order = order_in_code(
        ("A", 2.0, (100.0, 80.0, 60.0), 5),
        ("B", 18.0, (500.0, 300.0, 150.0), 3),
        ("C", 25.0, (1500.0, 170.0, 170.0), 2),
    )
    for c in design_order(order, settings_default).crates:
        assert math.prod(c.interior) / 1e9 <= c.baseline_volume_m3 * (1 + 1e-6)
        assert c.interior[2] < max(c.interior[:2]) and c.outer[2] < max(c.outer[:2])
        for p in c.placements:
            assert p.size[2] < max(p.size)


@pytest.mark.req("DES-11")
def test_totals_and_notes(settings_default):
    d = design_order(order_in_code(SMALL, ("B", 3.0, (120.0, 90.0, 70.0), 2)), settings_default)
    assert d.total_gross_kg == pytest.approx(sum(c.gross_kg for c in d.crates))
    assert d.total_cost == sum(c.cost.total for c in d.crates)
    assert d.config_hash == settings_default.config_hash
    assert not any("PROTOTYPE" in n for n in d.notes)  # all closed by M8 and M10 (Q-45)


# M8 new functions


@pytest.mark.req("SPL-04")
def test_contents_label():
    """Format crate contents as 'n × Name (ID), ...' sorted by part ID."""
    from crate_designer.design.designer import contents_label

    order = order_in_code(
        ("B-2", 2.0, (100.0, 80.0, 60.0), 2),
        ("A-1", 3.0, (120.0, 90.0, 70.0), 1),
    )
    keys = [("B-2", 1, 1), ("A-1", 2, 1), ("B-2", 1, 2)]
    label = contents_label(keys, order)
    # sorted by part ID: A before B
    assert label == "1 × Part A-1 (A-1), 2 × Part B-2 (B-2)"


@pytest.mark.req("SPL-04", "DES-16")
@pytest.mark.parametrize("scenario", ["normal", "mixed_ids", "over_cap", "over_weight_cap"])
def test_design_crate(scenario, settings_default, tmp_path):
    """Design one crate for any mix of part IDs and order lines."""
    from crate_designer.design.designer import design_crate

    if scenario == "normal":
        # normal case: one part ID, multiple instances
        order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 3))
        keys = [("A", 1, 1), ("A", 1, 2), ("A", 1, 3)]
        crate = design_crate(keys, order, settings_default)
        assert crate.crate_no == 1  # always numbered 1 (finish() changes it)
        assert len(crate.placements) == 3
        assert crate.contents == "3 × Part A (A)"
        # design_crate returns a crate with no restraints yet (finish() adds them)
        assert crate.restraints == []

    elif scenario == "mixed_ids":
        # SPL-04: mix of part IDs and lines in one crate
        order = order_in_code(
            ("A", 1.0, (80.0, 60.0, 40.0), 2),
            ("B", 1.5, (90.0, 70.0, 50.0), 1),
        )
        keys = [("A", 1, 1), ("B", 2, 1), ("A", 1, 2)]
        crate = design_crate(keys, order, settings_default)
        assert len(crate.placements) == 3
        part_ids = {pl.part_id for pl in crate.placements}
        assert part_ids == {"A", "B"}

    elif scenario == "over_cap":
        # DES-16: over max_crate_gross_kg fails naming part and rule
        settings = settings_with(tmp_path, ("max_crate_gross_kg = 0", "max_crate_gross_kg = 5"))
        order = order_in_code(("A", 10.0, (100.0, 80.0, 60.0), 1))
        keys = [("A", 1, 1)]
        with pytest.raises(DesignError) as exc:
            design_crate(keys, order, settings)
        assert exc.value.part_id == "A"
        assert exc.value.rule == "DES-16"
        assert "max_crate_gross_kg" in exc.value.message

    elif scenario == "over_weight_cap":
        # DES-16: layout passes strength but is over weight cap
        settings = settings_with(tmp_path, ("max_crate_gross_kg = 0", "max_crate_gross_kg = 15"))
        order = order_in_code(("A", 8.0, (200.0, 150.0, 100.0), 1))
        keys = [("A", 1, 1)]
        with pytest.raises(DesignError) as exc:
            design_crate(keys, order, settings)
        assert exc.value.rule == "DES-16"


@pytest.mark.req("DES-07")
def test_finish(settings_default):
    """Number a crate and update its restraint table (design_crate already computes them)."""
    from crate_designer.design.designer import design_crate, finish

    order = order_in_code(("A", 5.0, (150.0, 120.0, 80.0), 2))
    keys = [("A", 1, 1), ("A", 1, 2)]
    crate = design_crate(keys, order, settings_default)
    assert crate.crate_no == 1

    finished = finish(crate, 42, settings_default)
    assert finished.crate_no == 42
    assert len(finished.restraints) > 0  # DES-07: every unit has restraints
