"""Tests for design/foam.py (DES-07, DES-18, spec §4.3).

One test function per code function, with cases inside. Expected values worked by hand
or independently of the implementation.
"""

from __future__ import annotations

import pytest

from crate_designer.config import load_settings
from crate_designer.design import foam
from crate_designer.design.foam import _Box, _cut, _droppable, _grid, _merge, _solids, fill
from crate_designer.model.design import Box3, Member, Orientation, Placement


def _placement(x, y, z, l, w, h, part_id="P1", blocked=False):  # noqa: E741
    """Helper to build a minimal Placement for foam tests."""
    return Placement(
        part_id=part_id,
        instance_no=0,
        line_no=0,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(l, w, h),
        x=x,
        y=y,
        z=z,
        tier=0,
        blocked=blocked,
    )


def _member(label, role, x0, y0, z0, x1, y1, z1):
    """Helper to build a minimal Member for foam tests."""
    return Member(
        label=label,
        role=role,
        catalog_item="2x4",
        length_mm=max(x1 - x0, y1 - y0, z1 - z0),
        box=Box3(x0=x0, y0=y0, z0=z0, x1=x1, y1=y1, z1=z1),
    )


@pytest.mark.req("DES-18")
def test_solids():
    """_solids: unit and member boxes clipped to the interior; members outside are skipped.

    Cases: single unit, single member, member clipped to interior, member fully outside.
    """
    # Case 1: single unit at origin
    placements = [_placement(10.0, 20.0, 30.0, 100.0, 80.0, 60.0)]
    members = []
    result = _solids((500.0, 400.0, 300.0), placements, members)
    assert len(result) == 1
    assert result[0] == _Box((10.0, 20.0, 30.0), (110.0, 100.0, 90.0))

    # Case 2: single member inside interior
    placements = []
    members = [_member("B1", "floor_bearer", 0.0, 50.0, 0.0, 200.0, 89.0, 38.0)]
    result = _solids((500.0, 400.0, 300.0), placements, members)
    assert len(result) == 1
    assert result[0] == _Box((0.0, 50.0, 0.0), (200.0, 89.0, 38.0))

    # Case 3: member partly outside interior gets clipped
    members = [_member("W1", "wall_panel", -20.0, 0.0, 0.0, 10.0, 400.0, 200.0)]
    result = _solids((500.0, 400.0, 300.0), placements, members)
    assert len(result) == 1
    # lo is clipped to 0, hi stays at 10
    assert result[0] == _Box((0.0, 0.0, 0.0), (10.0, 400.0, 200.0))

    # Case 4: member fully outside is skipped (box would be negative)
    members_outside = [_member("X", "lid", -100.0, 0.0, 0.0, -10.0, 100.0, 50.0)]
    result = _solids((500.0, 400.0, 300.0), placements, members_outside)
    assert len(result) == 0


@pytest.mark.req("DES-18")
def test_grid():
    """_grid: sorted unique boundaries per axis inside [0, size], rounded to 3 mm decimals.

    Cases: empty interior (only 0 and size), one unit creates 4 boundaries per axis,
    rounding to 3 decimals, boundaries at 0 or size are not duplicated.
    """
    # Case 1: empty interior
    result = _grid((100.0, 200.0, 300.0), [])
    assert len(result) == 3
    assert list(result[0]) == [0.0, 100.0]
    assert list(result[1]) == [0.0, 200.0]
    assert list(result[2]) == [0.0, 300.0]

    # Case 2: one unit creates up to 4 boundaries per axis (0, lo, hi, size)
    # unit from 10 to 110 -> boundaries 0, 10, 110, 200
    solids = [_Box((10.0, 20.0, 30.0), (110.0, 120.0, 130.0))]
    result = _grid((200.0, 200.0, 200.0), solids)
    assert list(result[0]) == [0.0, 10.0, 110.0, 200.0]
    assert list(result[1]) == [0.0, 20.0, 120.0, 200.0]
    assert list(result[2]) == [0.0, 30.0, 130.0, 200.0]

    # Case 3: boundaries at exactly 0 or size are not duplicated
    solids = [_Box((0.0, 0.0, 0.0), (100.0, 100.0, 100.0))]
    result = _grid((100.0, 100.0, 100.0), solids)
    assert list(result[0]) == [0.0, 100.0]

    # Case 4: rounding to 3 decimals (ROUND = 3)
    solids = [_Box((10.123456, 20.0, 30.0), (110.987654, 120.0, 130.0))]
    result = _grid((200.0, 200.0, 200.0), solids)
    assert 10.123 in result[0]
    assert 110.988 in result[0]


@pytest.mark.req("DES-18")
def test_cut():
    """_cut: cut size rounded up to foam_cut_increment_mm, plus foam_oversize_mm.

    Cases: exact multiple (no rounding up), round up 1mm, round up 4mm, boundary at 0,
    verify defaults (increment 5mm, oversize 3mm).
    """
    settings = load_settings()

    # Defaults: increment 5mm, oversize 3mm
    assert settings.packaging.foam_cut_increment_mm == 5.0
    assert settings.packaging.foam_oversize_mm == 3.0

    # Case 1: exact multiple: 100 mm -> ceil(100/5)*5 + 3 = 103
    assert _cut(100.0, settings) == 103.0

    # Case 2: round up 1mm: 101 -> ceil(101/5)*5 + 3 = 105 + 3 = 108
    assert _cut(101.0, settings) == 108.0

    # Case 3: round up 4mm: 96 -> ceil(96/5)*5 + 3 = 100 + 3 = 103
    assert _cut(96.0, settings) == 103.0

    # Case 4: very small: 2 mm -> ceil(2/5)*5 + 3 = 5 + 3 = 8
    assert _cut(2.0, settings) == 8.0

    # Case 5: just under exact multiple: 99.999 -> 100 + 3 = 103 (EPS handling)
    assert _cut(99.999, settings) == 103.0


@pytest.mark.req("DES-07", "DES-18")
def test_droppable():
    """_droppable: a thin block may be dropped if every unit face it touches stays
    within max_free_gap_mm.

    Cases: droppable if thin in one axis and gap fits, not droppable if gap would
    exceed limit, not droppable if thick, droppable if no units touched.
    """
    # max_free_gap_mm default is 3 mm
    settings = load_settings()
    gap = settings.packaging.max_free_gap_mm
    assert gap == 3.0

    # Case 1: droppable - thin block (2mm) touches unit face; block is thinner than gap
    # unit 10-110 in x, block 110-112 in x (2mm), touching at x=110
    placements = [_placement(10.0, 20.0, 30.0, 100.0, 80.0, 60.0)]
    box = _Box((110.0, 20.0, 30.0), (112.0, 100.0, 90.0))
    assert _droppable(box, placements, gap) is True

    # Case 2: not droppable - block 110-114 in x (4mm > 3mm gap)
    box_thick = _Box((110.0, 20.0, 30.0), (114.0, 100.0, 90.0))
    assert _droppable(box_thick, placements, gap) is False

    # Case 3: droppable - block at max_free_gap_mm exactly (3mm)
    box_exact = _Box((110.0, 20.0, 30.0), (113.0, 100.0, 90.0))
    assert _droppable(box_exact, placements, gap) is True

    # Case 4: droppable - no units touched (empty space far from any unit)
    box_far = _Box((200.0, 200.0, 200.0), (202.0, 210.0, 220.0))
    assert _droppable(box_far, placements, gap) is True

    # Case 5: touching on -x side of unit (unit at 10, block 8-10)
    box_neg = _Box((8.0, 20.0, 30.0), (10.0, 100.0, 90.0))
    assert _droppable(box_neg, placements, gap) is True


@pytest.mark.req("DES-18", "DES-14")
def test_merge():
    """_merge: greedy maximal blocks in (z, y, x) scan order, extending x then y then z.

    Cases: single cell, two cells side by side along x, L-shape forces two blocks,
    3D block, determinism (same input gives same blocks).
    """
    import numpy as np

    # Case 1: single cell, one block
    axes = [
        np.array([0.0, 100.0]),
        np.array([0.0, 100.0]),
        np.array([0.0, 100.0]),
    ]
    free = np.ones((1, 1, 1), dtype=bool)
    blocks = _merge(free, axes)
    assert len(blocks) == 1
    assert blocks[0] == _Box((0.0, 0.0, 0.0), (100.0, 100.0, 100.0))

    # Case 2: two cells side by side along x (scan extends along x first)
    axes = [
        np.array([0.0, 50.0, 100.0]),
        np.array([0.0, 100.0]),
        np.array([0.0, 100.0]),
    ]
    free = np.ones((2, 1, 1), dtype=bool)
    blocks = _merge(free, axes)
    assert len(blocks) == 1  # merged into one block
    assert blocks[0] == _Box((0.0, 0.0, 0.0), (100.0, 100.0, 100.0))

    # Case 3: L-shape forces two blocks (can't merge into one rectangle)
    # Grid: 2x2 in xy, 1 in z. Mark (0,0), (0,1), (1,0) free; (1,1) occupied
    axes = [
        np.array([0.0, 50.0, 100.0]),
        np.array([0.0, 50.0, 100.0]),
        np.array([0.0, 100.0]),
    ]
    free = np.array([[[True, True], [True, False]]], dtype=bool).transpose(2, 1, 0)
    blocks = _merge(free, axes)
    # Scan order (z, y, x): (0,0,0), (0,1,0), (1,0,0), (1,1,0)
    # First block from (0,0,0) extends x to (1,0,0), then y to (1,1,0) but (1,1,0) is taken
    # So first block is (0,0,0)-(50,100,100), second is (50,0,0)-(100,50,100)
    assert len(blocks) == 2

    # Case 4: 3D block (extends in x, y, z)
    axes = [
        np.array([0.0, 50.0]),
        np.array([0.0, 50.0]),
        np.array([0.0, 50.0, 100.0]),
    ]
    free = np.ones((1, 1, 2), dtype=bool)
    blocks = _merge(free, axes)
    assert len(blocks) == 1
    assert blocks[0] == _Box((0.0, 0.0, 0.0), (50.0, 50.0, 100.0))

    # Case 5: determinism
    free1 = np.ones((2, 2, 2), dtype=bool)
    axes_det = [np.array([0.0, 50.0, 100.0])] * 3
    blocks1 = _merge(free1.copy(), axes_det)
    blocks2 = _merge(free1.copy(), axes_det)
    assert blocks1 == blocks2


@pytest.mark.req("DES-07", "DES-18")
def test_fill():
    """fill: every unit face has ≤ 3mm gap; determinism; labels F1-Fn; no overlaps;
    cut sizes rounded up + oversize; thin blocks dropped where allowed; volume sum correct.

    Cases: (1) empty interior -> one block, (2) one unit -> foam round it with correct gaps,
    (3) determinism (same input twice), (4) labels F1-Fn in order, (5) no overlap with unit,
    (6) no overlap between blocks, (7) cut sizes correct, (8) thin block dropped,
    (9) foam volume equals sum of cut volumes.
    """
    settings = load_settings()

    # Case 1: empty interior -> one foam block filling it
    interior = (200.0, 150.0, 100.0)
    blocks = fill(interior, [], [], settings)
    assert len(blocks) == 1
    assert blocks[0].label == "F1"
    assert blocks[0].box == Box3(x0=0.0, y0=0.0, z0=0.0, x1=200.0, y1=150.0, z1=100.0)
    # Cut: 200->203, 150->153, 100->103 (rounded to 5mm + 3mm oversize)
    assert blocks[0].l == 203.0
    assert blocks[0].w == 153.0
    assert blocks[0].h == 103.0

    # Case 2: one unit in center -> foam blocks around it
    # Unit 100x80x60 at (50, 35, 20), so it goes from (50,35,20) to (150,115,80)
    placements = [_placement(50.0, 35.0, 20.0, 100.0, 80.0, 60.0)]
    interior = (200.0, 150.0, 100.0)
    blocks = fill(interior, placements, [], settings)

    # Every block should not overlap with the unit
    unit_box = Box3(x0=50.0, y0=35.0, z0=20.0, x1=150.0, y1=115.0, z1=80.0)
    for block in blocks:
        # Check no overlap: either separated in x, y, or z
        no_overlap = (
            block.box.x1 <= unit_box.x0 + foam.EPS
            or block.box.x0 >= unit_box.x1 - foam.EPS
            or block.box.y1 <= unit_box.y0 + foam.EPS
            or block.box.y0 >= unit_box.y1 - foam.EPS
            or block.box.z1 <= unit_box.z0 + foam.EPS
            or block.box.z0 >= unit_box.z1 - foam.EPS
        )
        assert no_overlap, f"Block {block.label} overlaps unit"

    # Check that every unit face has a close foam block or wall (gap ≤ 3mm)
    # Sample points just outside each face
    test_points = [
        (50.0 - 2.0, 75.0, 50.0),  # -x face
        (150.0 + 2.0, 75.0, 50.0),  # +x face
        (100.0, 35.0 - 2.0, 50.0),  # -y face
        (100.0, 115.0 + 2.0, 50.0),  # +y face
        (100.0, 75.0, 20.0 - 2.0),  # -z face
        (100.0, 75.0, 80.0 + 2.0),  # +z face
    ]

    for px, py, pz in test_points:
        # Point should be inside a foam block or outside interior (at wall)
        point_covered = False
        if px < foam.EPS or px > interior[0] - foam.EPS:
            point_covered = True  # at wall
        if py < foam.EPS or py > interior[1] - foam.EPS:
            point_covered = True
        if pz < foam.EPS or pz > interior[2] - foam.EPS:
            point_covered = True

        for block in blocks:
            if (
                block.box.x0 - foam.EPS <= px <= block.box.x1 + foam.EPS
                and block.box.y0 - foam.EPS <= py <= block.box.y1 + foam.EPS
                and block.box.z0 - foam.EPS <= pz <= block.box.z1 + foam.EPS
            ):
                point_covered = True
                break

        assert point_covered, f"Point ({px}, {py}, {pz}) not covered by foam or wall"

    # Case 3: determinism
    blocks1 = fill(interior, placements, [], settings)
    blocks2 = fill(interior, placements, [], settings)
    assert len(blocks1) == len(blocks2)
    for b1, b2 in zip(blocks1, blocks2, strict=False):
        assert b1.label == b2.label
        assert b1.box == b2.box
        assert b1.l == b2.l
        assert b1.w == b2.w
        assert b1.h == b2.h

    # Case 4: labels F1...Fn in order
    assert all(block.label == f"F{i + 1}" for i, block in enumerate(blocks))

    # Case 5: no overlap between foam blocks
    for i, block_i in enumerate(blocks):
        for j, block_j in enumerate(blocks):
            if i >= j:
                continue
            # Check no overlap
            no_overlap = (
                block_i.box.x1 <= block_j.box.x0 + foam.EPS
                or block_i.box.x0 >= block_j.box.x1 - foam.EPS
                or block_i.box.y1 <= block_j.box.y0 + foam.EPS
                or block_i.box.y0 >= block_j.box.y1 - foam.EPS
                or block_i.box.z1 <= block_j.box.z0 + foam.EPS
                or block_i.box.z0 >= block_j.box.z1 - foam.EPS
            )
            assert no_overlap, f"Blocks {block_i.label} and {block_j.label} overlap"

    # Case 6: cut sizes are rounded up to 5mm + 3mm oversize
    for block in blocks:
        size_x = block.box.x1 - block.box.x0
        size_y = block.box.y1 - block.box.y0
        size_z = block.box.z1 - block.box.z0

        # Check l matches one of the dimensions cut
        assert (
            block.l == _cut(size_x, settings)
            or block.l == _cut(size_y, settings)
            or block.l == _cut(size_z, settings)
        )

    # Case 7: foam volume equals sum of cut volumes
    total_volume_m3 = sum(b.volume_m3 for b in blocks)
    expected_volume_m3 = sum(b.l * b.w * b.h / 1e9 for b in blocks)
    assert total_volume_m3 == pytest.approx(expected_volume_m3, abs=1e-9)

    # Case 8: thin block dropping - create a scenario with a very thin gap
    # Interior 300x300x300, unit 100x100x100 at (0, 0, 0), unit 100x100x100 at (102, 0, 0)
    # This creates a 2mm gap in x between units, which should be dropped
    placements_thin = [
        _placement(0.0, 0.0, 0.0, 100.0, 100.0, 100.0, "P1"),
        _placement(102.0, 0.0, 0.0, 100.0, 100.0, 100.0, "P2"),
    ]
    blocks_thin = fill((300.0, 300.0, 300.0), placements_thin, [], settings)

    # The 2mm gap between units should be dropped (thinner than foam_min_block_mm=10mm
    # and within max_free_gap_mm=3mm)
    # Check that no block exists in the 100-102 x range
    gap_blocks = [
        b for b in blocks_thin if b.box.x0 >= 100.0 - foam.EPS and b.box.x1 <= 102.0 + foam.EPS
    ]
    assert len(gap_blocks) == 0, "Thin gap block should be dropped"

    # Case 9: test with a member (bearer) - foam should not overlap
    placements_member = [_placement(50.0, 50.0, 50.0, 100.0, 80.0, 60.0)]
    members = [_member("B1", "floor_bearer", 0.0, 0.0, 0.0, 200.0, 38.0, 19.0)]
    blocks_member = fill((300.0, 300.0, 200.0), placements_member, members, settings)

    # Check no foam block overlaps with the member
    member_box = members[0].box
    for block in blocks_member:
        no_overlap = (
            block.box.x1 <= member_box.x0 + foam.EPS
            or block.box.x0 >= member_box.x1 - foam.EPS
            or block.box.y1 <= member_box.y0 + foam.EPS
            or block.box.y0 >= member_box.y1 - foam.EPS
            or block.box.z1 <= member_box.z0 + foam.EPS
            or block.box.z0 >= member_box.z1 - foam.EPS
        )
        assert no_overlap, f"Block {block.label} overlaps member"
