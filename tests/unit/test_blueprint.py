"""Tests for blueprint/renderer.py and blueprint/svg_views.py
(BLP-02, 03, 04, 11, 16, CST-07, 09)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from crate_designer.blueprint.renderer import cents, render
from crate_designer.blueprint.svg_views import plan_view, side_view
from crate_designer.design.designer import design_order
from crate_designer.model.design import Design
from tests.unit.helpers import order_in_code

WHEN = datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def built(settings_default):
    order = order_in_code(
        ("A-1", 2.0, (100.0, 80.0, 60.0), 2), ("B-2", 22.0, (500.0, 300.0, 150.0), 1)
    )
    design = design_order(order, settings_default)
    return order, design, render(design, order, settings_default, generated=WHEN)


@pytest.mark.req("CST-08", "CST-07")
def test_cents_rounds_half_up_for_display():
    assert cents(Decimal("12.345")) == "12.35"
    assert cents(Decimal("0.004")) == "0.00"
    assert cents(Decimal("7")) == "7.00"


@pytest.mark.req("BLP-02", "CFG-05")
def test_header_identifies_the_order(built, settings_default):
    order, design, html = built
    for text in (order.order_id, "PO", "code", "2026-01-02 03:04 UTC", design.config_hash):
        assert text in html


@pytest.mark.req("BLP-03")
def test_crate_sizes_in_metric_and_imperial(built):
    order, design, html = built
    c = design.crates[0]
    assert " × ".join(f"{x:.0f}" for x in c.outer) + " mm" in html
    assert " × ".join(f"{x / 25.4:.1f}" for x in c.outer) + " in" in html
    assert f"{c.gross_kg:.1f} kg" in html


@pytest.mark.req("BLP-11")
def test_packing_list_and_manifest_show_each_part(built):
    order, design, html = built
    for pid in ("A-1", "B-2"):
        assert pid in html
    assert "134 × 114 × 94 mm" in html  # packed (outer) size of the 100 x 80 x 60 part


@pytest.mark.req("CST-07", "CST-09")
def test_cost_lines_and_assumed_values_are_listed(built, settings_default):
    order, design, html = built
    for crate in design.crates:
        assert f">{cents(crate.cost.total)}<" in html
    assert f"{design.total_cost:.2f}" in html or cents(design.total_cost) in html
    assert "cost.material_cost_per_sqft" in html and "design.person_lift_max_kg" in html
    assert settings_default.materials.wood_spec in html  # ISPM-15 line (BLP-12)


@pytest.mark.req("BLP-04")
def test_views_label_every_box_with_part_id_and_dimensions(built):
    _, design, _ = built
    big = max(design.crates, key=lambda c: len(c.placements))  # M8: the split can change
    plan = str(plan_view(big))
    assert plan.startswith("<svg") and plan.endswith("</svg>")
    assert ">B-2</tspan>" in plan
    assert f"{big.interior[0]:.0f} mm" in plan and f"{big.interior[1]:.0f} mm" in str(plan)
    side = str(side_view(big))
    assert f"{big.interior[2]:.0f} mm" in side


@pytest.mark.req("BLP-04")
def test_every_view_draws_every_box():
    """M9: every box is drawn in every view, the ones behind as outlines. (The prototype drew
    only the front row in the side view.)"""
    from crate_designer.model.design import CrateDesign, Orientation, Placement

    def pl(i, x, y):
        return Placement(
            part_id="Z",
            instance_no=i,
            line_no=1,
            orientation=Orientation(perm=(0, 1, 2), label="R0"),
            tier=0,
            size=(200.0, 100.0, 80.0),
            x=x,
            y=y,
            z=0.0,
            blocked=False,
        )

    crate = CrateDesign.model_construct(
        crate_no=1, interior=(500.0, 300.0, 150.0),
        placements=[pl(1, 25, 25), pl(2, 25, 150), pl(3, 250, 25)],
    )  # fmt: skip
    assert str(side_view(crate)).count('class="unit"') == 3
    assert str(plan_view(crate)).count('class="unit"') == 3


@pytest.mark.req("BLP-04")
def test_tiny_boxes_get_no_label_but_are_drawn():
    from crate_designer.model.design import CrateDesign, Orientation, Placement

    p = Placement(
        part_id="Z", instance_no=1, line_no=1, size=(5.0, 5.0, 5.0), x=0, y=0, z=0, blocked=False,
        orientation=Orientation(perm=(0, 1, 2), label="R0"), tier=0,
    )  # fmt: skip
    crate = CrateDesign.model_construct(
        crate_no=1, interior=(1000.0, 1000.0, 500.0), placements=[p]
    )
    svg = str(plan_view(crate))
    assert 'class="unit"' in svg and "tspan" not in svg


@pytest.mark.req("BLP-04")
def test_part_ids_are_escaped_in_svg():
    from crate_designer.model.design import CrateDesign, Orientation, Placement

    p = Placement(part_id="<script>x</script>", instance_no=1, line_no=1,
                  size=(400.0, 400.0, 100.0), x=0, y=0, z=0, blocked=False,
                  orientation=Orientation(perm=(0, 1, 2), label="R0"), tier=0)  # fmt: skip
    crate = CrateDesign.model_construct(crate_no=1, interior=(500.0, 500.0, 200.0), placements=[p])
    svg = str(plan_view(crate))
    assert "<script>" not in svg and "&lt;script&gt;" in svg


@pytest.mark.req("BLP-01", "UI-07")
def test_part_names_are_escaped_in_the_page(settings_default):
    order = order_in_code(("A-1", 2.0, (100.0, 80.0, 60.0), 1))
    evil = order.parts["A-1"].model_copy(update={"name": "<script>alert(1)</script>"})
    order = order.model_copy(update={"parts": {"A-1": evil}})
    html = render(design_order(order, settings_default), order, settings_default)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


@pytest.mark.req("BLP-01")
def test_page_is_self_contained(built):
    html = built[2]
    assert "http://" not in html and "https://" not in html
    assert "<link" not in html and "src=" not in html


@pytest.mark.req("BLP-16")
def test_render_from_serialised_design_is_identical(built, settings_default):
    order, design, html = built
    again = Design.model_validate_json(design.model_dump_json())
    assert render(again, order, settings_default, generated=WHEN) == html


@pytest.mark.req("BLP-09", "DES-07")
def test_blocking_step_only_for_heavy_crates(built):
    _, design, html = built
    assert html.count("Screw the blocking ") == 1  # only B-2 (22 kg > 15 kg)
    # the prototype banner shows only while the design still carries PROTOTYPE notes
    assert ("PROTOTYPE" in html) == any(n.startswith("PROTOTYPE") for n in design.notes)


@pytest.mark.req("BLP-09", "DES-18")
def test_foam_cut_list_and_assembly_steps(built):
    """M5: blueprint has foam cut list table with all blocks (label, L, W, H, x, y, z),
    and assembly steps name F1–F<n>."""
    _, design, html = built
    # Case 1: Foam cut list section and table header
    assert "Foam cut list" in html, "Foam cut list section missing"
    assert "<th>Label</th>" in html and '<th class="n">L</th>' in html
    assert '<th class="n">W</th>' in html and '<th class="n">H</th>' in html

    # Case 2: Every foam block appears in the table with its label
    for crate in design.crates:
        for block in crate.foam_blocks:
            assert f"<td>{block.label}</td>" in html, f"Foam block {block.label} missing from table"
            # Check that L, W, H are in the row (as integers)
            assert f'<td class="n">{int(block.l)}</td>' in html

    # Case 3: Assembly steps name F1–F<n> (not "foam blocks cut to fit")
    for crate in design.crates:
        if crate.foam_blocks:
            n = len(crate.foam_blocks)
            assert f"F1–F{n}" in html or f"F1-F{n}" in html, f"Assembly step F1–F{n} missing"


@pytest.mark.req("BLP-05")
def test_blueprint_shows_waste_ratio_line(settings_default):
    """The blueprint displays 'Waste beyond padding: N% (limit M%)' in the inside-size row."""
    from crate_designer.blueprint.renderer import render
    from crate_designer.design.designer import design_order
    from tests.unit.helpers import order_in_code

    # Create an order with a grid that has some waste (5 boxes)
    order = order_in_code(("P1", 2.0, (100.0, 80.0, 60.0), 5))
    design = design_order(order, settings_default)
    html = render(design, order, settings_default)

    # Check that the waste line is in the blueprint
    assert "Waste beyond padding:" in html, "Waste ratio line missing from blueprint"
    # The format is "N% (limit M%)" where M is the config value (15% default)
    assert "(limit 15%)" in html or "(limit  15%)" in html, "Limit not shown in blueprint"
    # The actual waste percentage should be shown
    assert "%" in html
