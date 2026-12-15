"""Orientations (DES-05): only 90° turns, i.e. the axis-aligned permutations of a box.

DES-05(b) (log #47, Q-15): a box never stands with its longest side vertical.
"""

from __future__ import annotations

from itertools import permutations

from ..model.design import Orientation


def orientations(dims: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    """The allowed axis-aligned orientations (x, y, z) of a box, in a fixed order.

    Orientations with the longest side vertical are left out, unless every side is
    that long (a cube), so long parts always lie down.
    """
    longest, shortest = max(dims), min(dims)
    return sorted(o for o in set(permutations(dims)) if longest == shortest or o[2] < longest)


# perm[i] = index into (l, w, h) along crate axis i; each label names the 90° turns.
_LABELS = {
    (0, 1, 2): "R0",
    (1, 0, 2): "Z90",
    (0, 2, 1): "X90",
    (2, 1, 0): "Y90",
    (1, 2, 0): "Y90Z90",
    (2, 0, 1): "X90Z90",
}


def orientation_of(
    dims: tuple[float, float, float], oriented: tuple[float, float, float]
) -> Orientation:
    """The turn that puts a box of size `dims` (l, w, h) into the `oriented` (x, y, z) size.

    Equal sides make several turns fit; the first in a fixed order is returned."""
    for perm, label in _LABELS.items():
        if all(abs(dims[perm[i]] - oriented[i]) < 1e-6 for i in range(3)):
            return Orientation(perm=perm, label=label)
    raise ValueError(f"{oriented} is not a 90° turn of {dims}")
