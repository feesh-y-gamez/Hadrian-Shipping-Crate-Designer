"""M1 orientation tests: orientation_of for all 6 turns and a non-turn."""

from __future__ import annotations

import pytest

from crate_designer.design.orient import orientation_of


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_identity_r0():
    """orientation_of((100, 80, 60), (100, 80, 60)) → R0 (no turn)."""
    o = orientation_of((100, 80, 60), (100, 80, 60))
    assert o.label == "R0"
    assert o.perm == (0, 1, 2)
    # Check the turn works: dims[perm[i]] == oriented[i]
    dims = (100, 80, 60)
    oriented = (100, 80, 60)
    for i in range(3):
        assert dims[o.perm[i]] == oriented[i]


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_z90():
    """orientation_of((100, 80, 60), (80, 100, 60)) → Z90 (90° about Z)."""
    o = orientation_of((100, 80, 60), (80, 100, 60))
    assert o.label == "Z90"
    assert o.perm == (1, 0, 2)
    # Verify: dims[1] = 80 → oriented[0], dims[0] = 100 → oriented[1], dims[2] = 60 → oriented[2]
    dims = (100, 80, 60)
    oriented = (80, 100, 60)
    for i in range(3):
        assert abs(dims[o.perm[i]] - oriented[i]) < 1e-6


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_x90():
    """orientation_of((100, 80, 60), (100, 60, 80)) → X90 (90° about X)."""
    o = orientation_of((100, 80, 60), (100, 60, 80))
    assert o.label == "X90"
    assert o.perm == (0, 2, 1)
    # Verify
    dims = (100, 80, 60)
    oriented = (100, 60, 80)
    for i in range(3):
        assert abs(dims[o.perm[i]] - oriented[i]) < 1e-6


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_y90():
    """orientation_of((100, 80, 60), (60, 80, 100)) → Y90 (90° about Y)."""
    o = orientation_of((100, 80, 60), (60, 80, 100))
    assert o.label == "Y90"
    assert o.perm == (2, 1, 0)
    # Verify
    dims = (100, 80, 60)
    oriented = (60, 80, 100)
    for i in range(3):
        assert abs(dims[o.perm[i]] - oriented[i]) < 1e-6


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_y90z90():
    """orientation_of((100, 80, 60), (80, 60, 100)) → Y90Z90 (combined turn)."""
    o = orientation_of((100, 80, 60), (80, 60, 100))
    assert o.label == "Y90Z90"
    assert o.perm == (1, 2, 0)
    # Verify
    dims = (100, 80, 60)
    oriented = (80, 60, 100)
    for i in range(3):
        assert abs(dims[o.perm[i]] - oriented[i]) < 1e-6


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_x90z90():
    """orientation_of((100, 80, 60), (60, 100, 80)) → X90Z90 (combined turn)."""
    o = orientation_of((100, 80, 60), (60, 100, 80))
    assert o.label == "X90Z90"
    assert o.perm == (2, 0, 1)
    # Verify
    dims = (100, 80, 60)
    oriented = (60, 100, 80)
    for i in range(3):
        assert abs(dims[o.perm[i]] - oriented[i]) < 1e-6


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_all_six_turns_cover_every_permutation():
    """The 6 turn labels cover all 6 permutations of a non-cube."""
    dims = (100, 80, 60)
    # All 6 permutations of dims
    all_perms = [
        (100, 80, 60),  # R0
        (80, 100, 60),  # Z90
        (100, 60, 80),  # X90
        (60, 80, 100),  # Y90
        (80, 60, 100),  # Y90Z90
        (60, 100, 80),  # X90Z90
    ]
    labels = [orientation_of(dims, p).label for p in all_perms]
    expected = ["R0", "Z90", "X90", "Y90", "Y90Z90", "X90Z90"]
    assert labels == expected


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_raises_on_non_turn():
    """orientation_of raises ValueError if the oriented size is not a 90° turn of dims."""
    with pytest.raises(ValueError) as info:
        orientation_of((100, 80, 60), (99, 80, 60))  # slightly off
    assert "not a 90° turn" in str(info.value)
    with pytest.raises(ValueError):
        orientation_of((100, 80, 60), (120, 80, 60))  # wrong size


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_cube_returns_first_in_fixed_order():
    """When dims are equal (cube), several turns fit; the first in a fixed order is returned."""
    # A cube: all sides equal
    dims = (100, 100, 100)
    oriented = (100, 100, 100)
    o = orientation_of(dims, oriented)
    # R0 is first in the fixed order
    assert o.label == "R0"
    assert o.perm == (0, 1, 2)


@pytest.mark.req("CFG-01", "DES-05")
def test_orientation_of_handles_floats_with_tolerance():
    """orientation_of compares floats with a small tolerance (1e-6)."""
    dims = (100.0, 80.0, 60.0)
    oriented = (100.0 + 1e-7, 80.0 - 1e-8, 60.0)  # tiny numerical error
    o = orientation_of(dims, oriented)
    assert o.label == "R0"
