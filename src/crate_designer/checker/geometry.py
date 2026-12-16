"""The checker's own box math (M7, DES-12).

Written from the requirements and spec §4.5, not from `design/`: the checker must not share
code with the designer. A box is a plain tuple `(x0, y0, z0, x1, y1, z1)` in crate-interior
coordinates (mm): the interior's min corner is (0, 0, 0), x along the length, y across, z up.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from crate_designer.model.design import Box3, Placement

Box = tuple[float, float, float, float, float, float]

EPS = 1e-6  # mm: two coordinates closer than this are the same
BIG = 1e9  # mm: "everything beyond this wall"
AXES = (0, 1, 2)


def box_of(b: Box3) -> Box:
    """A model `Box3` as a tuple."""
    return (b.x0, b.y0, b.z0, b.x1, b.y1, b.z1)


def placed_box(p: Placement) -> Box:
    """The box a packed unit takes: its min corner plus its oriented size."""
    sx, sy, sz = p.size
    return (p.x, p.y, p.z, p.x + sx, p.y + sy, p.z + sz)


def extent(b: Box, axis: int) -> float:
    """The box's size along one axis."""
    return b[axis + 3] - b[axis]


def dims(b: Box) -> tuple[float, float, float]:
    """The box's size along x, y and z."""
    return (extent(b, 0), extent(b, 1), extent(b, 2))


def volume_mm3(b: Box) -> float:
    """The box's volume in mm³ (0 for an empty box)."""
    dx, dy, dz = dims(b)
    return max(dx, 0.0) * max(dy, 0.0) * max(dz, 0.0)


def overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    """The length two intervals share (0 when they only touch or are apart)."""
    return max(0.0, min(a1, b1) - max(a0, b0))


def overlap_area(a: Box, b: Box, axis_a: int, axis_b: int) -> float:
    """The area two boxes share in the plane of two axes."""
    return overlap(a[axis_a], a[axis_a + 3], b[axis_a], b[axis_a + 3]) * overlap(
        a[axis_b], a[axis_b + 3], b[axis_b], b[axis_b + 3]
    )


def inside(inner: Box, outer: Box, tol: float = EPS) -> bool:
    """True when `inner` lies wholly in `outer` (within `tol`)."""
    return all(inner[k] >= outer[k] - tol and inner[k + 3] <= outer[k + 3] + tol for k in AXES)


def contains_point(b: Box, pt: Sequence[float], tol: float = EPS) -> bool:
    """True when the point lies in the closed box (within `tol`)."""
    return all(b[k] - tol <= pt[k] <= b[k + 3] + tol for k in AXES)


def surface_m2(size_mm: Sequence[float]) -> float:
    """The surface of a box of this size, in m²."""
    a, b, c = (s / 1000.0 for s in size_mm)
    return 2.0 * (a * b + a * c + b * c)


def outside_walls(interior: Sequence[float]) -> list[Box]:
    """Six boxes for everything beyond the interior's faces (walls, floor deck, lid)."""
    length, width, height = interior
    return [
        (-BIG, -BIG, -BIG, 0.0, BIG, BIG),
        (length, -BIG, -BIG, BIG, BIG, BIG),
        (-BIG, -BIG, -BIG, BIG, 0.0, BIG),
        (-BIG, width, -BIG, BIG, BIG, BIG),
        (-BIG, -BIG, -BIG, BIG, BIG, 0.0),
        (-BIG, -BIG, height, BIG, BIG, BIG),
    ]


def face_plane(b: Box, axis: int, sign: int) -> float:
    """The coordinate of one face of a box: the max side for sign +1, the min side for -1."""
    return b[axis + 3] if sign > 0 else b[axis]


def other_axes(axis: int) -> tuple[int, int]:
    """The two axes that span a face normal to `axis`."""
    a, b = (k for k in AXES if k != axis)
    return a, b


def reaches_face(solid: Box, face_box: Box, axis: int, sign: int, gap: float) -> bool:
    """True when `solid` starts within `gap` of a face of `face_box`, on the face's outer side.

    Whether it also covers some of the face's area is for `uncovered_area` to find."""
    c = face_plane(face_box, axis, sign)
    if sign > 0:
        return solid[axis] <= c + gap + EPS and solid[axis + 3] > c + EPS
    return solid[axis + 3] >= c - gap - EPS and solid[axis] < c - EPS


def uncovered_area(face_box: Box, axis: int, sign: int, solids: Iterable[Box], gap: float) -> float:
    """The area (mm²) of one face that no solid reaches within `gap`.

    Exact: the face is cut at every edge of the solids' shadows, and each piece is tested."""
    a, b = other_axes(axis)
    fa0, fa1, fb0, fb1 = face_box[a], face_box[a + 3], face_box[b], face_box[b + 3]
    rects = []
    for s in solids:
        if not reaches_face(s, face_box, axis, sign, gap):
            continue
        ra0, ra1 = max(fa0, s[a]), min(fa1, s[a + 3])
        rb0, rb1 = max(fb0, s[b]), min(fb1, s[b + 3])
        if ra1 - ra0 > EPS and rb1 - rb0 > EPS:
            rects.append((ra0, ra1, rb0, rb1))
    cuts_a = sorted({fa0, fa1, *(r[0] for r in rects), *(r[1] for r in rects)})
    cuts_b = sorted({fb0, fb1, *(r[2] for r in rects), *(r[3] for r in rects)})
    free = 0.0
    for i in range(len(cuts_a) - 1):
        ma = (cuts_a[i] + cuts_a[i + 1]) / 2.0
        for j in range(len(cuts_b) - 1):
            mb = (cuts_b[j] + cuts_b[j + 1]) / 2.0
            if not any(r[0] <= ma <= r[1] and r[2] <= mb <= r[3] for r in rects):
                free += (cuts_a[i + 1] - cuts_a[i]) * (cuts_b[j + 1] - cuts_b[j])
    return free


def grid_points(lo: float, hi: float, step: float) -> list[float]:
    """The voxel centres (i + 0.5) × step of the checker's grid that lie in [lo, hi]."""
    i = int(lo // step) - 1
    pts = []
    while (p := (i + 0.5) * step) <= hi + EPS:
        if p >= lo - EPS:
            pts.append(p)
        i += 1
    return pts


def free_columns_at_face(
    face_box: Box,
    axis: int,
    sign: int,
    gap: float,
    step: float,
    solids: Sequence[Box],
    interior: Sequence[float],
) -> int:
    """How many columns of the checker's voxel grid run free from a face to beyond `gap`.

    Over the face's area, each column is the grid's voxel centres from the face out to a depth
    of `gap + step`; it is free when none of them is in a solid (beyond the interior are the
    walls, floor and lid, which count as solid). A free column means free space deeper than
    `gap` at the face (DES-18), to the grid's resolution: a gap deeper than `gap + step` is
    always found; a shallower one may not be (DES-07's exact check finds those)."""
    c = face_plane(face_box, axis, sign)
    lo, hi = (c, c + gap + step) if sign > 0 else (c - gap - step, c)
    slab = list(face_box)
    slab[axis], slab[axis + 3] = lo, hi
    near = [
        s
        for s in solids
        if all(s[k] <= slab[k + 3] + EPS and s[k + 3] >= slab[k] - EPS for k in AXES)
    ]
    a, b = other_axes(axis)
    # the centres off the face plane itself, out to the column's far end
    depth = [p for p in grid_points(lo, hi, step) if abs(p - c) > EPS]
    free = 0
    for pa in grid_points(face_box[a], face_box[a + 3], step):
        for pb in grid_points(face_box[b], face_box[b + 3], step):
            column_free = True
            for pk in depth:
                pt = [0.0, 0.0, 0.0]
                pt[axis], pt[a], pt[b] = pk, pa, pb
                outside = not all(-EPS <= pt[k] <= interior[k] + EPS for k in AXES)
                if outside or any(contains_point(s, pt) for s in near):
                    column_free = False
                    break
            free += column_free
    return free
