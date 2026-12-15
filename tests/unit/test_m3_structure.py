"""Tests for design/structure.py (DES-01, 06, 07, 08, 09; prototype: no strength check = DES-10).

Ported from test_structure.py for M3 Layout. One test function per code function (Q-26).
M4 CHANGE: test_build and test_lumber_mass_and_volume moved to test_m4_structure.py.
"""

from __future__ import annotations

import pytest

from crate_designer.design import structure


@pytest.mark.req("DES-08", "DES-09")
def test_base_height(settings_default):
    """base_height: runner thickness for handholds, skid width for forklift.

    Cases: False (38 mm runner), True (140 mm skid).
    """
    assert structure.base_height(settings_default, False) == 38  # 2x4 runner thickness
    assert structure.base_height(settings_default, True) == 140  # 4x6 on edge
