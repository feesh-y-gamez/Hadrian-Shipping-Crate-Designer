"""Tests for M9 Blueprint: renderer.py helpers and svg_views.py complete API (BLP-04, BLP-05,
BLP-07, BLP-08, BLP-09, BLP-11, SPL-06).

One test function per code function (Q-26), cases parametrized within each test.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from crate_designer.blueprint.renderer import (
    assembly_steps,
    compress,
    cut_rows,
    lifting,
    packing_rows,
    securing_rows,
    split_rationale,
    wood_rows,
)
from crate_designer.blueprint.svg_views import crate_views, front_view, label_key
from crate_designer.design.designer import design_order
from crate_designer.model.design import Box3, Member, SplitOption
from tests.unit.helpers import order_in_code


@pytest.fixture(scope="module")
def sample_design(settings_default):
    """A design with several part IDs, order lines, a light and a heavy crate (runners and skids),
    and alternatives for split_rationale. Design once per session to save time."""
    # Light crate: 2 kg each, stays under 23 kg person-lift limit → runners
    # Heavy crate: 22 kg each × 2, over 23 kg → skids
    # Mixed part IDs to test packing_rows grouping
    order = order_in_code(
        ("A-1", 2.0, (100.0, 80.0, 60.0), 3),  # line 1: 3 units of A-1
        ("B-2", 22.0, (500.0, 300.0, 150.0), 2),  # line 2: 2 units of B-2
        ("A-1", 2.0, (100.0, 80.0, 60.0), 2),  # line 3: 2 more of A-1 (different line)
    )
    return order, design_order(order, settings_default)


@pytest.fixture(scope="module")
def two_tier_design(settings_default):
    """A two-tier crate to test assembly_steps for upper tiers."""
    # 8 boxes: forces a 2×4 layout in two tiers
    order = order_in_code(("T-1", 5.0, (400.0, 400.0, 300.0), 8))
    return order, design_order(order, settings_default)


@pytest.mark.req("BLP-05")
def test_compress():
    """Labels as ranges: B1–B4, B7, B9–B12. Runs of 3+ become ranges; shorter runs stay separate.
    Non-numeric labels and mixed prefixes stay separate."""
    # Normal case: numeric runs of 3+ become ranges
    assert compress(["B1", "B2", "B3", "B4"]) == "B1–B4"
    assert compress(["B1", "B2", "B7", "B8", "B9"]) == "B1, B2, B7–B9"  # 2-run stays separate
    assert compress(["B1", "B3"]) == "B1, B3"  # gap: separate
    # Runs of exactly 3 become ranges
    assert compress(["B1", "B2", "B3"]) == "B1–B3"
    # Runs of 2 stay separate
    assert compress(["B1", "B2"]) == "B1, B2"
    # Mixed prefixes: each prefix is grouped separately
    assert compress(["A1", "A2", "A3", "B1", "B2", "B3"]) == "A1–A3, B1–B3"
    # Non-numeric labels
    assert compress(["skid", "floor", "lid"]) == "floor, lid, skid"
    # Unsorted input is sorted
    assert compress(["B4", "B1", "B3", "B2"]) == "B1–B4"
    # Duplicates are removed
    assert compress(["B1", "B1", "B2", "B3"]) == "B1–B3"


@pytest.mark.req("BLP-05")
def test_label_key():
    """Sort labels by prefix (alphabetically), then by number (B2 before B10), then as text.
    Non-numeric tails are sorted last within their prefix."""
    labels = ["B10", "B2", "B1", "A3", "A1", "B20", "skid", "floor"]
    sorted_labels = sorted(labels, key=label_key)
    # Numeric labels sorted by number within prefix
    assert sorted_labels[:3] == ["A1", "A3", "B1"]
    assert sorted_labels[3:6] == ["B2", "B10", "B20"]
    # Non-numeric labels sorted alphabetically
    assert "floor" in sorted_labels[-2:]
    assert "skid" in sorted_labels[-2:]


@pytest.mark.req("BLP-05")
def test_cut_rows(sample_design, settings_default):
    """The cut list with every member label expanded. CutPiece.label is a first–last range that
    can take in labels of other sizes; cut_rows lists the real labels by matching each member to
    its row (spec §4.6, the editor's finding). Cases: (1) real design, (2) hand-built proving
    label matching."""
    from crate_designer.model.design import CrateDesign, CutPiece

    # Case 1: Real design
    _, design = sample_design
    crate = design.crates[0]
    rows = cut_rows(crate, settings_default)
    assert len(rows) > 0
    for m in crate.members:
        found = any(m.label in r["labels"] or m.label in r["p"].label for r in rows)
        assert found, f"Member label {m.label} not found in any cut row"

    # Case 2: Hand-built W1, W2, W5 with cut-list "W1–W5" → lists real labels
    m1 = Member.model_construct(
        role="wall_panel", catalog_item="ply12", label="W1", length_mm=1000.0,
        box=Box3(x0=0, y0=0, z0=0, x1=1000, y1=12, z1=1220),
    )  # fmt: skip
    m2 = Member.model_construct(
        role="wall_panel", catalog_item="ply12", label="W2", length_mm=1000.0,
        box=Box3(x0=0, y0=0, z0=0, x1=1000, y1=12, z1=1220),
    )  # fmt: skip
    m3 = Member.model_construct(
        role="wall_panel", catalog_item="ply12", label="W5", length_mm=1000.0,
        box=Box3(x0=0, y0=0, z0=0, x1=1000, y1=12, z1=1220),
    )  # fmt: skip
    p = CutPiece.model_construct(
        role="wall_panel", catalog_item="ply12", label="W1–W5",
        length_mm=1000.0, width_mm=1220.0, thickness_mm=12.0, qty=3,
    )  # fmt: skip
    crate2 = CrateDesign.model_construct(
        crate_no=1, interior=(500.0, 300.0, 200.0), members=[m1, m2, m3], cut_list=[p]
    )
    rows2 = cut_rows(crate2, settings_default)
    assert len(rows2) == 1
    assert rows2[0]["labels"] == "W1, W2, W5"


@pytest.mark.req("BLP-05", "BLP-11")
def test_packing_rows(sample_design):
    """One row per part ID in the crate, in part-ID order. Groups by part ID across order lines;
    the total must equal the order total (BLP-11, SPL-01)."""
    order, design = sample_design
    # Find a crate with multiple part IDs (if the splitter kept them together)
    crate = design.crates[0]
    rows = packing_rows(crate, order)
    # Rows are sorted by part ID
    assert [r["part_id"] for r in rows] == sorted([r["part_id"] for r in rows])
    # Each row has the right fields
    for r in rows:
        assert "part_id" in r
        assert "name" in r
        assert "qty" in r
        assert "lines" in r
        assert "instances" in r
        assert "outer" in r
        assert "inside" in r
    # The total qty across all crates equals the order total
    total_packed = sum(len(c.placements) for c in design.crates)
    order_total = sum(line.quantity for line in order.lines)
    assert total_packed == order_total, f"Packed {total_packed}, ordered {order_total}"
    # Each row's qty equals the number of that part ID in the crate
    for r in rows:
        pid_count = sum(1 for p in crate.placements if p.part_id == r["part_id"])
        assert r["qty"] == pid_count


@pytest.mark.req("BLP-09", "DES-07")
def test_securing_rows(sample_design):
    """Per packed unit, what holds it in each direction. The table has one row per unit, with 6
    cells for the 6 directions."""
    _, design = sample_design
    crate = design.crates[0]
    rows = securing_rows(crate)
    # One row per placement
    assert len(rows) == len(crate.placements)
    # Each row has the unit ID, tier and 6 cells
    for r in rows:
        assert "unit" in r
        assert "tier" in r
        assert "cells" in r
        assert len(r["cells"]) == 6
        # Cells are either restraint names or "—" (empty)
        for cell in r["cells"]:
            assert isinstance(cell, str)


@pytest.mark.req("BLP-08")
def test_assembly_steps(sample_design, two_tier_design, settings_default):
    """Numbered steps in build order: wrap/box, base, floor, bearers, blocking, load, foam, walls,
    hold-downs, lid. Steps differ for light (runners, handholds) vs heavy (skids, blocking) and
    for multi-tier (intermediate decks)."""
    # Case 1: Light crate (runners, handholds)
    order1, design1 = sample_design
    light = [c for c in design1.crates if c.gross_kg <= settings_default.design.person_lift_max_kg]
    if light:
        steps = assembly_steps(light[0], order1, settings_default)
        assert any("runner" in s.lower() for s in steps), "Light crate has runners"
        assert any("handhold" in s.lower() for s in steps), "Light crate has handholds"
        assert not any("skid" in s.lower() for s in steps), "Light crate has no skids"
    # Case 2: Heavy crate (skids, blocking)
    heavy = [c for c in design1.crates if c.gross_kg > settings_default.design.person_lift_max_kg]
    if heavy:
        steps = assembly_steps(heavy[0], order1, settings_default)
        assert any("skid" in s.lower() for s in steps), "Heavy crate has skids"
        assert any("blocking" in s.lower() for s in steps), "Heavy crate has blocking"
        assert not any("runner" in s.lower() for s in steps), "Heavy crate has no runners"
    # Case 3: Two-tier crate (intermediate deck)
    order2, design2 = two_tier_design
    if design2.crates:
        crate = design2.crates[0]
        tiers = {p.tier for p in crate.placements}
        if len(tiers) > 1:
            steps = assembly_steps(crate, order2, settings_default)
            assert any("intermediate deck" in s.lower() for s in steps), "Two-tier has deck"
            assert any("tier 2" in s.lower() for s in steps), "Steps mention tier 2"


@pytest.mark.req("BLP-09", "DES-08", "DES-09")
def test_lifting(sample_design, settings_default):
    """How the crate is lifted: forklift for heavy (over person_lift_max_kg), handholds for light.
    The text includes the gross weight and the limit."""
    _, design = sample_design
    limit = settings_default.design.person_lift_max_kg
    for crate in design.crates:
        text = lifting(crate, settings_default)
        # Always mentions the gross weight
        assert f"{crate.gross_kg:.1f} kg" in text
        # Heavy: forklift
        if crate.gross_kg > limit:
            assert "forklift" in text.lower() or "pallet jack" in text.lower()
            assert f"{limit:.0f} kg person-lift limit" in text
        # Light: handholds
        else:
            assert "handhold" in text.lower() or "two people" in text.lower()
            assert f"{limit:.0f} kg person-lift limit" in text


@pytest.mark.req("SPL-06")
def test_split_rationale():
    """The chosen split against every recorded alternative, with cost differences. Cases: with
    alternatives (normal) and without (the chosen split was the only one evaluated, or all others
    had the same cost)."""
    from crate_designer.model.design import Design

    # Case 1: With alternatives
    chosen = SplitOption(
        description="One crate",
        total_cost=Decimal("1000.00"),
        crate_count=1,
        total_gross_kg=100.0,
    )
    alt1 = SplitOption(
        description="Two crates",
        total_cost=Decimal("1200.00"),
        crate_count=2,
        total_gross_kg=120.0,
    )
    alt2 = SplitOption(
        description="Three crates",
        total_cost=Decimal("1500.00"),
        crate_count=3,
        total_gross_kg=150.0,
    )
    design = Design.model_construct(
        order_id="ORD-test",
        config_hash="abc123",
        crates=[],
        total_cost=chosen.total_cost,
        total_gross_kg=100.0,
        chosen_split=chosen,
        alternatives=[chosen, alt1, alt2],
        notes=[],
    )
    result = split_rationale(design)
    assert result["chosen"] == chosen
    assert len(result["others"]) == 2
    assert result["others"][0] == alt1
    assert result["others"][1] == alt2
    # Check the rows structure: first row is chosen, rest are alternatives
    assert len(result["rows"]) == 3
    assert result["rows"][0]["o"] == chosen
    assert result["rows"][0]["chosen"] is True
    assert result["rows"][1]["o"] == alt1
    assert result["rows"][1]["diff"] == Decimal("200.00")
    assert result["cheapest"] is True
    # Case 2: Without alternatives (only the chosen split)
    design2 = Design.model_construct(
        order_id="ORD-test",
        config_hash="abc123",
        crates=[],
        total_cost=chosen.total_cost,
        total_gross_kg=100.0,
        chosen_split=chosen,
        alternatives=[chosen],
        notes=[],
    )
    result2 = split_rationale(design2)
    assert result2["chosen"] == chosen
    assert len(result2["others"]) == 0
    assert result2["cheapest"] is True  # vacuously true


@pytest.mark.req("BLP-12")
def test_wood_rows(sample_design, settings_default):
    """Every catalog item the crates use, with how many pieces. Sorted by item ID."""
    _, design = sample_design
    rows = wood_rows(design, settings_default)
    # At least one item (every crate has members)
    assert len(rows) > 0
    # Rows are sorted by item ID
    assert [r["item"].id for r in rows] == sorted([r["item"].id for r in rows])
    # Each row has the item and count
    for r in rows:
        assert "item" in r
        assert "count" in r
        assert r["count"] > 0
    # The total count equals the total members across all crates
    total_members = sum(len(c.members) for c in design.crates)
    total_counted = sum(r["count"] for r in rows)
    assert total_counted == total_members


@pytest.mark.req("BLP-04", "BLP-05")
def test_crate_views(sample_design):
    """The structure and loading views of one crate, labelled together. Every member and foam
    label must appear on some view (BLP-05). Cases: (1) a real design, (2) hand-built proving
    all boxes drawn in all views."""
    from crate_designer.model.design import CrateDesign, Orientation, Placement

    # Case 1: Real design - 6 structure views, 3 loading views, all labels present
    _, design = sample_design
    crate = design.crates[0]
    views = crate_views(crate)
    if crate.members:
        assert len(views.structure) == 6
        titles = [title for title, _ in views.structure]
        assert any("Plan" in t for t in titles)
        assert any("Lid" in t for t in titles)
        assert any("Front" in t for t in titles)
    assert len(views.loading) == 3
    titles = [title for title, _ in views.loading]
    assert any("Loading plan" in t for t in titles)
    assert any("Loading front" in t for t in titles)
    assert any("Loading end" in t for t in titles)
    wanted = {m.label for m in crate.members} | {f.label for f in crate.foam_blocks}
    assert views.labels == wanted, f"Missing: {wanted - views.labels}"

    # Case 2: Hand-built 3 boxes - all drawn in all views (not just front row)
    def pl(i, x, y):
        return Placement(
            part_id="Z", instance_no=i, line_no=1, tier=0, blocked=False,
            orientation=Orientation(perm=(0, 1, 2), label="R0"),
            size=(200.0, 100.0, 80.0), x=x, y=y, z=0.0,
        )  # fmt: skip

    crate2 = CrateDesign.model_construct(
        crate_no=1, interior=(500.0, 300.0, 150.0),
        placements=[pl(1, 25, 25), pl(2, 25, 150), pl(3, 250, 25)], members=[],
    )  # fmt: skip
    views2 = crate_views(crate2)
    for _, svg in views2.loading:
        assert str(svg).count('class="unit') == 3


@pytest.mark.req("BLP-04")
def test_front_view():
    """The loading front view: units and foam seen from the front long side, with interior length
    and height dimensions."""
    from crate_designer.model.design import CrateDesign, Orientation, Placement

    p = Placement(
        part_id="X",
        instance_no=1,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        tier=0,
        size=(200.0, 100.0, 80.0),
        x=0,
        y=0,
        z=0,
        blocked=False,
    )
    crate = CrateDesign.model_construct(crate_no=1, interior=(500.0, 300.0, 200.0), placements=[p])
    svg = str(front_view(crate))
    # It's an SVG
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    # It has a unit box
    assert 'class="unit' in svg
    # It has the interior dimensions (length and height)
    assert "500 mm" in svg  # length
    assert "200 mm" in svg  # height
