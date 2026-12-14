"""Packs identical packed units into one crate, on one tier.

DES-15(a): the chosen layout is never larger than the baseline (one row along the
crate's long axis, each box lying in its lowest-height orientation, same foam room and
spacing). The baseline is itself a candidate, so a valid layout always exists.
DES-05(b): no box stands with its longest side vertical (log #47, Q-15). Layouts whose
interior is lower than it is long are preferred; if none is, the designer lengthens the
crate with end foam (log #53, Q-18).
DES-15(b) (Q-22, log #58): the waste beyond padding, the volume of the empty box slots in
the grid divided by the interior volume, is at most `max_waste_ratio`. Foam room, gaps
between boxes, the bearer and end foam added for DES-05(b) are required space, not waste.
The baseline has no empty slots, so it always passes.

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
    waste_ratio: float = 0.0  # DES-15(b): empty-slot volume / interior volume (Q-22)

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
    """DES-15(a) baseline: one row of n boxes, lowest height (shortest side up, log #47)."""
    a, b, c = sorted(outer)
    vols = []
    for ux, uy in ((b, c), (c, b)):
        lx, ly, lz = _interior(n, 1, (ux, uy, a), gap, wall, base_h)
        vols.append(lx * ly * lz)
    return min(vols)


def best_grid(
    n: int,
    outer: tuple[float, float, float],
    wall: float,
    gap: float,
    base_h: float,
    max_waste_ratio: float = 1,  # the designer always passes config design.max_waste_ratio
    part_id: str | None = None,  # kept for error messages in later milestones
) -> Grid:
    """Smallest crate surface among layouts no larger than the baseline (DES-15a) and
    with no more than `max_waste_ratio` of the interior in empty slots (DES-15b)."""
    limit = baseline_volume(n, outer, wall, gap, base_h)
    candidates = []
    for unit in orientations(outer):  # 90° turns only (DES-05)
        for nx in range(1, n + 1):
            ny = math.ceil(n / nx)
            lx, ly, lz = _interior(nx, ny, unit, gap, wall, base_h)
            if lx < ly:  # keep the crate's long axis along x
                continue
            vol = lx * ly * lz
            if vol > limit * (1 + EPS):
                continue
            waste = (nx * ny - n) * unit[0] * unit[1] * unit[2] / vol
            if waste > max_waste_ratio + EPS:
                continue
            surface = 2 * (lx * ly + lx * lz + ly * lz)
            on_end = lz >= lx  # DES-05(b): such a crate would need lengthening
            candidates.append(
                (
                    on_end,
                    round(surface, 3),
                    nx * ny - n,
                    round(lz, 3),
                    unit,
                    nx,
                    ny,
                    (lx, ly, lz),
                    waste,
                )
            )
    # Not-on-end first, then smallest surface; ties: fewer empty cells, lower.
    _, _, _, _, unit, nx, ny, interior, waste = min(candidates)
    return Grid(
        nx=nx,
        ny=ny,
        unit=unit,
        gap=gap,
        interior=tuple(round(x, 3) for x in interior),
        baseline_volume_mm3=limit,
        waste_ratio=waste,
    )
