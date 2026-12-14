"""Tests for design/orient.py (DES-05)."""

from __future__ import annotations

import pytest

from crate_designer.design.orient import orientations


@pytest.mark.req("DES-05")
def test_distinct_sides_leave_out_longest_up():
    """(1,2,3) has 6 permutations; the 2 with 3 vertical are dropped, 4 remain, sorted."""
    assert orientations((1.0, 2.0, 3.0)) == [
        (1.0, 3.0, 2.0),
        (2.0, 3.0, 1.0),
        (3.0, 1.0, 2.0),
        (3.0, 2.0, 1.0),
    ]


@pytest.mark.req("DES-05")
def test_input_order_does_not_matter():
    assert orientations((3.0, 1.0, 2.0)) == orientations((1.0, 2.0, 3.0))


@pytest.mark.req("DES-05")
def test_two_equal_longest_sides_only_lies_flat():
    """(3,3,1): both long sides must be horizontal, so only (3,3,1) is left."""
    assert orientations((3.0, 3.0, 1.0)) == [(3.0, 3.0, 1.0)]
    assert orientations((1.0, 3.0, 3.0)) == [(3.0, 3.0, 1.0)]


@pytest.mark.req("DES-05")
def test_two_equal_shortest_sides():
    """(1,1,3): the long side must be horizontal: (1,3,1) and (3,1,1)."""
    assert orientations((1.0, 1.0, 3.0)) == [(1.0, 3.0, 1.0), (3.0, 1.0, 1.0)]


@pytest.mark.req("DES-05")
def test_cube_has_the_single_orientation():
    assert orientations((5.0, 5.0, 5.0)) == [(5.0, 5.0, 5.0)]


@pytest.mark.req("DES-05")
def test_only_90_degree_turns():
    """Every orientation is a permutation of the sides, never a resized or skewed box."""
    dims = (7.0, 11.0, 13.0)
    for o in orientations(dims):
        assert sorted(o) == sorted(dims)
        assert o[2] < 13.0
