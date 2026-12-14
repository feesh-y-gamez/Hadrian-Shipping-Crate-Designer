"""Tests for design/packer.py (DES-05b, DES-15a, DES-04). Expected values are worked by hand."""

from __future__ import annotations

import itertools

import pytest

from crate_designer.design.packer import baseline_volume, best_grid

WALL, BASE_H = 25.0, 38.0
BOX = (134.0, 114.0, 94.0)  # a 100 x 80 x 60 part in its box


@pytest.mark.req("DES-15")
def test_baseline_volume_single_box_by_hand():
    """Lowest height 94. Row of 1:
    (114+50) x (134+50) x (38+94+25) = 164*184*157 (both turns equal)."""
    assert baseline_volume(1, BOX, WALL, 0.0, BASE_H) == 164 * 184 * 157


@pytest.mark.req("DES-15")
def test_baseline_volume_takes_the_smaller_of_two_row_turns():
    """n=2 side by side: lengthwise (b=114 along the row) vs (c=134 along the row)."""
    row_b = (2 * 114 + 50) * (134 + 50) * 157  # 278 x 184 x 157
    row_c = (2 * 134 + 50) * (114 + 50) * 157  # 318 x 164 x 157
    assert baseline_volume(2, BOX, WALL, 0.0, BASE_H) == min(row_b, row_c) == row_b


@pytest.mark.req("DES-15", "DES-07")
def test_baseline_includes_blocking_gap_between_boxes():
    """gap 19 adds (n-1)*19 along the row."""
    expected = (3 * 114 + 2 * 19 + 50) * (134 + 50) * 157
    assert baseline_volume(3, BOX, WALL, 19.0, BASE_H) == pytest.approx(expected)


@pytest.mark.req("DES-15", "DES-04")
def test_single_box_picks_smallest_surface_and_stays_within_baseline():
    """Candidates (unit z, interior): z=94 -> 184x164x157 surface 169,624; z=114 (134x94x114)
    -> 184x144x177 surface 169,104, volume 4,689,792
    <= baseline 4,737,632. The smaller surface wins."""
    g = best_grid(1, BOX, WALL, 0.0, BASE_H)
    assert (g.nx, g.ny) == (1, 1)
    assert g.unit == (134.0, 94.0, 114.0)
    assert g.interior == (184.0, 144.0, 177.0)
    assert g.baseline_volume_mm3 == 4_737_632
    assert g.volume_mm3 == 4_689_792 <= g.baseline_volume_mm3


@pytest.mark.req("DES-15")
def test_four_cubes_go_two_by_two():
    """Cube 100: 2x2 interior (250,250,163) surface 288,000
    beats a row of 4 (450,150,163) 330,600."""
    g = best_grid(4, (100.0, 100.0, 100.0), WALL, 0.0, BASE_H)
    assert (g.nx, g.ny) == (2, 2)
    assert g.interior == (250.0, 250.0, 163.0)
    assert g.unit == (100.0, 100.0, 100.0)


@pytest.mark.req("DES-15", "DES-07")
def test_gap_is_added_between_boxes_but_not_at_walls():
    """Two cubes with gap 19 in a row: 2*100 + 19 + 2*25 = 269 long, 150 wide."""
    g = best_grid(2, (100.0, 100.0, 100.0), WALL, 19.0, BASE_H)
    assert (g.nx, g.ny) == (2, 1)
    assert g.interior == (269.0, 150.0, 163.0)
    assert g.gap == 19.0


@pytest.mark.req("DES-15")
def test_crate_long_axis_is_x_and_no_whole_empty_row():
    for n in range(1, 10):  # n=1 cube is on end (lengthened by the designer, Q-18)
        g = best_grid(n, (100.0, 100.0, 100.0), WALL, 0.0, BASE_H)
        assert g.interior[0] >= g.interior[1]
        assert (g.ny - 1) * g.nx < n <= g.nx * g.ny


@pytest.mark.req("DES-15")
def test_chosen_layout_never_larger_than_independent_baseline():
    """Brute-force the DES-15(a) baseline independently for several part shapes and counts."""
    shapes = [
        (134.0, 114.0, 94.0),
        (400.0, 150.0, 90.0),
        (1600.0, 240.0, 240.0),
        (60.0, 60.0, 200.0),
    ]
    for outer, n, gap in itertools.product(shapes, (1, 2, 3, 5, 8), (0.0, 19.0)):
        a, b, c = sorted(outer)
        rows = []
        for ux, uy in ((b, c), (c, b)):
            rows.append((n * ux + (n - 1) * gap + 50) * (uy + 50) * (BASE_H + a + 25))
        g = best_grid(n, outer, WALL, gap, BASE_H)
        assert g.volume_mm3 <= min(rows) * (1 + 1e-6), (outer, n, gap)


@pytest.mark.req("DES-05")
def test_layout_uses_only_allowed_orientations():
    for outer in [(300.0, 200.0, 100.0), (1564.0, 206.0, 206.0), (50.0, 50.0, 400.0)]:
        g = best_grid(2, outer, WALL, 0.0, BASE_H)
        assert sorted(g.unit) == sorted(outer)
        assert g.unit[2] < max(outer)


@pytest.mark.req("DES-05")
def test_long_shaft_lies_flat():
    """A 1564 x 206 x 206 box can only lie with 1564 horizontal."""
    g = best_grid(1, (1564.0, 206.0, 206.0), WALL, 0.0, BASE_H)
    assert g.unit[2] == 206.0 and max(g.unit[:2]) == 1564.0
    assert g.interior == (1614.0, 256.0, 38 + 206 + 25)


@pytest.mark.req("DES-05")
def test_crate_height_equal_to_length_is_returned_not_rejected_boundary():
    """Cube 100, wall 25: interior is 150 x 150 x (base_h + 125).
    base_h 24 -> height 149 < 150, not on end; base_h 25 -> height 150 == length: on end, but
    best_grid returns it (Q-18: the designer lengthens it) instead of raising DesignError."""
    cube = (100.0, 100.0, 100.0)
    assert best_grid(1, cube, WALL, 0.0, 24.0).interior == (150.0, 150.0, 149.0)
    assert best_grid(1, cube, WALL, 0.0, 25.0, part_id="CUBE").interior == (150.0, 150.0, 150.0)


@pytest.mark.req("DES-05", "DES-15")
def test_packer_prefers_a_not_on_end_candidate_within_the_baseline():
    """Box 300 x 200 x 100, one box, base_h 150, wall 25. Candidates within the baseline
    (lowest height 100: 350 x 250 x 275 = 24,062,500 mm3):
      unit 300 x 100 x 200 -> interior 350 x 150 x 375, surface 480,000, ON END (375 >= 350)
      unit 300 x 200 x 100 -> interior 350 x 250 x 275, surface 505,000, not on end.
    The on-end one has the smaller surface and would win by surface alone; the sort key puts
    not-on-end first, so the larger, not-on-end one is chosen."""
    g = best_grid(1, (300.0, 200.0, 100.0), WALL, 0.0, 150.0)
    assert g.unit == (300.0, 200.0, 100.0)
    assert g.interior == (350.0, 250.0, 275.0)
    assert g.interior[2] < g.interior[0]
    assert g.volume_mm3 <= g.baseline_volume_mm3


@pytest.mark.req("DES-05")
def test_grid_is_deterministic():
    args = (5, (134.0, 114.0, 94.0), WALL, 19.0, BASE_H)
    assert best_grid(*args) == best_grid(*args)
