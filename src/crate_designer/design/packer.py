"""Packs identical packed units into one crate, on one tier.

DES-15(a): the chosen layout is never larger than the baseline (one row along the
crate's long axis, each box in its smallest-footprint orientation, same foam room and
spacing). The baseline is itself a candidate, so a valid layout always exists.

PROTOTYPE: one tier and a regular grid. M3 adds tiers and MaxRects (DES-06, DES-15).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .orient import orientations

EPS = 1e-6


@dataclass(frozen=True)
class Grid:
    nx: int
    ny: int
    unit: tuple[float, float, float]  # oriented (x, y, z)
    gap: float  # spacing between boxes (blocking thickness for heavy boxes)
    interior: tuple[float, float, float]
    baseline_volume_mm3: float

    @property
    def volume_mm3(self) -> float:
        return self.interior[0] * self.interior[1] * self.interior[2]


def _interior(nx, ny, unit, gap, wall, base_h):
    ux, uy, uz = unit
    return (
        nx * ux + (nx - 1) * gap + 2 * wall,
        ny * uy + (ny - 1) * gap + 2 * wall,
        base_h + uz + wall,
    )


def baseline_volume(n, outer, wall, gap, base_h) -> float:
    """DES-15(a) baseline: one row of n boxes, smallest footprint (tallest side up)."""
    a, b, c = sorted(outer)
    vols = []
    for ux, uy in ((a, b), (b, a)):
        lx, ly, lz = _interior(n, 1, (ux, uy, c), gap, wall, base_h)
        vols.append(lx * ly * lz)
    return min(vols)


def best_grid(
    n: int, outer: tuple[float, float, float], wall: float, gap: float, base_h: float
) -> Grid:
    """Smallest crate surface among layouts no larger than the baseline (DES-15a)."""
    limit = baseline_volume(n, outer, wall, gap, base_h)
    candidates = []
    for unit in orientations(outer):  # 90° turns only (DES-05)
        for nx in range(1, n + 1):
            ny = math.ceil(n / nx)
            if (ny - 1) * nx >= n:  # a whole empty row
                continue
            lx, ly, lz = _interior(nx, ny, unit, gap, wall, base_h)
            if lx < ly:  # keep the crate's long axis along x
                continue
            vol = lx * ly * lz
            if vol > limit * (1 + EPS):
                continue
            surface = 2 * (lx * ly + lx * lz + ly * lz)
            candidates.append(
                (round(surface, 3), nx * ny - n, round(lz, 3), unit, nx, ny, (lx, ly, lz))
            )
    _, _, _, unit, nx, ny, interior = min(candidates)  # ties: fewer empty cells, lower
    return Grid(
        nx=nx,
        ny=ny,
        unit=unit,
        gap=gap,
        interior=tuple(round(x, 3) for x in interior),
        baseline_volume_mm3=limit,
    )
