"""Orientation (DES-05). Prototype: lowest height, longest side along x."""

from __future__ import annotations


def lowest_height(dims: tuple[float, float, float]) -> tuple[float, float, float]:
    """(x, y, z) with z the smallest side and x the longest: stable, low centre of gravity."""
    a, b, c = sorted(dims, reverse=True)
    return (a, b, c)
