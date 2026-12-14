"""Orientations (DES-05): only 90° turns, i.e. the axis-aligned permutations of a box."""

from __future__ import annotations

from itertools import permutations


def orientations(dims: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    """The distinct axis-aligned orientations (x, y, z) of a box, in a fixed order."""
    return sorted(set(permutations(dims)))
