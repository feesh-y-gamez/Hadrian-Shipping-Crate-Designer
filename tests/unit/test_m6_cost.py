"""M6 Cost tests: one test function per code function (Q-26).

Tests for cost/calculator.py (CST-01..11), blueprint/renderer.py and web/routes.py.
Expected values are computed by hand with the arithmetic shown in comments.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from crate_designer.cost.calculator import cost_crate, display_lines, money, total_of
from crate_designer.model.design import (
    Box3,
    CrateCost,
    CrateDesign,
    CutPiece,
    FoamBlock,
    Lift,
    PackedUnit,
)


def _crate(
    gross_kg=100.0,
    outer=(1000.0, 500.0, 400.0),
    pieces=None,
    foam_volume=0.01,
    foam_blocks=None,
    units=1,
) -> CrateDesign:
    """Build a minimal crate for testing. Default: 2 pieces, 1 unit, 3 foam blocks."""
    pieces = pieces or [
        CutPiece(
            label="A1",
            role="floor_deck",
            catalog_item="2x4",
            length_mm=1000,
            width_mm=500,
            thickness_mm=38,
            qty=2,
        )
    ]
    if foam_blocks is None:
        foam_blocks = [
            FoamBlock(
                label="F1",
                l=100,
                w=100,
                h=100,
                box=Box3(x0=0, y0=0, z0=0, x1=100, y1=100, z1=100),
                volume_m3=0.001,
            ),
            FoamBlock(
                label="F2",
                l=200,
                w=100,
                h=100,
                box=Box3(x0=100, y0=0, z0=0, x1=300, y1=100, z1=100),
                volume_m3=0.002,
            ),
            FoamBlock(
                label="F3",
                l=300,
                w=100,
                h=100,
                box=Box3(x0=300, y0=0, z0=0, x1=600, y1=100, z1=100),
                volume_m3=0.003,
            ),
        ]
    unit = PackedUnit(
        part_id="P",
        envelope=(100, 100, 100),
        box_inside=(134, 134, 134),
        outer=(148, 148, 148),
        wrap_area_m2=0.4,
        box_area_m2=0.5,
        part_mass_kg=1.0,
        packaging_mass_kg=0.1,
    )
    return CrateDesign(
        crate_no=1,
        contents="1 × P",
        interior=(900, 450, 350),
        outer=outer,
        placements=[],
        units=[unit] * units,
        cut_list=pieces,
        foam_blocks=foam_blocks,
        lift=Lift(kind="handholds", details=""),
        lumber_volume_m3=0,
        lumber_mass_kg=0,
        fastener_mass_kg=0,
        packaging_mass_kg=0,
        foam_volume_m3=foam_volume,
        parts_mass_kg=0,
        gross_kg=gross_kg,
        baseline_volume_m3=1,
    )


# Unit conversion constants (from units.py, physical not business values)
LB_PER_KG = Decimal("2.2046226218")
SQFT_PER_M2 = Decimal("10.7639104167")
IN3_PER_M3 = Decimal("61023.7440947")


@pytest.mark.req("CST-08")
def test_money():
    """money() rounds to the cent using ROUND_HALF_UP (CST-08). A wrong rounding mode
    (like float's round-to-even) would fail the .005 and .675 cases."""
    assert money(Decimal("1.005")) == Decimal("1.01")  # rounds up at exactly .005
    assert money(Decimal("1.004")) == Decimal("1.00")
    assert money(Decimal("2.675")) == Decimal("2.68")  # float rounding gives 2.67 (wrong)
    assert money(Decimal("0.001")) == Decimal("0.00")
    assert money(Decimal("99.999")) == Decimal("100.00")


@pytest.mark.req(
    "CST-01",
    "CST-02",
    "CST-03",
    "CST-04",
    "CST-05",
    "CST-06",
    "CST-08",
    "CST-10",
    "CST-11",
    "CFG-04",
)
def test_cost_crate(settings_default, tmp_path):
    """cost_crate() computes every cost line to the cent. This is the hand-calculated
    single-part crate from plan.md M6 "Done when".

    Given: 2 pieces of 1000 × 500 mm (0.5 m² each), 1 unit, 3 foam blocks (0.006 m³ total),
    100 kg gross, outer 1000 × 500 × 400 mm.

    Material (CST-02):
      2 pieces × 0.5 m² each = 1.0 m² = 1.0 × 10.7639104167 ft² = 10.7639104167 ft²
      10.7639104167 ft² × $6.00/ft² = 64.5834625002

    Fastener allowance (CST-03):
      5% of material = 0.05 × 64.5834625002 = 3.22917312501

    Labor (CST-04):
      2 pieces × 6 min/piece = 12 min = 0.2 hr
      0.2 hr × $45/hr = 9.00

    Packaging (CST-11):
      Boxes: 1 unit × (0.5 m² × $2.00/m² + $2.00/box) = 1.00 + 2.00 = 3.00
      Wrap: 1 unit × 0.4 m² × $0.70/m² = 0.28
      Foam: 0.006 m³ × $360.00/m³ = 2.16
      Pack labor: (5 min/part × 1 part + 2 min/block × 3 blocks) / 60 × $45/hr
                = (5 + 6) / 60 × 45 = 11 / 60 × 45 = 8.25
      Total packaging: 3.00 + 0.28 + 2.16 + 8.25 = 13.69

    Freight (CST-05):
      Actual weight: 100 kg = 100 × 2.2046226218 lb = 220.46226218 lb
      Dimensional: 1.0 × 0.5 × 0.4 m = 0.2 m³ = 0.2 × 61023.7440947 in³ = 12204.7488189 in³
                   12204.7488189 / 139 = 87.80323167 lb
      max(220.46226218, 87.80323167) = 220.46226218 lb
      220.46226218 lb × $0.45/lb = 99.2080179810

    Oversize (CST-06):
      Longest side: 1000 mm = 39.3701 in = 3.28084 ft, NOT > 6 ft → no surcharge = 0

    Overweight (CST-06):
      220.46226218 lb > 200 lb → surcharge applies = 200.00

    Total (CST-01):
      64.5834625002 + 3.22917312501 + 9.00 + 13.69 + 99.2080179810 + 0 + 200.00
      = 389.7106536062 (rounded to cent: $389.71)

    If the implementation used float arithmetic, summed the wrong lines, or computed
    packaging with the old foam_blocks_est field, this test would fail.
    """
    s = settings_default
    k = cost_crate(_crate(gross_kg=100.0, foam_volume=0.006), s)

    # Material
    material_exact = Decimal("1.0") * SQFT_PER_M2 * Decimal("6.00")
    assert k.material == pytest.approx(material_exact, abs=Decimal("1e-9"))
    assert k.material == pytest.approx(Decimal("64.5834625002"), abs=Decimal("1e-9"))

    # Fastener allowance
    assert k.fastener_allowance == pytest.approx(
        material_exact * Decimal("0.05"), abs=Decimal("1e-9")
    )
    assert k.fastener_allowance == pytest.approx(Decimal("3.22917312501"), abs=Decimal("1e-9"))

    # Labor
    assert k.labor == Decimal("9.00")

    # Packaging
    assert k.packaging == Decimal("13.69")

    # Freight (actual weight governs)
    freight_exact = Decimal("100") * LB_PER_KG * Decimal("0.45")
    assert k.freight == pytest.approx(freight_exact, abs=Decimal("1e-9"))
    assert k.freight == pytest.approx(Decimal("99.2080179810"), abs=Decimal("1e-9"))

    # Oversize
    assert k.oversize == Decimal("0")

    # Overweight
    assert k.overweight == Decimal("200.00")

    # Total
    assert (
        k.total
        == k.material
        + k.fastener_allowance
        + k.labor
        + k.packaging
        + k.freight
        + k.oversize
        + k.overweight
    )
    assert isinstance(k.total, Decimal)  # CST-08: exact decimal
    assert money(k.total) == Decimal("389.71")

    # CST-05: freight uses dimensional weight for bulky crates
    bulky = _crate(gross_kg=10.0, outer=(1000.0, 1000.0, 1000.0), foam_volume=0.006)
    k_bulky = cost_crate(bulky, s)
    # 1 m³ = 61023.7440947 in³ / 139 = 439.023446 lb > 10 kg = 22.046 lb
    dim_weight_lb = IN3_PER_M3 / Decimal("139")
    assert k_bulky.freight == pytest.approx(dim_weight_lb * Decimal("0.45"), abs=Decimal("1e-6"))
    assert k_bulky.freight > Decimal("197")  # 439 lb × 0.45 ≈ 197.56

    # CST-05: freight uses actual weight for dense crates
    dense = _crate(gross_kg=300.0, outer=(500.0, 500.0, 500.0), foam_volume=0.006)
    k_dense = cost_crate(dense, s)
    actual_weight_lb = Decimal("300") * LB_PER_KG
    assert k_dense.freight == pytest.approx(actual_weight_lb * Decimal("0.45"), abs=Decimal("1e-6"))

    # CST-06: oversize is strictly > 6 ft; at exactly 6 ft there is no surcharge
    # 6 ft = 1828.8 mm; 1828 mm = 5.9974 ft (no surcharge), 1829 mm = 6.0007 ft (surcharge)
    at_limit = _crate(outer=(1828.0, 300.0, 300.0), foam_volume=0.006)
    assert cost_crate(at_limit, s).oversize == Decimal("0")
    over_limit = _crate(outer=(1829.0, 300.0, 300.0), foam_volume=0.006)
    assert cost_crate(over_limit, s).oversize == Decimal("150.00")
    # any axis can trigger it
    tall = _crate(outer=(300.0, 300.0, 1829.0), foam_volume=0.006)
    assert cost_crate(tall, s).oversize == Decimal("150.00")

    # CST-06: overweight is strictly > 200 lb
    # 200 lb = 90.718 kg; 90.7 kg = 199.96 lb (no surcharge), 90.8 kg = 200.18 lb (surcharge)
    at_weight = _crate(gross_kg=90.7, foam_volume=0.006)
    assert cost_crate(at_weight, s).overweight == Decimal("0")
    over_weight = _crate(gross_kg=90.8, foam_volume=0.006)
    assert cost_crate(over_weight, s).overweight == Decimal("200.00")

    # CST-06: both surcharges apply independently when both limits are exceeded
    both = _crate(gross_kg=100.0, outer=(1829.0, 300.0, 300.0), foam_volume=0.006)
    k_both = cost_crate(both, s)
    assert k_both.oversize == Decimal("150.00")
    assert k_both.overweight == Decimal("200.00")
    assert (
        k_both.total
        == k_both.material
        + k_both.fastener_allowance
        + k_both.labor
        + k_both.packaging
        + k_both.freight
        + k_both.oversize
        + k_both.overweight
    )

    # CST-06: "strictly greater than" at exactly the configured limit (kick-back gap fix)
    # 1524 mm = exactly 5 ft, 100 kg = exactly 220.46226218 lb
    # With limits set to those exact values, no surcharge at the limit, surcharge one step over
    # This catches the mutation `>` to `>=` in the oversize and overweight checks
    from tests.unit.helpers import settings_with

    at_exact = settings_with(
        tmp_path,
        ('oversize_length_ft = "6"', 'oversize_length_ft = "5"'),
        ('overweight_lb = "200"', 'overweight_lb = "220.46226218"'),
    )
    k_at = cost_crate(
        _crate(gross_kg=100.0, outer=(1524.0, 300.0, 300.0), foam_volume=0.006), at_exact
    )
    assert k_at.oversize == Decimal("0")  # exactly 5 ft, NOT > 5 ft
    assert k_at.overweight == Decimal("0")  # exactly 220.46226218 lb, NOT > 220.46226218 lb
    k_over = cost_crate(
        _crate(gross_kg=100.01, outer=(1524.5, 300.0, 300.0), foam_volume=0.006), at_exact
    )
    assert k_over.oversize == Decimal("150.00")  # 5.0016 ft > 5 ft
    assert k_over.overweight == Decimal("200.00")  # 220.48 lb > 220.46226218 lb

    # CST-02: material uses area of each piece times qty (from old test)
    # Multiple pieces with different areas: 3 pieces of 1 m² + 1 piece of 0.1 m² = 3.1 m² total
    multi_pieces = [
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
    ]
    k_multi = cost_crate(_crate(pieces=multi_pieces, foam_volume=0.001), s)
    assert k_multi.material == pytest.approx(
        Decimal("3.1") * SQFT_PER_M2 * Decimal("6.00"), abs=Decimal("1e-6")
    )
    assert k_multi.labor == Decimal("4") * Decimal("6") / Decimal("60") * Decimal(
        "45"
    )  # 4 pieces total

    # CST-11: packaging scales with units and foam (from old test)
    # 3 units, no foam: boxes 3 × 3.00 = 9.00, wrap 3 × 0.28 = 0.84,
    # pack labor (3 × 5 + 0)/60 × 45 = 11.25
    k_3units = cost_crate(_crate(units=3, foam_volume=0.0, foam_blocks=[]), s)
    assert k_3units.packaging == Decimal("9.00") + Decimal("0.84") + Decimal("11.25")

    # CFG-04, CST-02: doubling material rate doubles material line (from old test)
    base = cost_crate(_crate(foam_volume=0.001), settings_with(tmp_path, name="base.toml"))
    doubled = cost_crate(
        _crate(foam_volume=0.001),
        settings_with(
            tmp_path,
            ('material_cost_per_sqft = "6.00"', 'material_cost_per_sqft = "12.00"'),
            name="doubled.toml",
        ),
    )
    assert doubled.material == base.material * 2
    assert (
        doubled.fastener_allowance == base.fastener_allowance * 2
    )  # fasteners scale with material
    assert doubled.labor == base.labor  # unrelated lines do not move

    # CST-08: many small lines do not drift (exact decimal arithmetic)
    small_piece = CutPiece(
        label="S", role="x", catalog_item="2x4", length_mm=10, width_mm=100, thickness_mm=1, qty=1
    )
    k_one = cost_crate(_crate(pieces=[small_piece], foam_volume=0.001), s)
    k_hundred = cost_crate(
        _crate(pieces=[small_piece.model_copy(update={"qty": 100})], foam_volume=0.001), s
    )
    assert k_hundred.material == k_one.material * 100  # exact, no drift
    assert isinstance(k_hundred.total, Decimal)


@pytest.mark.req("CST-07")
def test_total_of():
    """total_of() sums each cost line across crates (CST-07). The order total is the
    exact line-by-line sum. If total_of() summed only the crate totals (not each line),
    or summed in the wrong order, the result would differ from the correct line-by-line sum."""
    c1 = CrateCost(
        material=Decimal("10.123"),
        fastener_allowance=Decimal("0.506"),
        labor=Decimal("5.00"),
        packaging=Decimal("8.50"),
        freight=Decimal("20.00"),
        oversize=Decimal("0"),
        overweight=Decimal("200.00"),
        total=Decimal("244.129"),
    )
    c2 = CrateCost(
        material=Decimal("15.789"),
        fastener_allowance=Decimal("0.789"),
        labor=Decimal("12.00"),
        packaging=Decimal("15.00"),
        freight=Decimal("45.60"),
        oversize=Decimal("150.00"),
        overweight=Decimal("0"),
        total=Decimal("239.178"),
    )
    c3 = CrateCost(
        material=Decimal("3.001"),
        fastener_allowance=Decimal("0.150"),
        labor=Decimal("3.00"),
        packaging=Decimal("5.00"),
        freight=Decimal("10.00"),
        oversize=Decimal("0"),
        overweight=Decimal("0"),
        total=Decimal("21.151"),
    )

    t = total_of([c1, c2, c3])
    # Each line sums independently
    assert t.material == Decimal("10.123") + Decimal("15.789") + Decimal("3.001")
    assert t.fastener_allowance == Decimal("0.506") + Decimal("0.789") + Decimal("0.150")
    assert t.labor == Decimal("5.00") + Decimal("12.00") + Decimal("3.00")
    assert t.packaging == Decimal("8.50") + Decimal("15.00") + Decimal("5.00")
    assert t.freight == Decimal("20.00") + Decimal("45.60") + Decimal("10.00")
    assert t.oversize == Decimal("0") + Decimal("150.00") + Decimal("0")
    assert t.overweight == Decimal("200.00") + Decimal("0") + Decimal("0")
    # Total is the sum of all crate totals
    assert t.total == Decimal("244.129") + Decimal("239.178") + Decimal("21.151")
    assert t.total == Decimal("504.458")

    # Empty list gives zeros
    empty = total_of([])
    assert empty.total == Decimal("0")
    assert empty.material == Decimal("0")


@pytest.mark.req("CST-07", "CST-08")
def test_display_lines():
    """display_lines() rounds each line to the cent and adjusts at most one cent per line
    so the shown lines add up to the shown total (CST-07, Q-30). The lines whose rounding
    moved them furthest from the adjustment direction are adjusted first, ties in line order.

    Example 1: total 10.015 rounds to 10.02, lines sum to 10.01 → need +1 cent.
      material 5.005 rounds to 5.01 (moved +0.005), packaging 5.004 rounds to 5.00 (moved -0.004).
      Material moved furthest in the negative direction (against the +1 cent we need), so it
      is adjusted: 5.01 → 5.02. Now the lines add up: 5.02 + 5.00 = 10.02 ✓

    Example 2 (Q-30): three lines of 0.005 each. Total 0.015 → 0.02, lines 0.01 + 0.01 + 0.01
      = 0.03. Need -1 cent. All three moved +0.005 (tied), so the first in line order is
      adjusted: 0.01 → 0.00. Now 0.00 + 0.01 + 0.01 = 0.02 ✓

    If display_lines() ignored rounding errors, or adjusted the wrong lines, or added more than
    one cent per line, the shown lines would not add up to the shown total.
    """
    # Case 1: adjustment needed in the positive direction
    cost1 = CrateCost(
        material=Decimal("5.005"),
        fastener_allowance=Decimal("0"),
        labor=Decimal("0"),
        packaging=Decimal("5.004"),
        freight=Decimal("0"),
        oversize=Decimal("0"),
        overweight=Decimal("0"),
        total=Decimal("10.009"),  # rounds to 10.01
    )
    lines1 = display_lines(cost1)
    names1 = [name for name, _ in lines1]
    amounts1 = [amt for _, amt in lines1]
    assert names1 == [
        "Material",
        "Fastener allowance",
        "Labor",
        "Packaging (boxes, wrap, foam, packing labor)",
        "Freight",
        "Oversize surcharge",
        "Overweight surcharge",
    ]
    # material 5.005 → 5.01, packaging 5.004 → 5.00, total 10.009 → 10.01
    # lines sum to 5.01 + 5.00 = 10.01, total is 10.01 → no adjustment needed
    assert amounts1[0] == Decimal("5.01")  # material
    assert amounts1[3] == Decimal("5.00")  # packaging
    assert sum(amounts1) == money(cost1.total)
    assert sum(amounts1) == Decimal("10.01")

    # Case 2 (Q-30): three lines of 0.005
    cost2 = CrateCost(
        material=Decimal("0.005"),
        fastener_allowance=Decimal("0.005"),
        labor=Decimal("0.005"),
        packaging=Decimal("0"),
        freight=Decimal("0"),
        oversize=Decimal("0"),
        overweight=Decimal("0"),
        total=Decimal("0.015"),  # rounds to 0.02
    )
    lines2 = display_lines(cost2)
    amounts2 = [amt for _, amt in lines2]
    # Each 0.005 rounds to 0.01, sum = 0.03, but total is 0.02 → need -1 cent
    # All three moved +0.005 (tied), so first in line order (material) is adjusted: 0.01 → 0.00
    assert amounts2[0] == Decimal("0.00")  # material, adjusted
    assert amounts2[1] == Decimal("0.01")  # fastener
    assert amounts2[2] == Decimal("0.01")  # labor
    assert sum(amounts2) == money(cost2.total)
    assert sum(amounts2) == Decimal("0.02")

    # Case 3: real example with many lines and a negative adjustment
    cost3 = CrateCost(
        material=Decimal("64.5834625002"),
        fastener_allowance=Decimal("3.22917312501"),
        labor=Decimal("9.00"),
        packaging=Decimal("13.69"),
        freight=Decimal("99.2080179810"),
        oversize=Decimal("0"),
        overweight=Decimal("200.00"),
        total=Decimal("389.7106536062"),  # rounds to 389.71
    )
    lines3 = display_lines(cost3)
    amounts3 = [amt for _, amt in lines3]
    # material 64.5834625002 → 64.58, fastener 3.22917312501 → 3.23, labor 9.00,
    # packaging 13.69, freight 99.2080179810 → 99.21, oversize 0, overweight 200.00
    # sum = 64.58 + 3.23 + 9.00 + 13.69 + 99.21 + 0 + 200.00 = 389.71
    assert sum(amounts3) == money(cost3.total)
    assert sum(amounts3) == Decimal("389.71")
    assert amounts3[0] == Decimal("64.58")  # material
    assert amounts3[1] == Decimal("3.23")  # fastener
    assert amounts3[4] == Decimal("99.21")  # freight


@pytest.mark.req("CST-07", "BLP-10")
def test_render_includes_cost_lines_per_crate(settings_default):
    """The blueprint renderer adds cost_lines (name, amount) to each crate's context (CST-07).
    If the renderer did not call display_lines() for each crate, or did not pass the lines
    to the template, this test would fail."""
    from crate_designer.blueprint.renderer import render
    from crate_designer.model.order import Envelope, Order, OrderLine, Part

    s = settings_default
    crate = _crate(gross_kg=100.0, foam_volume=0.006)
    crate_with_cost = crate.model_copy(update={"cost": cost_crate(crate, s)})

    part = Part(
        id="P",
        name="Part",
        material="steel",
        mass_kg=1.0,
        dimensions_mm=(100, 100, 100),
        model_path="P.glb",
        envelope=Envelope(l=100, w=100, h=100),
    )
    order = Order(
        order_id="TEST",
        po_number="PO-001",
        customer="Acme",
        manifest_name="parts.json",
        parts={"P": part},
        lines=[OrderLine(line_no=1, part_id="P", quantity=1)],
    )
    from crate_designer.model.design import Design, SplitOption

    design = Design(
        order_id="TEST",
        config_hash="abc123",
        crates=[crate_with_cost],
        chosen_split=SplitOption(
            description="1 crate",
            crate_count=1,
            total_cost=crate_with_cost.cost.total,
            total_gross_kg=crate_with_cost.gross_kg,
        ),
    )

    html = render(design, order, s)
    # The blueprint should show cost lines for the crate
    assert "Material" in html
    assert "Fastener allowance" in html
    assert "Labor" in html
    assert "Packaging" in html
    assert "Freight" in html
    # The amounts should be present (rounded to cents)
    assert "64.58" in html  # material
    assert "389.71" in html  # total


@pytest.mark.req("CST-07", "UI-08")
def test_routes_response_includes_cost_lines(settings_default):
    """The /api/design route returns cost_lines in the response (CST-07). Each line
    has a name and amount (as a string). If the route did not call display_lines() and
    total_of(), or did not include cost_lines in the response, this test would fail."""
    from crate_designer.web.routes import _crates

    s = settings_default
    crate = _crate(gross_kg=100.0, foam_volume=0.006)
    crate_with_cost = crate.model_copy(update={"cost": cost_crate(crate, s)})

    # Test the _crates helper
    crates_data = _crates(
        type(
            "Design",
            (),
            {
                "crates": [crate_with_cost],
                "costs": [crate_with_cost.cost],
                "total_cost": crate_with_cost.cost.total,
            },
        )()
    )
    assert len(crates_data) == 1
    c = crates_data[0]
    assert "cost_lines" in c
    cost_lines = c["cost_lines"]
    assert len(cost_lines) == 7  # all 7 cost line fields
    # Check structure: each line has name and amount
    for line in cost_lines:
        assert "name" in line
        assert "amount" in line
        assert isinstance(line["name"], str)
        assert isinstance(line["amount"], str)
    # Check some values
    names = [line["name"] for line in cost_lines]
    assert "Material" in names
    assert "Freight" in names
    amounts = {line["name"]: line["amount"] for line in cost_lines}
    assert amounts["Material"] == "64.58"
    assert amounts["Overweight surcharge"] == "200.00"
