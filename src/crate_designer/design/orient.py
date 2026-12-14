"""Orientations (DES-05): only 90° turns, i.e. the axis-aligned permutations of a box.

DES-05(b) (log #47, Q-15): a box never stands with its longest side vertical.
"""

from __future__ import annotations

from itertools import permutations


def orientations(dims: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    """The allowed axis-aligned orientations (x, y, z) of a box, in a fixed order.

    Orientations with the longest side vertical are left out, unless every side is
    that long (a cube), so long parts always lie down.
    """
    longest, shortest = max(dims), min(dims)
    return sorted(
        o for o in set(permutations(dims)) if longest == shortest or o[2] < longest
    )
