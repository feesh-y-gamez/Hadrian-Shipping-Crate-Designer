"""Packs identical packed units into one crate.

PROTOTYPE: one tier, a regular grid, the grid shape with the smallest crate surface
(a proxy for lumber cost). M3 replaces this with tiers and MaxRects (DES-06, DES-15).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Grid:
    nx: int
    ny: int
    unit: tuple[float, float, float]  # oriented (x, y, z)

    @property
    def extent(self) -> tuple[float, float, float]:
        return (self.nx * self.unit[0], self.ny * self.unit[1], self.unit[2])


def best_grid(n: int, unit: tuple[float, float, float], wall_mm: float) -> Grid:
    """Smallest outer surface over every nx x ny >= n grid, both footprint rotations."""
    candidates = []
    a, b, h = unit
    for ux, uy in ((a, b), (b, a)):
        for nx in range(1, n + 1):
            ny = math.ceil(n / nx)
            if (ny - 1) * nx >= n:  # a whole empty row: never better
                continue
            length, width, height = nx * ux + 2 * wall_mm, ny * uy + 2 * wall_mm, h + wall_mm
            surface = 2 * (length * width + length * height + width * height)
            candidates.append((round(surface, 3), nx * ny - n, -length, nx, ny, ux, uy))
    _, _, _, nx, ny, ux, uy = min(candidates)  # ties: fewer empty cells, longer crate
    return Grid(nx=nx, ny=ny, unit=(ux, uy, h))
