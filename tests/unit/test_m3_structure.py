"""Tests for design/structure.py (DES-01, 06, 07, 08, 09; prototype: no strength check = DES-10).

Ported from test_structure.py for M3 Layout. One test function per code function (Q-26).
"""

from __future__ import annotations

import pytest

from crate_designer.design import structure
from crate_designer.design.packer import Layout, Slot, Tier
from crate_designer.model.design import CutPiece

CATALOG = {"1x4", "2x4", "4x4", "4x6", "ply12", "ply18"}


def _layout(interior, nx=1, ny=1, unit=(100.0, 100.0, 100.0), gap=0.0):
    """Helper to create a minimal Layout for structure tests."""
    # Create slots for nx x ny grid
    slots = []
    for row in range(ny):
        for col in range(nx):
            slots.append(
                Slot(
                    index=row * nx + col,
                    size=unit,
                    x=25.0 + col * (unit[0] + gap),
                    y=25.0 + row * (unit[1] + gap),
                    z=38.0,
                    tier=0,
                )
            )
    tiers = [Tier(z0=38.0, height=unit[2], rows=ny, cols=nx)]
    return Layout(
        label="test",
        slots=tuple(slots),
        tiers=tuple(tiers),
        gap=gap,
        interior=interior,
        baseline_volume_mm3=1.0,
        waste_ratio=0.0,
    )


def _by_role(pieces):
    out: dict[str, list[CutPiece]] = {}
    for p in pieces:
        out.setdefault(p.role, []).append(p)
    return out


@pytest.mark.req("DES-09", "DES-08", "DES-06", "DES-07", "DES-01", "CFG-04")
def test_build(settings_default):
    """structure.build: crate structure from layout (all variants and boundary cases).

    Cases: 1=light crate by hand, 2=forklift crate (skid direction + boundary + warning),
    3=handholds only without forklift, 4=heavy blocking and hold-downs by hand,
    5=bearers scale with rows, 6=every member from catalog, 7=cleat labels unique,
    8=cleat spacing boundary.
    """
    # Case 1: Light crate by hand (interior 184x144x177 -> outer 246x206x264)
    pieces, outer, lift = structure.build(
        _layout((184.0, 144.0, 177.0)), False, False, settings_default
    )
    # outer = interior + 2x(panel 12 + cleat 19) per side;
    # height = runner 38 + deck 18 + 177 + 12 + 19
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

    # Case 2: Forklift crate (skid direction, boundary, warning)
    # 2a: interior 1000x600x300 -> outer 1062x662. 3 skids 89 thick, along-length
    # openings (662-267)/2 = 197.5 < 200, so skids run across width, forks from long
    # sides (1062-267)/2 = 397.5
    pieces2, outer2, lift2 = structure.build(
        _layout((1000.0, 600.0, 300.0)), False, True, settings_default
    )
    assert outer2 == (1062, 662, 489)  # height = skid 140 + deck 18 + 300 + 12 + 19
    skids = [p for p in pieces2 if p.role == "skid"]
    assert [(p.catalog_item, p.length_mm, p.qty) for p in skids] == [("4x6", 662, 3)]
    assert "398 mm wide" in lift2 or "397 mm wide" in lift2
    assert "both long sides" in lift2 and "WARNING" not in lift2
    assert not any(p.role == "runner" for p in pieces2)

    # 2b: opening along length = (out_w - 267) / 2. out_w=667 -> 200 mm (accepted, from ends)
    ends, _, lift_a = structure.build(
        _layout((1000.0, 605.0, 300.0)), False, True, settings_default
    )
    assert next(p for p in ends if p.role == "skid").length_mm == 1062  # skids along length
    assert "both ends" in lift_a and "200 mm wide" in lift_a

    # 2c: out_w=666 -> 199.5 mm (rejected, falls back to long sides)
    sides, _, lift_b = structure.build(
        _layout((1000.0, 604.0, 300.0)), False, True, settings_default
    )
    assert next(p for p in sides if p.role == "skid").length_mm == 666
    assert "both long sides" in lift_b

    # 2d: too small crate gets WARNING
    _, _, lift_c = structure.build(_layout((184.0, 144.0, 177.0)), False, True, settings_default)
    assert "WARNING" in lift_c

    # Case 3: Handholds only without forklift
    light, _, _ = structure.build(_layout((184.0, 144.0, 177.0)), False, False, settings_default)
    assert sum(p.qty for p in light if p.role == "handhold") == 2
    fork, _, _ = structure.build(_layout((1000.0, 600.0, 300.0)), False, True, settings_default)
    assert not any(p.role == "handhold" for p in fork)

    # Case 4: Heavy blocking and hold-downs by hand (2x1 heavy boxes, unit 300x200, gap 19)
    # group length 2x300+19 = 619
    # Blocking: ny+1 = 2 end-strips of 619+2x19 = 657; (nx+1)xny = 3 pieces of 200 (unit width)
    # Hold-downs: one per column (nx=2) of interior-width length 400
    lay = _layout((700.0, 400.0, 200.0), nx=2, ny=1, unit=(300.0, 200.0, 100.0), gap=19.0)
    pieces4, _, _ = structure.build(lay, True, False, settings_default)
    blocking = [(p.length_mm, p.qty, p.catalog_item) for p in pieces4 if p.role == "blocking"]
    assert blocking == [(657, 2, "1x4"), (200, 3, "1x4")]
    hold = [(p.length_mm, p.qty, p.catalog_item) for p in pieces4 if p.role == "hold_down"]
    assert hold == [(400, 2, "2x4")]

    # Case 5: Bearers scale with rows (bearers_per_row x rows)
    # 3 rows x bearers_per_row 2 = 6 bearers
    lay5 = _layout((500.0, 400.0, 200.0), nx=2, ny=3)
    pieces5, _, _ = structure.build(lay5, False, False, settings_default)
    bearers = [p for p in pieces5 if p.role == "floor_bearer"]
    assert [(p.length_mm, p.qty) for p in bearers] == [(500, 6)]

    # Case 6: Every member from catalog
    for heavy, fork in ((False, False), (True, True)):
        lay6 = _layout((1000.0, 600.0, 300.0), nx=2, unit=(300.0, 200.0, 100.0), gap=19.0)
        pieces6, _, _ = structure.build(lay6, heavy, fork, settings_default)
        assert {p.catalog_item for p in pieces6} <= CATALOG
        for p in pieces6:
            cat = settings_default.lumber(p.catalog_item)
            assert p.thickness_mm == cat.thickness_mm
            assert p.qty >= 1 and p.length_mm > 0 and p.width_mm > 0

    # Case 7: Cleat labels unique and sequential
    pieces7, _, _ = structure.build(_layout((1000.0, 600.0, 300.0)), False, False, settings_default)
    labels = [p.label for p in pieces7]
    assert len(labels) == len(set(labels))
    cleats = [p.label for p in pieces7 if p.label.startswith("C")]
    assert cleats == [f"C{i}" for i in range(1, len(cleats) + 1)]

    # Case 8: Cleat spacing boundary (wall length 610 -> ceil(610/610)+1 = 2 verticals; 611 -> 3)
    for interior_l, expected in ((586.0, 2), (587.0, 3)):
        pieces8, _, _ = structure.build(
            _layout((interior_l, 300.0, 100.0)), False, False, settings_default
        )
        side_cleats = [p for p in pieces8 if p.role == "wall_cleat" and p.length_mm == 50]
        # first 50 mm group: verticals x 2 panels
        assert side_cleats[0].qty == expected * 2, interior_l


@pytest.mark.req("DES-11")
def test_lumber_mass_and_volume(settings_default):
    """piece_volume_m3 and lumber_mass_kg: by hand, with role filter.

    Cases: 2x(1000x100x20 2x4) + 1x(2000x1000x12 ply12), volumes and masses match.
    """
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
    # a: 1000x100x20 x 2 = 0.002 m3 each -> 0.004 m3; b: 2000x1000x12 = 0.024 m3
    assert structure.piece_volume_m3([a, b]) == pytest.approx(0.004 + 0.024)
    assert structure.piece_volume_m3([a, b], {"y"}) == pytest.approx(0.024)
    assert structure.piece_volume_m3([a, b], set()) == 0
    # a: 0.004 m3 x 450 kg/m3 = 1.8 kg; b: 0.024 m3 x 550 = 13.2 kg
    assert structure.lumber_mass_kg([a], settings_default) == pytest.approx(1.8)
    assert structure.lumber_mass_kg([a, b], settings_default) == pytest.approx(1.8 + 13.2)


@pytest.mark.req("DES-08", "DES-09")
def test_base_height(settings_default):
    """base_height: runner thickness for handholds, skid width for forklift.

    Cases: False (38 mm runner), True (140 mm skid).
    """
    assert structure.base_height(settings_default, False) == 38  # 2x4 runner thickness
    assert structure.base_height(settings_default, True) == 140  # 4x6 on edge
