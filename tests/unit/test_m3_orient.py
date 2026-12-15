"""Tests for design/orient.py (DES-05): axis-aligned orientations, never longest side vertical."""

from __future__ import annotations

import pytest

from crate_designer.design.orient import orientation_of, orientations


@pytest.mark.req("DES-05")
def test_orientations():
    """Allowed axis-aligned orientations (x, y, z): 90° turns only, never longest side vertical.

    Cases: rectangular box (longest never vertical), cube (all orientations),
    tall box (longest horizontal), equal two sides (3 orientations).
    """
    # Case 1: rectangular 300×200×100, longest 300 never vertical
    # 6 permutations, drop 2 with z=300: (100, 200, 300) and (200, 100, 300)
    # Keep: (300, 200, 100), (200, 300, 100), (300, 100, 200), (100, 300, 200)
    result = orientations((300.0, 200.0, 100.0))
    assert len(result) == 4
    for o in result:
        assert o[2] < 300.0  # longest not vertical

    # Case 2: cube 100×100×100, all 6 permutations allowed (but only 1 unique)
    result = orientations((100.0, 100.0, 100.0))
    assert len(result) == 1  # all permutations are equal
    assert result[0] == (100.0, 100.0, 100.0)

    # Case 3: tall box 60×60×200, longest 200 never vertical
    # 6 permutations, drop 2 with z=200: (60, 60, 200)
    # Keep: (200, 60, 60), (60, 200, 60), and 2 more with z=60
    result = orientations((60.0, 60.0, 200.0))
    assert len(result) == 2  # two sides equal, so only 2 distinct orientations
    for o in result:
        assert o[2] < 200.0

    # Case 4: equal two sides 1564×206×206, longest 1564 never vertical
    result = orientations((1564.0, 206.0, 206.0))
    assert len(result) == 2  # two sides equal
    for o in result:
        assert o[2] < 1564.0


@pytest.mark.req("DES-05")
def test_orientation_of():
    """The turn that puts a box of size (l, w, h) into the oriented (x, y, z) size.

    Cases: identity R0, 90° turns Z90/X90/Y90, combined turns, equal sides (first in fixed order).
    """
    # Case 1: identity R0, (100, 80, 60) -> (100, 80, 60)
    ori = orientation_of((100.0, 80.0, 60.0), (100.0, 80.0, 60.0))
    assert ori.perm == (0, 1, 2)
    assert ori.label == "R0"

    # Case 2: Z90, (100, 80, 60) -> (80, 100, 60)
    ori = orientation_of((100.0, 80.0, 60.0), (80.0, 100.0, 60.0))
    assert ori.perm == (1, 0, 2)
    assert ori.label == "Z90"

    # Case 3: X90, (100, 80, 60) -> (100, 60, 80)
    ori = orientation_of((100.0, 80.0, 60.0), (100.0, 60.0, 80.0))
    assert ori.perm == (0, 2, 1)
    assert ori.label == "X90"

    # Case 4: Y90, (100, 80, 60) -> (60, 80, 100)
    ori = orientation_of((100.0, 80.0, 60.0), (60.0, 80.0, 100.0))
    assert ori.perm == (2, 1, 0)
    assert ori.label == "Y90"

    # Case 5: cube (100, 100, 100) -> (100, 100, 100), first in fixed order is R0
    ori = orientation_of((100.0, 100.0, 100.0), (100.0, 100.0, 100.0))
    assert ori.label == "R0"

    # Case 6: invalid orientation raises ValueError
    with pytest.raises(ValueError) as info:
        orientation_of((100.0, 80.0, 60.0), (90.0, 80.0, 60.0))
    assert "(90.0, 80.0, 60.0)" in str(info.value)
    assert "not a 90° turn" in str(info.value)
