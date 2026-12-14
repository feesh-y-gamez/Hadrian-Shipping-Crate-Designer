"""Tests for design/structure.py (DES-01, 06, 07, 08, 09; prototype: no strength check = DES-10)."""

from __future__ import annotations

import pytest

from crate_designer.design import structure
from crate_designer.design.packer import Grid
from crate_designer.model.design import CutPiece

CATALOG = {"1x4", "2x4", "4x4", "4x6", "ply12", "ply18"}


def _grid(interior, nx=1, ny=1, unit=(100.0, 100.0, 100.0), gap=0.0):
    return Grid(nx=nx, ny=ny, unit=unit, gap=gap, interior=interior, baseline_volume_mm3=1.0)


def _by_role(pieces):
    out: dict[str, list[CutPiece]] = {}
    for p in pieces:
        out.setdefault(p.role, []).append(p)
    return out


@pytest.mark.req("DES-09", "DES-06", "DES-01")
def test_light_crate_by_hand(settings_default):
    """Interior 184x144x177. Panel 12 + cleat 19 = 31 per side -> outer 246 x 206.
    Height = runner 38 + deck 18 + 177 + lid 12 + cleat 19 = 264.
    Counts worked from the layout rules."""
    pieces, outer, lift = structure.build(
        _grid((184.0, 144.0, 177.0)), False, False, settings_default
    )
    assert outer == (246, 206, 264)
    assert lift.startswith("Two-person lift")
    r = _by_role(pieces)
    assert "skid" not in r
    assert [(p.length_mm, p.qty) for p in r["runner"]] == [(246, 2)]
    assert [(p.length_mm, p.width_mm, p.qty) for p in r["floor_deck"]] == [(246, 206, 1)]
    assert [(p.length_mm, p.qty) for p in r["floor_bearer"]] == [(184, 2)]  # 2 per row x 1 row
    assert sorted((p.length_mm, p.width_mm, p.qty) for p in r["wall_panel"]) == [(208, 177, 2)]
    assert sorted((p.length_mm, p.width_mm, p.qty) for p in r["end_panel"]) == [(144, 177, 2)]
    assert [(p.length_mm, p.qty) for p in r["handhold"]] == [(144, 2)]  # min(300, width 144)
    assert [(p.length_mm, p.width_mm, p.qty) for p in r["lid"]] == [(246, 206, 1)]
    assert "blocking" not in r and "hold_down" not in r


@pytest.mark.req("DES-09")
def test_handholds_on_both_end_panels_not_with_forklift(settings_default):
    light, _, _ = structure.build(_grid((184.0, 144.0, 177.0)), False, False, settings_default)
    assert sum(p.qty for p in light if p.role == "handhold") == 2
    fork, _, _ = structure.build(_grid((1000.0, 600.0, 300.0)), False, True, settings_default)
    assert not any(p.role == "handhold" for p in fork)


@pytest.mark.req("DES-08")
def test_forklift_skids_across_width_when_ends_too_narrow(settings_default):
    """Interior 1000x600x300 -> outer 1062 x 662. 3 skids 89 thick:
    along-the-length skids would leave
    (662-267)/2 = 197.5 mm < 200, so skids run across the width and forks enter from the long sides
    ((1062-267)/2 = 397.5). Height = skid 140 + deck 18 + 300 + 12 + 19 = 489."""
    pieces, outer, lift = structure.build(
        _grid((1000.0, 600.0, 300.0)), False, True, settings_default
    )
    assert outer == (1062, 662, 489)
    skids = [p for p in pieces if p.role == "skid"]
    assert [(p.catalog_item, p.length_mm, p.qty) for p in skids] == [("4x6", 662, 3)]
    assert "398 mm wide" in lift or "397 mm wide" in lift
    assert "both long sides" in lift and "WARNING" not in lift
    assert not any(p.role == "runner" for p in pieces)


@pytest.mark.req("DES-08")
def test_forklift_skid_direction_boundary(settings_default):
    """Opening along the length = (out_w - 267) / 2. out_w = 667 gives exactly 200 mm (accepted,
    forks from both ends); out_w = 666 gives 199.5 (rejected, falls back to the long sides)."""
    ends, _, lift_a = structure.build(_grid((1000.0, 605.0, 300.0)), False, True, settings_default)
    assert next(p for p in ends if p.role == "skid").length_mm == 1062  # skids along the length
    assert "both ends" in lift_a and "200 mm wide" in lift_a
    sides, _, lift_b = structure.build(_grid((1000.0, 604.0, 300.0)), False, True, settings_default)
    assert next(p for p in sides if p.role == "skid").length_mm == 666
    assert "both long sides" in lift_b


@pytest.mark.req("DES-08")
def test_forklift_too_small_crate_gets_a_warning(settings_default):
    """Neither direction gives 200 mm: the design text says so rather than silently passing."""
    _, _, lift = structure.build(_grid((184.0, 144.0, 177.0)), False, True, settings_default)
    assert "WARNING" in lift


@pytest.mark.req("DES-07")
def test_heavy_blocking_and_hold_downs_by_hand(settings_default):
    """2 x 1 heavy boxes, unit 300 x 200, gap 19: group length 2*300+19 = 619.
    Blocking: ny+1 = 2 end-strips of 619+2*19 = 657; (nx+1)*ny = 3 pieces of 200 (unit width);
    hold-downs: one per column (nx = 2) of interior-width length 400."""
    g = _grid((700.0, 400.0, 200.0), nx=2, ny=1, unit=(300.0, 200.0, 100.0), gap=19.0)
    pieces, _, _ = structure.build(g, True, False, settings_default)
    blocking = [(p.length_mm, p.qty, p.catalog_item) for p in pieces if p.role == "blocking"]
    assert blocking == [(657, 2, "1x4"), (200, 3, "1x4")]
    hold = [(p.length_mm, p.qty, p.catalog_item) for p in pieces if p.role == "hold_down"]
    assert hold == [(400, 2, "2x4")]


@pytest.mark.req("DES-06")
def test_bearers_scale_with_rows(settings_default):
    """bearers_per_row = 2: 3 rows give 6 bearers, each as long as the interior."""
    g = _grid((500.0, 400.0, 200.0), nx=2, ny=3)
    pieces, _, _ = structure.build(g, False, False, settings_default)
    bearers = [p for p in pieces if p.role == "floor_bearer"]
    assert [(p.length_mm, p.qty) for p in bearers] == [(500, 6)]


@pytest.mark.req("DES-01")
def test_every_member_is_from_the_lumber_catalog(settings_default):
    for heavy, fork in ((False, False), (True, True)):
        g = _grid((1000.0, 600.0, 300.0), nx=2, unit=(300.0, 200.0, 100.0), gap=19.0)
        pieces, _, _ = structure.build(g, heavy, fork, settings_default)
        assert {p.catalog_item for p in pieces} <= CATALOG
        for p in pieces:
            cat = settings_default.lumber(p.catalog_item)
            assert p.thickness_mm == cat.thickness_mm
            assert p.qty >= 1 and p.length_mm > 0 and p.width_mm > 0


@pytest.mark.req("DES-01")
def test_cleat_labels_are_unique_and_sequential(settings_default):
    pieces, _, _ = structure.build(_grid((1000.0, 600.0, 300.0)), False, False, settings_default)
    labels = [p.label for p in pieces]
    assert len(labels) == len(set(labels))
    cleats = [p.label for p in pieces if p.label.startswith("C")]
    assert cleats == [f"C{i}" for i in range(1, len(cleats) + 1)]


@pytest.mark.req("DES-01", "CFG-04")
def test_cleat_spacing_boundary(settings_default):
    """Wall length 610 -> ceil(610/610)+1 = 2 verticals; 611 -> ceil = 2 -> 3 verticals."""
    # build directly for the two side lengths 610 (interior 586) and 611 (interior 587)
    for interior_l, expected in ((586.0, 2), (587.0, 3)):
        pieces, _, _ = structure.build(
            _grid((interior_l, 300.0, 100.0)), False, False, settings_default
        )
        side_cleats = [p for p in pieces if p.role == "wall_cleat" and p.length_mm == 50]
        # first 50 mm group belongs to the side panels: qty = verticals x 2 panels
        assert side_cleats[0].qty == expected * 2, interior_l


@pytest.mark.req("DES-11")
def test_lumber_mass_and_volume_by_hand(settings_default):
    """1000 x 100 x 20 mm x 2 of 2x4 (450 kg/m3): 0.002 m3 each -> 4e-3 m3, 1.8 kg.
    One ply12 piece 2000 x 1000 x 12 (550): 0.024 m3 -> 13.2 kg."""
    a = CutPiece(
        label="A1",
        role="x",
        catalog_item="2x4",
        length_mm=1000,
        width_mm=100,
        thickness_mm=20,
        qty=2,
    )
    b = CutPiece(
        label="B1",
        role="y",
        catalog_item="ply12",
        length_mm=2000,
        width_mm=1000,
        thickness_mm=12,
        qty=1,
    )
    assert structure.piece_volume_m3([a, b]) == pytest.approx(0.004 + 0.024)
    assert structure.piece_volume_m3([a, b], {"y"}) == pytest.approx(0.024)
    assert structure.piece_volume_m3([a, b], set()) == 0
    assert structure.lumber_mass_kg([a], settings_default) == pytest.approx(1.8)
    assert structure.lumber_mass_kg([a, b], settings_default) == pytest.approx(1.8 + 13.2)


@pytest.mark.req("DES-08", "DES-09")
def test_base_height_by_lift_type(settings_default):
    assert structure.base_height(settings_default, False) == 38  # 2x4 runner thickness
    assert structure.base_height(settings_default, True) == 140  # 4x6 on edge
