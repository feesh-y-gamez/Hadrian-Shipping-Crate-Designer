"""Tests for design/packaging.py (DES-17): part -> PackedUnit."""

from __future__ import annotations

import pytest

from crate_designer.config import load_settings
from crate_designer.design.packaging import pack_part
from crate_designer.errors import DesignError
from crate_designer.model.order import Envelope, Part


@pytest.mark.req("DES-17")
def test_pack_part():
    """Part -> PackedUnit: envelope + 2×wrap + 2×wall per axis; rejects if over box_max_part_kg.

    Cases: normal (100×80×60 -> 134×114×94), boundary at 30 kg, just over 30 kg fails with DES-17,
    surface area calculation for wrap and box.
    """
    settings = load_settings()

    # Case 1: normal part 100×80×60, mass 10 kg
    # inside = 100+2×10 = 120, 80+20 = 100, 60+20 = 80
    # outer = 120+2×7 = 134, 100+14 = 114, 80+14 = 94
    part = Part(
        id="P1",
        name="Normal part",
        material="steel",
        mass_kg=10.0,
        dimensions_mm=(100.0, 80.0, 60.0),
        model_path="none.glb",
        envelope=Envelope(l=100.0, w=80.0, h=60.0),
    )
    unit = pack_part(part, settings)
    assert unit.part_id == "P1"
    assert unit.envelope == (100.0, 80.0, 60.0)
    assert unit.box_inside == (120.0, 100.0, 80.0)
    assert unit.outer == (134.0, 114.0, 94.0)
    assert unit.part_mass_kg == 10.0
    # Wrap area: surface of inside × layers = 2×(120×100 + 120×80 + 100×80) × 2 / 1e6
    wrap_surf_m2 = 2 * (0.12 * 0.1 + 0.12 * 0.08 + 0.1 * 0.08)
    assert unit.wrap_area_m2 == pytest.approx(wrap_surf_m2 * 2, abs=1e-5)
    # Box area: surface of outer = 2×(134×114 + 134×94 + 114×94) / 1e6
    box_surf_m2 = 2 * (0.134 * 0.114 + 0.134 * 0.094 + 0.114 * 0.094)
    assert unit.box_area_m2 == pytest.approx(box_surf_m2, abs=1e-4)  # rounding in code

    # Case 2: boundary at 30 kg (box_max_part_kg default)
    part_30 = Part(
        id="P30",
        name="At limit",
        material="steel",
        mass_kg=30.0,
        dimensions_mm=(100.0, 80.0, 60.0),
        model_path="none.glb",
        envelope=Envelope(l=100.0, w=80.0, h=60.0),
    )
    unit_30 = pack_part(part_30, settings)
    assert unit_30.part_mass_kg == 30.0

    # Case 3: just over 30 kg fails with DES-17
    part_31 = Part(
        id="P31",
        name="Over limit",
        material="steel",
        mass_kg=30.1,
        dimensions_mm=(100.0, 80.0, 60.0),
        model_path="none.glb",
        envelope=Envelope(l=100.0, w=80.0, h=60.0),
    )
    with pytest.raises(DesignError) as info:
        pack_part(part_31, settings)
    assert info.value.part_id == "P31"
    assert info.value.rule == "DES-17"
    assert "30.1 kg" in info.value.message
    assert "over the box rating" in info.value.message
