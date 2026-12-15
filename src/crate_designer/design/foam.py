"""Foam fill (DES-18, spec §4.3), deterministic.

1. Every x, y and z boundary inside the interior is collected: the interior box, each
   packed unit, and each member inside the interior (bearers, blocking, hold-downs,
   intermediate decks and their cleats).
2. These boundaries cut the interior into a grid of cells; a cell is empty if no unit or
   member occupies it.
3. Empty cells are merged greedily into maximal rectangular blocks, extending along x, then
   y, then z, scanning in a fixed order (z, then y, then x).
4. Each side is rounded up to `foam_cut_increment_mm` and `foam_oversize_mm` is added. A
   block thinner than `foam_min_block_mm` is dropped only if every unit face it touches
   would still be within `max_free_gap_mm` of something solid (DES-07).
5. The blocks are labelled F1…Fn in scan order.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from ..config import Settings
from ..model.design import Box3, FoamBlock, Member, Placement

EPS = 1e-6
ROUND = 3  # mm decimals kept for grid boundaries

Vec = tuple[float, float, float]


class _Box(NamedTuple):
    lo: Vec
    hi: Vec


def _solids(interior: Vec, placements: list[Placement], members: list[Member]) -> list[_Box]:
    """Unit and member boxes, clipped to the interior; members outside it are skipped."""
    out = [
        _Box((p.x, p.y, p.z), (p.x + p.size[0], p.y + p.size[1], p.z + p.size[2]))
        for p in placements
    ]
    for m in members:
        b = m.box
        lo = (max(b.x0, 0.0), max(b.y0, 0.0), max(b.z0, 0.0))
        hi = (min(b.x1, interior[0]), min(b.y1, interior[1]), min(b.z1, interior[2]))
        if all(hi[a] - lo[a] > EPS for a in range(3)):
            out.append(_Box(lo, hi))
    return out


def _grid(interior: Vec, solids: list[_Box]) -> list[np.ndarray]:
    """Sorted unique boundaries per axis, inside [0, size]."""
    axes = []
    for a in range(3):
        values = {0.0, round(interior[a], ROUND)}
        for s in solids:
            for v in (s.lo[a], s.hi[a]):
                if 0.0 < v < interior[a]:
                    values.add(round(v, ROUND))
        axes.append(np.array(sorted(values)))
    return axes


def _cut(size: float, settings: Settings) -> float:
    """Cut size: rounded up to the cut increment, plus the oversize for a snug fit."""
    p = settings.packaging
    inc = p.foam_cut_increment_mm
    return math.ceil(size / inc - EPS) * inc + p.foam_oversize_mm


def _droppable(box: _Box, placements: list[Placement], gap: float) -> bool:
    """A thin block may be left out if every unit face it touches stays within the
    free-gap limit once it is gone (DES-07, DES-18 step 4)."""
    lo, hi = box
    for p in placements:
        u_lo = (p.x, p.y, p.z)
        u_hi = (p.x + p.size[0], p.y + p.size[1], p.z + p.size[2])
        for a in range(3):
            touching = abs(lo[a] - u_hi[a]) < EPS or abs(hi[a] - u_lo[a]) < EPS
            others = all(
                min(hi[i], u_hi[i]) - max(lo[i], u_lo[i]) > EPS for i in range(3) if i != a
            )
            if touching and others and hi[a] - lo[a] > gap + EPS:
                return False
    return True


def _merge(free: np.ndarray, axes: list[np.ndarray]) -> list[_Box]:
    """Greedy maximal blocks: from each free cell in (z, y, x) order, grow along x, then
    y, then z (step 3). `free` is changed in place."""
    nx, ny, nz = free.shape
    gx, gy, gz = axes
    blocks: list[_Box] = []
    for k, j, i in np.argwhere(free.transpose(2, 1, 0)):
        if not free[i, j, k]:
            continue  # taken by an earlier block
        i1 = i + 1
        while i1 < nx and free[i1, j, k]:
            i1 += 1
        j1 = j + 1
        while j1 < ny and free[i:i1, j1, k].all():
            j1 += 1
        k1 = k + 1
        while k1 < nz and free[i:i1, j:j1, k1].all():
            k1 += 1
        free[i:i1, j:j1, k:k1] = False
        lo = (float(gx[i]), float(gy[j]), float(gz[k]))
        hi = (float(gx[i1]), float(gy[j1]), float(gz[k1]))
        blocks.append(_Box(lo, hi))
    return blocks


def fill(
    interior: Vec,
    placements: list[Placement],
    members: list[Member],
    settings: Settings,
) -> list[FoamBlock]:
    """The foam blocks that fill every empty space of the interior (DES-18)."""
    pk = settings.packaging
    solids = _solids(interior, placements, members)
    axes = _grid(interior, solids)
    free = np.ones(tuple(len(g) - 1 for g in axes), dtype=bool)
    for s in solids:
        (i0, i1), (j0, j1), (k0, k1) = (
            np.searchsorted(g, [round(s.lo[a], ROUND), round(s.hi[a], ROUND)])
            for a, g in enumerate(axes)
        )
        free[i0:i1, j0:j1, k0:k1] = False

    out: list[FoamBlock] = []
    for b in _merge(free, axes):
        sizes = [b.hi[a] - b.lo[a] for a in range(3)]
        if min(sizes) < pk.foam_min_block_mm and _droppable(b, placements, pk.max_free_gap_mm):
            continue
        l, w, h = (_cut(v, settings) for v in sizes)  # noqa: E741
        (x0, y0, z0), (x1, y1, z1) = b
        out.append(
            FoamBlock(
                label=f"F{len(out) + 1}",
                l=l,
                w=w,
                h=h,
                box=Box3(x0=x0, y0=y0, z0=z0, x1=x1, y1=y1, z1=z1),
                volume_m3=l * w * h / 1e9,
            )
        )
    return out
