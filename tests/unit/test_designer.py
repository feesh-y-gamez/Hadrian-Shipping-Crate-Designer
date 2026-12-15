"""Tests for design/designer.py (SPL-01, DES-05/07/08/09/11/14/15/17, DES-13, ORD-10)."""

from __future__ import annotations

import math

import pytest

from crate_designer.design.designer import design_order
from crate_designer.errors import DesignError
from tests.unit.helpers import order_in_code, settings_with

SMALL = ("T-1", 2.0, (100.0, 80.0, 60.0), 1)


@pytest.mark.req("DES-11", "DES-09", "DES-17", "DES-15", "DES-05")
def test_single_light_part_end_to_end_by_hand(settings_default):
    """100 x 80 x 60 mm, 2 kg, qty 1. Box 134 x 114 x 94 ->
    unit 134 x 94 x 114, best-fit interior 184 x 144 x 177 (see test_packer); outer would be
    246 x 206 x 264 (see test_structure): 264 > 246, on end (Q-18, log #53).
    Lengthening: shortfall 264 - 246 = 18, + foam_cut_increment 5 = 23 mm.
    Interior 207 x 144 x 177, outer 269 x 206 x 264 (264 < 269 ok), x shift 11.5 -> x = 36.5.
    foam = interior 207*144*177 = 5,276,016 - unit 1,435,944 - bearers 2 x (207 x 89 x 38)
    = 1,400,148 -> 2,439,924 mm3 -> 0.0024 m3 (4 decimals; the extra length is foam)
    fasteners = 0.15 x 2 x (.269*.206 + .269*.264 + .206*.264) kg
    lumber = sum of the cut list (hand-listed below, new lengths) x density."""
    (c,) = design_order(order_in_code(SMALL), settings_default).crates
    assert c.interior == (207.0, 144.0, 177.0) and c.outer == (269, 206, 264)
    assert c.lengthened_mm == 23.0
    assert c.placements[0].x == 36.5 and c.placements[0].y == 25 and c.placements[0].z == 38
    assert c.foam_volume_m3 == pytest.approx(0.0024, abs=1e-9)
    assert c.foam_blocks_est == 4 * 1 + 6
    pine = 450e-9  # kg per mm3 of the three board items; plywood 550e-9
    lumber = (
        pine * (269 * 89 * 38 * 2 + 207 * 89 * 38 * 2)  # runners, bearers
        + 550e-9 * (269 * 206 * 18 + 231 * 177 * 12 * 2 + 144 * 177 * 12 * 2 + 269 * 206 * 12)
        + pine * 89 * 19 * (231 * 4 + 50 * 4 + 144 * 4 + 50 * 4 + 144 * 2 + 269 * 2 + 50 * 2)
    )  # cleats and handholds are 1x4: 19 x 89
    fasteners = 0.15 * 2 * (0.269 * 0.206 + 0.269 * 0.264 + 0.206 * 0.264)
    foam_kg = (5_276_016 - 1_435_944 - 1_400_148) / 1e9 * 35
    gross = 2.0 + 0.063802 + foam_kg + lumber + fasteners
    assert c.gross_kg == pytest.approx(gross, abs=0.02)
    assert c.fastener_mass_kg == pytest.approx(fasteners, abs=0.005)
    assert c.parts_mass_kg == 2.0
    assert c.lift.kind == "handholds" and c.lift.details.startswith("Two-person")
    assert c.gross_kg <= 23
    assert c.cost is not None and c.cost.total > 0
    assert c.contents == "1 × Part T-1 (T-1)"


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
    """Part A on two lines (qty 3 and 2) + part B qty 1: 6 placements, crates sorted by part ID."""
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 3), ("B", 3.0, (120.0, 90.0, 70.0), 1))
    order = order.model_copy(
        update={
            "lines": [*order.lines, order.lines[0].model_copy(update={"line_no": 3, "quantity": 2})]
        }
    )
    d = design_order(order, settings_default)
    assert [c.crate_no for c in d.crates] == [1, 2]
    a, b = d.crates
    assert "A" in a.contents and a.contents.startswith("5 ×") and b.contents.startswith("1 ×")
    assert [p.instance_no for p in a.placements] == [1, 2, 3, 4, 5]
    assert [p.line_no for p in a.placements] == [1, 1, 1, 3, 3]
    assert all(p.part_id == "A" for p in a.placements) and len(b.placements) == 1
    assert len(a.units) == 5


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
def test_cube_part_is_lengthened_not_rejected(settings_default):
    """100 mm cube, 2 kg, qty 1 (was rejected with DES-05 before Q-18). Box 134 cube, unit
    134^3, interior 184 x 184 x (38 + 134 + 25 = 197), outer = interior + (62, 62, 87) =
    246 x 246 x 284: height 284 > length 246.
    shortfall max(284 - 246, 197 - 184) = 38, + 5 = 43 mm -> interior 227, outer 289 > 284.
    Both outer and interior are now longer than high. Parts are centred: x = 25 + 43/2 = 46.5."""
    (c,) = design_order(order_in_code(("CUBE-1", 2.0, (100.0,) * 3, 1)), settings_default).crates
    assert c.lengthened_mm == 43.0
    assert c.interior == (227.0, 184.0, 197.0) and c.outer == (289.0, 246.0, 284.0)
    assert c.interior[2] < c.interior[0] and c.outer[2] < c.outer[0]
    assert c.placements[0].x == 46.5  # wall 25 + extra / 2 (equal foam at both ends)
    # right end: interior 227 - (46.5 + 134) = 46.5 -> the same foam as the left end
    assert 227 - (c.placements[0].x + 134) == c.placements[0].x


@pytest.mark.req("DES-05", "DES-15")
def test_near_cube_is_lengthened_and_foam_includes_the_extra_length(settings_default):
    """100 x 100 x 90 part -> box 134 x 134 x 124; only 134 x 134 x 124 lies (a side of 134
    up is not allowed). Interior 184 x 184 x 187, outer 246 x 246 x 274: shortfall
    max(274 - 246, 187 - 184) = 28 + 5 = 33 mm -> interior 217, outer 279 > 274.
    foam = 217*184*187 = 7,466,536 - unit 134*134*124 = 2,226,544 - bearers 2 x (217*89*38)
    = 1,467,788 -> 3,772,204 mm3 = 0.0038 m3. Without the extra length it would be 0.0029."""
    (c,) = design_order(order_in_code(("N", 2.0, (100.0, 100.0, 90.0), 1)), settings_default).crates
    assert c.lengthened_mm == 33.0
    assert c.interior == (217.0, 184.0, 187.0) and c.outer == (279.0, 246.0, 274.0)
    assert c.placements[0].x == 41.5  # 25 + 33 / 2
    assert c.foam_volume_m3 == pytest.approx(0.0038, abs=1e-9)


@pytest.mark.req("DES-05", "DES-15", "DES-07")
def test_heavy_crate_lengthening_centres_parts_and_foam_excludes_blocking(settings_default):
    """20 kg (> foam_only_max_kg 15), 300 x 200 x 100, qty 2: box 334 x 234 x 134, unit
    334 x 134 x 234, blocking gap 19, 1 x 2 grid. Interior before lengthening
    384 x 337 x 297; outer length 446 < height 486 (forklift skids) -> shortfall 40 + 5 = 45.
    Interior 429 x 337 x 297, outer 491 x 399 x 486. Parts centred: x = 25 + 22.5 = 47.5.
    DES-15(a) holds for the un-lengthened size: 384*337*297 = 38,434,176 <= baseline
    40,622,976 mm3.
    Foam by hand (gap A, DES-07): interior 429*337*297 = 42,938,181
      - 2 units 2 x 334*134*234 = 20,945,808
      - 4 bearers 4 x (429*89*38) = 5,803,512
      - blocking 3 x (372*89*19) + 4 x (134*89*19) = 1,887,156 + 906,376 = 2,793,532
      = 13,395,329 mm3 = 0.0134 m3 (without subtracting the blocking: 0.0162)."""
    order = order_in_code(("H", 20.0, (300.0, 200.0, 100.0), 2))
    (c,) = design_order(order, settings_default).crates
    assert c.lengthened_mm == 45.0
    assert c.interior == (429.0, 337.0, 297.0) and c.outer == (491.0, 399.0, 486.0)
    assert [(p.x, p.y) for p in c.placements] == [(47.5, 25.0), (47.5, 178.0)]
    assert (c.interior[0] - c.lengthened_mm) * 337 * 297 == 38_434_176
    assert 38_434_176 / 1e9 <= c.baseline_volume_m3 == pytest.approx(0.040622976)
    blocking = [p for p in c.cut_list if p.role == "blocking"]
    assert sum(p.qty * p.length_mm * 89 * 19 for p in blocking) == 2_793_532  # hand-listed above
    assert c.foam_volume_m3 == pytest.approx(13_395_329 / 1e9, abs=6e-5)  # 4-decimal rounding
    assert c.foam_volume_m3 < 0.015  # not 0.0162: blocking volume is taken out


@pytest.mark.req("DES-05", "DES-15")
def test_crate_that_needs_no_lengthening_has_zero_lengthened_mm(settings_default):
    """100 x 80 x 60 mm, qty 3: row of 3 boxes 94 x 134 x 114 -> interior 332 x 184 x 177,
    outer 394 x 246 x 264 (264 < 394). Nothing to add: lengthened_mm 0, parts at the wall
    clearance 25, 119, 213 (pitch 94), and DES-15(a) holds for the full interior."""
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 3))
    (c,) = design_order(order, settings_default).crates
    assert c.lengthened_mm == 0.0
    assert c.interior == (332.0, 184.0, 177.0) and c.outer == (394.0, 246.0, 264.0)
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
    Single 100 x 80 x 60 part: 207 - 23 = 184 -> 184*144*177 = 4,689,792 <= 4,737,632 mm3,
    although the lengthened interior 207*144*177 = 5,276,016 is above the baseline."""
    (c,) = design_order(order_in_code(SMALL), settings_default).crates
    full = math.prod(c.interior)
    assert full == 5_276_016 and full / 1e9 > c.baseline_volume_m3
    assert (c.interior[0] - c.lengthened_mm) * c.interior[1] * c.interior[2] == 4_689_792
    assert 4_689_792 / 1e9 <= c.baseline_volume_m3 == pytest.approx(0.004737632)


@pytest.mark.req("DES-07", "DES-11")
def test_foam_blocks_estimate_scales_with_quantity_and_drives_pack_labour(
    tmp_path, settings_default
):
    """foam_blocks_est = 4 per box x n + 6 per crate: qty 3 -> 18 (qty 1 -> 10). Pack labour =
    (5 min x boxes + 2 min x blocks) / 60 x $45/h; setting foam_minutes_per_block to 0 removes
    2 x blocks x 45 / 60: qty 3 -> 2 x 18 x 0.75 = $27.00, qty 1 -> 2 x 10 x 0.75 = $15.00.
    A constant 'per unit' count (10 blocks) would give $15.00 for qty 3 and fail this."""
    no_block_time = settings_with(
        tmp_path, ("foam_minutes_per_block = 2", "foam_minutes_per_block = 0")
    )
    for qty, blocks, extra_cost in ((1, 10, 15), (3, 18, 27)):
        order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), qty))
        (with_time,) = design_order(order, settings_default).crates
        (without,) = design_order(order, no_block_time).crates
        assert with_time.foam_blocks_est == blocks == 4 * qty + 6
        d_pack = with_time.cost.packaging - without.cost.packaging
        assert float(d_pack) == pytest.approx(extra_cost)
        assert with_time.cost.total - without.cost.total == d_pack  # only the packing line moves


@pytest.mark.req("DES-06", "DES-15")
def test_placement_order_three_boxes_in_a_two_by_two_grid(tmp_path):
    """Needs a 2 x 2 grid for 3 boxes: bearer 4x4 (89 mm), part 66 x 46 x 6 -> box 100 x 80 x 40,
    unit 100 x 40 x 80, interior 250 x 130 x 194 (25 + 100 + 100 + 25, 25 + 40 + 40 + 25).
    Instances fill cells row by row: 1 -> (col 0, row 0) = (25, 25), 2 -> (1, 0) = (125, 25),
    3 -> (0, 1) = (25, 65). Pitch x = 100, pitch y = 40; z = bearer 89."""
    cfg = settings_with(tmp_path, ('bearer_item = "2x4"', 'bearer_item = "4x4"'))
    (c,) = design_order(order_in_code(("A", 1.0, (66.0, 46.0, 6.0), 3)), cfg).crates
    assert c.interior == (250.0, 130.0, 194.0) and c.lengthened_mm == 0.0
    assert [(p.instance_no, p.x, p.y, p.z) for p in c.placements] == [
        (1, 25.0, 25.0, 89.0),
        (2, 125.0, 25.0, 89.0),
        (3, 25.0, 65.0, 89.0),
    ]


@pytest.mark.req("DES-14", "DES-15")
def test_gross_cap_note_says_positive_cap_is_not_enforced_yet(settings_default):
    """Q-19: the PROTOTYPE notes say max_crate_gross_kg is not enforced until M8."""
    d = design_order(order_in_code(SMALL), settings_default)
    assert any("max_crate_gross_kg" in n and "M8" in n for n in d.notes)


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
    assert any("PROTOTYPE" in n for n in d.notes)
