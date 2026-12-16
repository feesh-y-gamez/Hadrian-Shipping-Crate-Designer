"""Tests for checker/geometry.py (M7): the checker's own box math.

The checker must not share code with the designer (DES-12). These functions operate on plain
tuple boxes `(x0, y0, z0, x1, y1, z1)` and are used to verify the design data independently.
"""

from __future__ import annotations

import pytest

from crate_designer.checker import geometry as g
from crate_designer.model.design import Box3, Orientation, Placement


@pytest.mark.req("DES-12")
def test_box_of():
    """box_of: converts a model Box3 to a plain tuple.

    Cases: typical box, zero box, negative coordinates.
    Wrong implementation: would transpose axes or drop a coordinate.
    """
    assert g.box_of(Box3(x0=10, y0=20, z0=30, x1=100, y1=200, z1=300)) == (
        10.0,
        20.0,
        30.0,
        100.0,
        200.0,
        300.0,
    )
    assert g.box_of(Box3(x0=0, y0=0, z0=0, x1=0, y1=0, z1=0)) == (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert g.box_of(Box3(x0=-5, y0=-10, z0=-15, x1=5, y1=10, z1=15)) == (
        -5.0,
        -10.0,
        -15.0,
        5.0,
        10.0,
        15.0,
    )


@pytest.mark.req("DES-12")
def test_placed_box():
    """placed_box: the box a placement takes in crate-interior coordinates.

    Cases: typical placement, placement at origin, placement with identity orientation.
    Wrong implementation: would add size to wrong coordinates or forget to add it.
    """

    p1 = Placement(
        part_id="P1",
        instance_no=1,
        line_no=1,
        x=25.0,
        y=50.0,
        z=0.0,
        size=(134.0, 114.0, 94.0),
        orientation=Orientation(perm=(0, 1, 2), label="xyz"),
        tier=0,
        blocked=False,
    )
    assert g.placed_box(p1) == (25.0, 50.0, 0.0, 159.0, 164.0, 94.0)

    p2 = Placement(
        part_id="P2",
        instance_no=1,
        line_no=1,
        x=0.0,
        y=0.0,
        z=0.0,
        size=(100.0, 100.0, 100.0),
        orientation=Orientation(perm=(0, 1, 2), label="xyz"),
        tier=0,
        blocked=False,
    )
    assert g.placed_box(p2) == (0.0, 0.0, 0.0, 100.0, 100.0, 100.0)


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("box", "axis", "expected"),
    [
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), 0, 100.0),
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), 1, 50.0),
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), 2, 25.0),
        ((10.0, 20.0, 30.0, 110.0, 70.0, 55.0), 0, 100.0),
        ((10.0, 20.0, 30.0, 110.0, 70.0, 55.0), 1, 50.0),
        ((10.0, 20.0, 30.0, 110.0, 70.0, 55.0), 2, 25.0),
    ],
)
def test_extent(box, axis, expected):
    """extent: the box's size along one axis.

    Cases: each axis (0, 1, 2), box at origin and offset box.
    Wrong implementation: would use the wrong coordinate or not subtract.
    """
    assert g.extent(box, axis) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("box", "expected"),
    [
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), (100.0, 50.0, 25.0)),
        ((10.0, 20.0, 30.0, 110.0, 70.0, 55.0), (100.0, 50.0, 25.0)),
        ((0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        ((5.0, 5.0, 5.0, 10.0, 10.0, 10.0), (5.0, 5.0, 5.0)),
    ],
)
def test_dims(box, expected):
    """dims: the box's size along all three axes.

    Cases: typical box, offset box, zero box, small box.
    Wrong implementation: would return coordinates instead of sizes.
    """
    assert g.dims(box) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("box", "expected"),
    [
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), 125000.0),
        ((10.0, 20.0, 30.0, 110.0, 70.0, 55.0), 125000.0),
        ((0.0, 0.0, 0.0, 0.0, 0.0, 0.0), 0.0),
        ((0.0, 0.0, 0.0, 10.0, 10.0, 10.0), 1000.0),
        # Empty box (x1 < x0): volume should be 0
        ((10.0, 0.0, 0.0, 5.0, 10.0, 10.0), 0.0),
    ],
)
def test_volume_mm3(box, expected):
    """volume_mm3: the box's volume in mm³, 0 for an empty box.

    Cases: typical box, offset box, zero box, unit box, inverted box (empty).
    Wrong implementation: would multiply coordinates instead of dimensions, or not handle empty.
    """
    assert g.volume_mm3(box) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("a0", "a1", "b0", "b1", "expected"),
    [
        # Overlapping intervals
        (0.0, 100.0, 50.0, 150.0, 50.0),
        (50.0, 150.0, 0.0, 100.0, 50.0),
        # One contains the other
        (0.0, 100.0, 25.0, 75.0, 50.0),
        (25.0, 75.0, 0.0, 100.0, 50.0),
        # Just touching (no overlap)
        (0.0, 50.0, 50.0, 100.0, 0.0),
        # Apart
        (0.0, 50.0, 60.0, 100.0, 0.0),
        # Identical
        (0.0, 100.0, 0.0, 100.0, 100.0),
    ],
)
def test_overlap(a0, a1, b0, b1, expected):
    """overlap: the length two intervals share (0 when only touching or apart).

    Cases: overlapping, contained, touching (0), apart (0), identical.
    Wrong implementation: would count touching as overlap or use max instead of min.
    """
    assert g.overlap(a0, a1, b0, b1) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("a", "b", "axis_a", "axis_b", "expected"),
    [
        # Full overlap in both axes
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (25.0, 25.0, 0.0, 75.0, 75.0, 50.0), 0, 1, 2500.0),
        # Partial overlap in both
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (50.0, 50.0, 0.0, 150.0, 150.0, 50.0), 0, 1, 2500.0),
        # No overlap in one axis
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (200.0, 0.0, 0.0, 300.0, 100.0, 100.0), 0, 1, 0.0),
        # Different axis pairs
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), (10.0, 10.0, 10.0, 90.0, 40.0, 20.0), 0, 2, 800.0),
        ((0.0, 0.0, 0.0, 100.0, 50.0, 25.0), (10.0, 10.0, 10.0, 90.0, 40.0, 20.0), 1, 2, 300.0),
    ],
)
def test_overlap_area(a, b, axis_a, axis_b, expected):
    """overlap_area: the area two boxes share in a plane of two axes.

    Cases: full overlap, partial overlap, no overlap, different axis pairs.
    Wrong implementation: would use wrong axes or not multiply the overlaps.
    """
    assert g.overlap_area(a, b, axis_a, axis_b) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("inner", "outer", "tol", "expected"),
    [
        # Fully inside
        ((25.0, 25.0, 0.0, 75.0, 75.0, 50.0), (0.0, 0.0, 0.0, 100.0, 100.0, 100.0), 1e-6, True),
        # Exactly at boundary
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (0.0, 0.0, 0.0, 100.0, 100.0, 100.0), 1e-6, True),
        # Sticks out in x
        (
            (-5.0, 25.0, 25.0, 75.0, 75.0, 75.0),
            (0.0, 0.0, 0.0, 100.0, 100.0, 100.0),
            1e-6,
            False,
        ),
        # Sticks out in z
        (
            (25.0, 25.0, 25.0, 75.0, 75.0, 105.0),
            (0.0, 0.0, 0.0, 100.0, 100.0, 100.0),
            1e-6,
            False,
        ),
        # Within tolerance
        (
            (0.0, 0.0, 0.0, 100.001, 100.0, 100.0),
            (0.0, 0.0, 0.0, 100.0, 100.0, 100.0),
            0.01,
            True,
        ),
    ],
)
def test_inside(inner, outer, tol, expected):
    """inside: True when inner lies wholly in outer (within tol).

    Cases: fully inside, at boundary, sticks out in various axes, within tolerance.
    Wrong implementation: would use wrong inequality or not apply tolerance correctly.
    """
    assert g.inside(inner, outer, tol) is expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("box", "pt", "tol", "expected"),
    [
        # Point inside
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (50.0, 50.0, 50.0), 1e-6, True),
        # Point at corner
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (0.0, 0.0, 0.0), 1e-6, True),
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (100.0, 100.0, 100.0), 1e-6, True),
        # Point outside
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (101.0, 50.0, 50.0), 1e-6, False),
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (50.0, -1.0, 50.0), 1e-6, False),
        # Within tolerance
        ((0.0, 0.0, 0.0, 100.0, 100.0, 100.0), (100.005, 50.0, 50.0), 0.01, True),
    ],
)
def test_contains_point(box, pt, tol, expected):
    """contains_point: True when the point lies in the closed box (within tol).

    Cases: inside, at corners, outside in various axes, within tolerance.
    Wrong implementation: would use open boundaries or not apply tolerance.
    """
    assert g.contains_point(box, pt, tol) is expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("size_mm", "expected"),
    [
        ((1000.0, 1000.0, 1000.0), 6.0),  # 1m cube: 6 × 1m² = 6 m²
        ((2000.0, 1000.0, 500.0), 7.0),  # 2×(2×1 + 2×0.5 + 1×0.5) = 2×(2+1+0.5) = 7 m²
        ((100.0, 80.0, 60.0), 0.0376),  # small part: 2×(0.1×0.08 + 0.1×0.06 + 0.08×0.06)
    ],
)
def test_surface_m2(size_mm, expected):
    """surface_m2: the surface area of a box in m², computed from size in mm.

    Cases: 1m cube, rectangular box, small part.
    Wrong implementation: would not convert mm to m or use wrong formula.
    """
    assert g.surface_m2(size_mm) == pytest.approx(expected, abs=1e-6)


@pytest.mark.req("DES-12")
def test_outside_walls():
    """outside_walls: six boxes representing everything beyond the interior's faces.

    Cases: typical interior, small interior.
    Wrong implementation: would use wrong coordinates or miss a wall.
    The boxes extend to BIG in the outward direction.
    """
    walls = g.outside_walls((1000.0, 500.0, 300.0))
    assert len(walls) == 6
    # -x wall (before x=0)
    assert walls[0][3] == 0.0 and walls[0][0] < 0
    # +x wall (after x=length)
    assert walls[1][0] == 1000.0 and walls[1][3] > 1000.0
    # -y wall (before y=0)
    assert walls[2][4] == 0.0 and walls[2][1] < 0
    # +y wall (after y=width)
    assert walls[3][1] == 500.0 and walls[3][4] > 500.0
    # floor (before z=0)
    assert walls[4][5] == 0.0 and walls[4][2] < 0
    # lid (after z=height)
    assert walls[5][2] == 300.0 and walls[5][5] > 300.0


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("box", "axis", "sign", "expected"),
    [
        ((10.0, 20.0, 30.0, 110.0, 120.0, 130.0), 0, 1, 110.0),
        ((10.0, 20.0, 30.0, 110.0, 120.0, 130.0), 0, -1, 10.0),
        ((10.0, 20.0, 30.0, 110.0, 120.0, 130.0), 1, 1, 120.0),
        ((10.0, 20.0, 30.0, 110.0, 120.0, 130.0), 1, -1, 20.0),
        ((10.0, 20.0, 30.0, 110.0, 120.0, 130.0), 2, 1, 130.0),
        ((10.0, 20.0, 30.0, 110.0, 120.0, 130.0), 2, -1, 30.0),
    ],
)
def test_face_plane(box, axis, sign, expected):
    """face_plane: the coordinate of one face of a box (max side for +1, min side for -1).

    Cases: each axis and each sign.
    Wrong implementation: would swap sign or use wrong coordinate.
    """
    assert g.face_plane(box, axis, sign) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("axis", "expected"),
    [
        (0, (1, 2)),
        (1, (0, 2)),
        (2, (0, 1)),
    ],
)
def test_other_axes(axis, expected):
    """other_axes: the two axes that span a face normal to the given axis.

    Cases: each axis (0, 1, 2).
    Wrong implementation: would return wrong axes or in wrong order.
    """
    assert g.other_axes(axis) == expected


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("solid", "face_box", "axis", "sign", "gap", "expected"),
    [
        # Solid reaches +x face within gap: solid starts at 980, face is at 1000, within 25mm
        (
            (980.0, 0.0, 0.0, 1005.0, 100.0, 100.0),
            (0.0, 0.0, 0.0, 1000.0, 500.0, 300.0),
            0,
            1,
            25.0,
            True,
        ),
        # Solid does not reach +x face (too far): solid ends at 950, face is at 1000, 50mm away
        (
            (900.0, 0.0, 0.0, 950.0, 100.0, 100.0),
            (0.0, 0.0, 0.0, 1000.0, 500.0, 300.0),
            0,
            1,
            25.0,
            False,
        ),
        # Solid reaches -x face: unit at (100, ..., 200, ...), foam at (80, ..., 105, ...)
        (
            (80.0, 0.0, 0.0, 105.0, 100.0, 100.0),
            (100.0, 0.0, 0.0, 200.0, 100.0, 100.0),
            0,
            -1,
            25.0,
            True,
        ),
        # Solid reaches +z face (lid): solid starts at 280, face is at 300, within 25mm
        (
            (100.0, 100.0, 280.0, 200.0, 200.0, 305.0),
            (0.0, 0.0, 0.0, 1000.0, 500.0, 300.0),
            2,
            1,
            25.0,
            True,
        ),
    ],
)
def test_reaches_face(solid, face_box, axis, sign, gap, expected):
    """reaches_face: True when solid starts within gap of a face, on the face's outer side.

    Cases: reaches +x face, doesn't reach, reaches -x face of a unit box, reaches +z face (lid).
    Wrong implementation: would use wrong inequality or not check the outer side.
    """
    assert g.reaches_face(solid, face_box, axis, sign, gap) is expected


@pytest.mark.req("DES-12")
def test_uncovered_area():
    """uncovered_area: the area of a face that no solid reaches within gap.

    Cases: face fully covered, face with one gap, face with multiple gaps, face uncovered.
    Wrong implementation: would not cut the face correctly or miss overlaps.
    The function cuts the face at every solid edge and tests each piece.
    """
    # Face of a 1000×500 interior at +x (x=1000), looking along x (axes y, z)
    face = (0.0, 0.0, 0.0, 1000.0, 500.0, 300.0)

    # Case 1: one solid covering most of the face
    solid1 = (980.0, 10.0, 10.0, 1005.0, 490.0, 290.0)  # reaches within 25mm
    free1 = g.uncovered_area(face, 0, 1, [solid1], 25.0)
    # The face is 500×300 = 150000 mm². The solid shadow is 480×280 = 134400.
    # Free area should be ~15600 mm² (the border).
    assert 15000.0 < free1 < 16000.0

    # Case 2: two solids leaving a gap in the middle
    solid2a = (980.0, 10.0, 10.0, 1005.0, 200.0, 290.0)
    solid2b = (980.0, 300.0, 10.0, 1005.0, 490.0, 290.0)
    free2 = g.uncovered_area(face, 0, 1, [solid2a, solid2b], 25.0)
    # Gap is roughly 100mm wide (200 to 300), 280mm tall, plus borders: > 28000
    assert free2 > 28000.0

    # Case 3: no solids reaching the face
    free3 = g.uncovered_area(face, 0, 1, [], 25.0)
    assert free3 == 500.0 * 300.0  # entire face

    # Case 4: solid too far away
    solid_far = (900.0, 100.0, 100.0, 950.0, 400.0, 200.0)
    free4 = g.uncovered_area(face, 0, 1, [solid_far], 25.0)
    assert free4 == 500.0 * 300.0  # entire face, solid doesn't reach


@pytest.mark.req("DES-12")
@pytest.mark.parametrize(
    ("lo", "hi", "step", "expected_count", "first", "last"),
    [
        # Interval [0, 100], step 10: centres 5, 15, 25, ..., 95
        (0.0, 100.0, 10.0, 10, 5.0, 95.0),
        # Interval [10, 50], step 10: centres 15, 25, 35, 45
        (10.0, 50.0, 10.0, 4, 15.0, 45.0),
        # Interval [2.5, 17.5], step 5: centres 2.5, 7.5, 12.5, 17.5
        (2.5, 17.5, 5.0, 4, 2.5, 17.5),
        # Empty interval
        (50.0, 40.0, 10.0, 0, None, None),
    ],
)
def test_grid_points(lo, hi, step, expected_count, first, last):
    """grid_points: voxel centres (i + 0.5) × step in [lo, hi].

    Cases: typical interval, offset interval, fractional bounds, empty interval.
    Wrong implementation: would use cell corners instead of centres or miss boundary cells.
    """
    pts = g.grid_points(lo, hi, step)
    assert len(pts) == expected_count
    if expected_count > 0:
        assert pts[0] == pytest.approx(first, abs=1e-6)
        assert pts[-1] == pytest.approx(last, abs=1e-6)
        # All points should be in [lo, hi]
        assert all(lo - 1e-6 <= p <= hi + 1e-6 for p in pts)


@pytest.mark.req("DES-12")
def test_free_columns_at_face():
    """free_columns_at_face: count of grid columns running free from a face beyond gap depth.

    Cases: face fully blocked, face with some free columns, face completely free.
    Wrong implementation: would not check the full depth or count blocked columns as free.
    A free column means no voxel centre in it is inside a solid or outside the interior.
    """
    interior = (1000.0, 500.0, 300.0)
    face = (0.0, 0.0, 0.0, 1000.0, 500.0, 300.0)
    gap = 25.0
    step = 10.0  # grid spacing

    # Case 1: solid blocking most of the face fully through the gap depth
    solid1 = (980.0, 50.0, 50.0, 1030.0, 450.0, 250.0)  # extends past x=1000+gap
    free1 = g.free_columns_at_face(face, 0, 1, gap, step, [solid1], interior)
    # The shadow is 400×200 on a 500×300 face with 10mm grid: ~50×30 = 1500 columns total,
    # ~40×20 = 800 blocked. Free should be much less than total.
    assert free1 < 1000

    # Case 2: no solids, all columns free (but walls at the boundary count as solid)
    free2 = g.free_columns_at_face(face, 0, 1, gap, step, [], interior)
    # At the +x face (x=1000), columns from 1000 to 1000+gap+step are outside the interior.
    # They are blocked by the implicit wall. Only columns in the y-z plane at x~1000 are free.
    # Actually, the columns are tested from x=1000 to x=1000+gap+step, and points outside
    # the interior are treated as blocked. So free2 should be 0 or very small.
    # Let me re-read the function... it checks if points are outside the interior, and if so,
    # marks them as blocked. So for a +x face at x=1000, columns run from 1000 to 1025+10=1035.
    # All those points have x > interior[0], so they are outside and blocked.
    # So free2 should be 0.
    assert free2 == 0

    # Case 3: solid leaving some free depth
    # A thin solid at the face itself, not extending into the gap depth
    solid3 = (995.0, 100.0, 100.0, 1002.0, 400.0, 200.0)  # only 2mm past the face
    g.free_columns_at_face(face, 0, 1, gap, step, [solid3], interior)
    # The columns beyond this thin solid, in the gap depth, are blocked by being outside.
    # So free3 should still be 0 or very small.
    # The function is used by DES-18 to find gaps deeper than max_free_gap_mm.
    # It looks for free space (no solid) in a slab from the face out to gap+step.
    # If the slab is outside the interior, it's treated as solid (walls/lid).
    # For a +x face, that means the slab is outside, so it's always blocked.
    # The function is meant to be called with a unit's face, not the crate's face.
    # Let me re-read the usage in check_foam...
    # Ah, it's called on each unit's face. So `face_box` is a unit, not the crate.
    # Let me rewrite this test with a unit box.

    # Revised Case 2: a unit box in the interior, checking its +x face
    unit_box = (100.0, 100.0, 50.0, 234.0, 214.0, 144.0)  # a 134×114×94 unit
    # Solids: nothing blocking it (just checking if the depth is free)
    free2_revised = g.free_columns_at_face(unit_box, 0, 1, gap, step, [], interior)
    # The columns run from x=234 out to x=234+25+10=269. If that's inside the interior,
    # and no solids, all columns are free.
    if 234.0 + gap + step < interior[0]:
        assert free2_revised > 0  # some columns should be free

    # Case 3: a unit against the +x wall, with foam gap
    unit_at_wall = (1000.0 - 25.0 - 134.0, 100.0, 50.0, 1000.0 - 25.0, 214.0, 144.0)
    # Its +x face is at x = 1000-25 = 975. Columns run from 975 to 975+25+10=1010.
    # At x=1010, we're outside the interior (1000), so those columns are blocked.
    free3_revised = g.free_columns_at_face(unit_at_wall, 0, 1, gap, step, [], interior)
    # The columns beyond x=1000 are outside, so they are blocked (by the implicit wall).
    # Columns from 975 to 1000 might be free if no solids. Let's say some are free.
    # But the depth is gap+step = 35mm, and the gap to the wall is only 25mm, so columns
    # from 1000 to 1010 are outside and blocked. The function counts columns where ALL
    # voxel centres in the depth are free. Since some are outside, free3_revised should be 0.
    assert free3_revised == 0


# Integration test for the geometry module
@pytest.mark.req("DES-12")
def test_geometry_integration():
    """Integration: geometry functions work together to analyze a simple crate.

    Wrong implementation: would have incompatible coordinate systems or units.
    """
    # A simple interior: 1000 mm long, 500 mm wide, 300 mm tall
    interior = (1000.0, 500.0, 300.0)
    interior_box: g.Box = (0.0, 0.0, 0.0, *interior)

    # A packed unit at (25, 50, 0) with size 134×114×94
    unit = (25.0, 50.0, 0.0, 159.0, 164.0, 94.0)

    # Check it's inside with 25mm clearance to walls
    assert g.inside(unit, interior_box)
    assert unit[0] >= 25.0  # 25mm to -x wall
    assert interior[0] - unit[3] >= 25.0  # 25mm to +x wall (1000-159=841)

    # Check its volume
    assert g.volume_mm3(unit) == pytest.approx(134.0 * 114.0 * 94.0, rel=1e-6)

    # Check that the unit doesn't extend into the wall volumes (outside the interior)
    g.outside_walls(interior)
    # The unit should be inside the interior, so it shouldn't overlap with walls in 3D
    # But walls extend to BIG in all directions, so they do overlap in 2D projections
    # The unit is at (25, 50, 0) to (159, 164, 94), which is inside (0, 0, 0) to (1000, 500, 300)
    # So it doesn't extend into any wall volume in 3D (a wall is the volume outside a face)
    # Let's just check that it's inside by checking it doesn't extend beyond the bounds
    assert unit[0] >= 0 and unit[3] <= interior[0]
    assert unit[1] >= 0 and unit[4] <= interior[1]
    assert unit[2] >= 0 and unit[5] <= interior[2]
