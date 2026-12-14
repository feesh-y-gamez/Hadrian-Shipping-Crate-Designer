"""Tests for design/packaging.py (DES-17)."""

from __future__ import annotations

import pytest

from crate_designer.design.packaging import pack_part
from crate_designer.errors import DesignError
from crate_designer.model.order import Envelope, Part


def _part(mass, dims=(100.0, 80.0, 60.0), pid="X-1"):
    return Part(
        id=pid, name="n", material="m", mass_kg=mass, dimensions_mm=dims,
        model_path="x.glb", envelope=Envelope(l=dims[0], w=dims[1], h=dims[2]),
    )  # fmt: skip


@pytest.mark.req("DES-17")
def test_packed_sizes_and_areas_by_hand(settings_default):
    """wrap 10 mm/side, box wall 7 mm: inside 120x100x80, outer 134x114x94 (34 mm per axis).

    wrap area = 2 layers x 2(.12*.1 + .12*.08 + .1*.08) = 2 x 0.0592 = 0.1184 m2
    box area  = 2(.134*.114 + .134*.094 + .114*.094) = 0.077176 m2
    mass = 0.1184*0.05 + 0.077176*0.75 = 0.063802 kg
    """
    u = pack_part(_part(2.0), settings_default)
    assert u.envelope == (100.0, 80.0, 60.0)
    assert u.box_inside == (120.0, 100.0, 80.0)
    assert u.outer == (134.0, 114.0, 94.0)
    assert u.wrap_area_m2 == pytest.approx(0.1184, abs=1e-9)
    assert u.box_area_m2 == pytest.approx(0.0772, abs=1e-9)  # rounded to 4 places
    assert u.packaging_mass_kg == pytest.approx(0.064, abs=1e-9)
    assert u.part_mass_kg == 2.0 and u.part_id == "X-1"


@pytest.mark.req("DES-17")
def test_part_at_box_rating_is_accepted_and_over_is_rejected(settings_default):
    assert pack_part(_part(30.0), settings_default).part_mass_kg == 30.0  # box_max_part_kg = 30
    with pytest.raises(DesignError) as info:
        pack_part(_part(30.01, pid="HEAVY"), settings_default)
    assert info.value.rule == "DES-17" and info.value.part_id == "HEAVY"
    assert "30.01" in info.value.message


@pytest.mark.req("DES-17", "CFG-04")
def test_packaging_follows_configuration(settings_default, tmp_path):
    from tests.unit.helpers import settings_with

    s = settings_with(tmp_path, ("wrap_thickness_mm = 10 ", "wrap_thickness_mm = 20 "))
    assert pack_part(_part(2.0), s).outer == (154.0, 134.0, 114.0)  # 100 + 2*20 + 2*7 ...
