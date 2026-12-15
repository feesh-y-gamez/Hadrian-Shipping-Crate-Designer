"""Tests for cost/calculator.py (CST-01..06, 08, 10, 11). Expected values are computed by hand."""

from __future__ import annotations

from decimal import Decimal

import pytest

from crate_designer.cost.calculator import cost_crate, money
from crate_designer.model.design import CrateDesign, CutPiece, Lift, PackedUnit

LB = Decimal("2.2046226218")
SQFT = Decimal("10.7639104167")
IN3 = Decimal("61023.7440947")


def _crate(gross_kg=100.0, outer=(1000.0, 500.0, 400.0), pieces=None, foam=0.01, blocks=3, units=1):
    pieces = pieces or [
        CutPiece(label="A1", role="x", catalog_item="2x4", length_mm=1000, width_mm=500,
                 thickness_mm=38, qty=2)
    ]  # fmt: skip
    unit = PackedUnit(
        part_id="P", envelope=(1, 1, 1), box_inside=(1, 1, 1), outer=(1, 1, 1),
        wrap_area_m2=0.4, box_area_m2=0.5, part_mass_kg=1.0, packaging_mass_kg=0.1,
    )  # fmt: skip
    from crate_designer.model.design import Box3, FoamBlock

    # Create foam blocks with total volume = foam; each block gets equal volume
    foam_blocks = [
        FoamBlock(
            label=f"F{i+1}", l=100, w=100, h=100,
            box=Box3(x0=0, y0=0, z0=0, x1=100, y1=100, z1=100),
            volume_m3=foam / blocks
        )
        for i in range(blocks)
    ]  # fmt: skip
    return CrateDesign(
        crate_no=1, contents="c", interior=(1, 1, 1), outer=outer, placements=[],
        units=[unit] * units, cut_list=pieces, lift=Lift(kind="handholds", details=""),
        lumber_volume_m3=0, lumber_mass_kg=0, fastener_mass_kg=0,
        packaging_mass_kg=0, foam_volume_m3=foam, foam_blocks=foam_blocks, parts_mass_kg=0,
        gross_kg=gross_kg, baseline_volume_m3=1,
    )  # fmt: skip


@pytest.mark.req("CST-01", "CST-02", "CST-03", "CST-04", "CST-05", "CST-06", "CST-10", "CST-11")
def test_single_crate_matches_hand_calculation(settings_default):
    """2 pieces of 1000 x 500 mm (0.5 m2 each), 1 box unit, foam 0.01 m3 in 3 blocks, 100 kg.

    material  = 2 x 0.5 m2 x 10.7639104167 sqft/m2 x $6.00           = 64.5834625002
    fastener  = 5 % of material                                      =  3.22917312501
    labor     = 2 pieces x 6 min / 60 x $45                          =  9
    packaging = box 0.5 x 2.00 + 2.00 = 3.00; wrap 0.4 x 0.70 = 0.28; foam 0.01 x 360 = 3.60;
                pack labor (5 min x 1 part + 2 min x 3 blocks)/60 x 45 = 8.25   -> 15.13
    freight   = max(100 kg = 220.46226218 lb, 0.2 m3 = 12204.74 in3 / 139 = 87.8) x 0.45 = 99.208...
    oversize  = 1000 mm = 3.28 ft, not > 6 ft                        = 0
    overweight= 220.46 lb > 200 lb                                   = 200
    """
    k = cost_crate(_crate(), settings_default)
    material = Decimal(2) * Decimal("0.5") * SQFT * Decimal("6.00")
    assert k.material == pytest.approx(material, abs=Decimal("1e-6"))
    assert k.fastener_allowance == pytest.approx(material * Decimal("0.05"), abs=Decimal("1e-6"))
    assert k.labor == Decimal("9")
    assert k.packaging == Decimal("15.13")
    assert k.freight == pytest.approx(Decimal(100) * LB * Decimal("0.45"), abs=Decimal("1e-6"))
    assert k.oversize == 0
    assert k.overweight == Decimal("200.00")
    assert (
        k.total
        == k.material + k.fastener_allowance + k.labor + k.packaging + k.freight + k.overweight
    )
    assert money(k.total) == Decimal("391.15")  # 64.58+3.23+9+15.13+99.21+200 = 391.15


@pytest.mark.req("CST-02")
def test_material_uses_area_of_each_piece_times_qty(settings_default):
    pieces = [
        CutPiece(
            label="A",
            role="x",
            catalog_item="2x4",
            length_mm=1000,
            width_mm=1000,
            thickness_mm=1,
            qty=3,
        ),
        CutPiece(
            label="B",
            role="x",
            catalog_item="2x4",
            length_mm=500,
            width_mm=200,
            thickness_mm=1,
            qty=1,
        ),
    ]  # 3 m2 + 0.1 m2
    k = cost_crate(_crate(pieces=pieces), settings_default)
    assert k.material == pytest.approx(Decimal("3.1") * SQFT * 6, abs=Decimal("1e-6"))
    assert k.labor == Decimal(4) * 6 / 60 * 45  # pieces = sum of qty = 4 -> $18


@pytest.mark.req("CST-05")
def test_freight_uses_dimensional_weight_for_bulky_crate(settings_default):
    """10 kg = 22.05 lb but 1 m3 = 61023.74 in3 / 139 = 439.0 lb governs."""
    k = cost_crate(_crate(gross_kg=10.0, outer=(1000.0, 1000.0, 1000.0)), settings_default)
    assert k.freight == pytest.approx(IN3 / 139 * Decimal("0.45"), abs=Decimal("1e-6"))
    assert k.freight > Decimal("197")  # 439.0 lb x 0.45


@pytest.mark.req("CST-05")
def test_freight_uses_actual_weight_for_dense_crate(settings_default):
    k = cost_crate(_crate(gross_kg=300.0, outer=(500.0, 500.0, 500.0)), settings_default)
    assert k.freight == pytest.approx(Decimal(300) * LB * Decimal("0.45"), abs=Decimal("1e-6"))


@pytest.mark.req("CST-06")
def test_oversize_is_strictly_greater_than_six_feet(settings_default):
    """6 ft = 1828.8 mm. 1828 mm is under, 1829 mm is over."""
    assert cost_crate(_crate(outer=(1828.0, 300.0, 300.0)), settings_default).oversize == 0
    assert cost_crate(_crate(outer=(1829.0, 300.0, 300.0)), settings_default).oversize == Decimal(
        "150.00"
    )
    # the longest side counts, whichever axis it is on
    assert cost_crate(_crate(outer=(300.0, 300.0, 1829.0)), settings_default).oversize == Decimal(
        "150.00"
    )


@pytest.mark.req("CST-06")
def test_overweight_is_strictly_greater_than_200_lb(settings_default):
    """200 lb = 90.718 kg. 90.7 kg = 199.96 lb (no surcharge); 90.8 kg = 200.18 lb (surcharge)."""
    assert cost_crate(_crate(gross_kg=90.7), settings_default).overweight == 0
    assert cost_crate(_crate(gross_kg=90.8), settings_default).overweight == Decimal("200.00")


@pytest.mark.req("CST-11")
def test_packaging_scales_with_units_and_foam(settings_default):
    """3 units: boxes 3 x 3.00 = 9.00, wrap 3 x 0.28 = 0.84, foam 0;
    pack labor (3 x 5 + 0)/60 x 45 = 11.25."""
    k = cost_crate(_crate(units=3, foam=0.0, blocks=0), settings_default)
    assert k.packaging == Decimal("9.00") + Decimal("0.84") + Decimal("11.25")


@pytest.mark.req("CST-08")
def test_costs_are_exact_decimals_and_display_rounding_is_half_up():
    assert money(Decimal("1.005")) == Decimal("1.01")
    assert money(Decimal("1.004")) == Decimal("1.00")
    assert money(Decimal("2.675")) == Decimal("2.68")  # float rounding would give 2.67


@pytest.mark.req("CST-08")
def test_many_small_lines_do_not_drift(settings_default):
    """100 pieces of 0.001 m2 each: the sum equals the exact decimal, not a float approximation."""
    piece = CutPiece(
        label="A", role="x", catalog_item="2x4", length_mm=10, width_mm=100, thickness_mm=1, qty=1
    )
    k_one = cost_crate(_crate(pieces=[piece]), settings_default)
    k_many = cost_crate(_crate(pieces=[piece.model_copy(update={"qty": 100})]), settings_default)
    assert k_many.material == k_one.material * 100
    assert isinstance(k_many.total, Decimal)


@pytest.mark.req("CFG-04", "CST-02")
def test_doubling_material_rate_doubles_material_line(tmp_path):
    from tests.unit.helpers import settings_with

    base = cost_crate(_crate(), settings_with(tmp_path, name="a.toml"))
    dbl = cost_crate(
        _crate(),
        settings_with(
            tmp_path, ('material_cost_per_sqft = "6.00"', 'material_cost_per_sqft = "12.00"')
        ),
    )
    assert dbl.material == base.material * 2
    assert dbl.fastener_allowance == base.fastener_allowance * 2
    assert dbl.labor == base.labor  # unrelated lines do not move


@pytest.mark.req("CST-06", "CFG-04")
def test_surcharges_at_exactly_the_configured_limit_do_not_apply(tmp_path):
    """Strictly greater than: 1524 mm is exactly 5 ft, 100 kg is exactly 220.46226218 lb.

    With the limits set to those exact values there is no surcharge; one step over, there is.
    """
    from tests.unit.helpers import settings_with

    at = settings_with(
        tmp_path,
        ('oversize_length_ft = "6"', 'oversize_length_ft = "5"'),
        ('overweight_lb = "200"', 'overweight_lb = "220.46226218"'),
    )
    k = cost_crate(_crate(gross_kg=100.0, outer=(1524.0, 300.0, 300.0)), at)
    assert k.oversize == 0 and k.overweight == 0
    over = cost_crate(_crate(gross_kg=100.01, outer=(1524.5, 300.0, 300.0)), at)
    assert over.oversize == Decimal("150.00") and over.overweight == Decimal("200.00")
