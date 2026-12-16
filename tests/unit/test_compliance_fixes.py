"""Tests that lock in the fixes for conflicts A1-A8 of the compliance check (log #36)."""

from __future__ import annotations

import ast
import math
import re
from decimal import Decimal
from pathlib import Path

import pytest

from crate_designer.blueprint.renderer import render
from crate_designer.config import load_settings
from crate_designer.design.designer import design_order
from crate_designer.errors import ConfigError
from crate_designer.model.order import Envelope, Order, OrderLine, Part
from crate_designer.pipeline import load_order
from tests.conftest import REPO_ROOT, SRC_ROOT


@pytest.fixture(scope="module")
def settings():
    return load_settings()


@pytest.fixture(scope="module")
def design(settings):
    return design_order(load_order(settings), settings)


def _order_in_code(mass_kg: float, dims=(100.0, 80.0, 60.0), qty: int = 1) -> Order:
    """ORD-10 style: an order built in code, no file."""
    part = Part(
        id="TINY-1",
        name="Tiny part",
        material="steel",
        mass_kg=mass_kg,
        dimensions_mm=dims,
        model_path="none.glb",
        envelope=Envelope(l=dims[0], w=dims[1], h=dims[2]),
    )
    return Order(
        order_id="ORD-0000000000",
        po_number="PO",
        customer="C",
        manifest_name="code",
        parts={part.id: part},
        lines=[OrderLine(line_no=1, part_id=part.id, quantity=qty)],
    )


def _baseline_m3(crate, settings) -> float:
    """Independent DES-15(a) baseline: one row, lowest height, same foam room and gap."""
    # M8: a crate can hold several part IDs, so each box is laid in its own lowest orientation
    st, p = settings.structure, settings.packaging
    n = len(crate.placements)
    sizes = [sorted(u.outer) for u in crate.units]  # (a, b, c), a the height
    blocked = any(pl.blocked for pl in crate.placements)
    gap = settings.lumber(st.blocking_item).thickness_mm if blocked else 0
    base_h = settings.lumber(st.bearer_item).thickness_mm
    w = p.foam_min_wall_mm
    height = max(a for a, _, _ in sizes) + w + base_h
    return (
        min(
            (sum(s[i] for s in sizes) + (n - 1) * gap + 2 * w)
            * (max(s[j] for s in sizes) + 2 * w)
            * height
            for i, j in ((1, 2), (2, 1))
        )
        / 1e9
    )


@pytest.mark.req("DES-15")
def test_every_crate_is_no_larger_than_the_baseline(design, settings):
    for c in design.crates:
        vol = math.prod(c.interior) / 1e9
        assert vol <= _baseline_m3(c, settings) * (1 + 1e-9), c.contents
        # DES-15(b), Q-22: waste beyond padding measured before lengthening, stored in waste_ratio
        assert c.waste_ratio <= settings.design.max_waste_ratio + 1e-9


@pytest.mark.req("DES-05")
def test_no_box_stands_on_end(design):
    """DES-05(b), log #47: no packed unit has its longest side vertical."""
    for c in design.crates:
        for p in c.placements:
            assert p.size[2] < max(p.size) or min(p.size) == max(p.size), (c.contents, p.size)


@pytest.mark.req("DES-05")
def test_no_crate_stands_on_end(design):
    """DES-05(b), log #48: every crate is lower than it is long, inside and outside."""
    for c in design.crates:
        assert c.interior[2] < max(c.interior[:2]), (c.contents, c.interior)
        assert c.outer[2] < max(c.outer[:2]), (c.contents, c.outer)


@pytest.mark.req("DES-05")
def test_crate_that_would_stand_on_end_is_returned_for_lengthening_not_rejected():
    """Q-18 (log #53): candidates returns on-end layouts (the designer lengthens them).
    A cube 100, wall 25, base_h 200: baseline 150 x 150 x 325 (taller than long).
    candidates includes the baseline even if on end."""
    from crate_designer.design.packer import Item, candidates

    items = [Item((100.0, 100.0, 100.0), 5.0, ("CUBE",))]
    layouts = candidates(
        items, wall=25.0, gap=0.0, base_h=200.0, tier_step=56.0, max_waste_ratio=0.15
    )
    # Baseline is first, may be on end
    baseline = layouts[0]
    assert baseline.label == "baseline"
    # Check that candidates were generated (not rejected for being on end at this stage)
    assert len(layouts) >= 1


@pytest.mark.req("DES-05")
def test_orientations_leave_out_longest_side_up():
    from crate_designer.design.orient import orientations

    shaft = (1564.0, 206.0, 206.0)
    assert all(o[2] == 206.0 for o in orientations(shaft))
    assert len(orientations((100.0, 100.0, 100.0))) == 1


@pytest.mark.req("CFG-01")
def test_no_hardcoded_numbers_in_design_or_cost():
    """Only unit-conversion and counting numbers may appear as literals (CFG-01)."""
    allowed = {0, 1, 2, 3, 4, 12, 60, 100, 1000, 1e6, 1e9, 1e-6, 1e-9}
    found = []
    for folder in ("design", "cost"):
        for path in sorted((SRC_ROOT / folder).glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, (int, float))
                    and not isinstance(node.value, bool)
                    and node.value not in allowed
                ):
                    found.append(f"{path.name}:{node.lineno} {node.value}")
    assert not found, found


@pytest.mark.req("CST-08", "CST-01")
def test_costs_stay_exact_until_display(design):
    exact = False
    for c in design.crates:
        k = c.cost
        lines = [
            k.material,
            k.fastener_allowance,
            k.labor,
            k.packaging,
            k.freight,
            k.oversize,
            k.overweight,
        ]
        assert k.total == sum(lines, Decimal("0"))
        exact |= any(x != x.quantize(Decimal("0.01")) for x in lines)
    assert exact, "costs look pre-rounded"


@pytest.mark.req("DES-11")
def test_gross_weight_includes_fasteners(design):
    for c in design.crates:
        assert c.fastener_mass_kg > 0
        total = c.parts_mass_kg + c.lumber_mass_kg + c.fastener_mass_kg + c.packaging_mass_kg
        assert abs(c.gross_kg - total) < 0.1


@pytest.mark.req("DES-09", "DES-08")
def test_lift_rule_uses_gross_weight(settings):
    light = design_order(_order_in_code(2.0), settings).crates[0]
    assert light.gross_kg <= settings.design.person_lift_max_kg
    assert "handhold" in {p.role for p in light.cut_list}
    assert "skid" not in {p.role for p in light.cut_list}
    heavy = design_order(_order_in_code(25.0), settings).crates[0]
    assert "skid" in {p.role for p in heavy.cut_list}


@pytest.mark.req("DES-07")
def test_every_heavy_box_has_blocking_on_four_sides(design, settings):
    for c in design.crates:
        blocking = sum(p.qty for p in c.cut_list if p.role == "blocking")
        if not c.placements[0].blocked:
            assert blocking == 0
            continue
        # Heavy boxes: check that blocking pieces exist and cover four sides per tier
        # M3: blocking per tier (ny+1 end-strips + (nx+1)*ny side pieces)
        # Count from tiers, not assuming equal box spacing
        for tier in range(len({p.tier for p in c.placements})):
            tier_pl = [p for p in c.placements if p.tier == tier]
            if not tier_pl:
                continue
            nx = len({round(p.x, 3) for p in tier_pl})
            ny = len({round(p.y, 3) for p in tier_pl})
            # At least (ny+1) + (nx+1)*ny pieces for this tier (may have more in multi-tier)
            # Just verify blocking count > 0 for now, full check in structure tests
            assert blocking >= (ny + 1) + (nx + 1) * ny


@pytest.mark.req("BLP-04")
def test_views_label_boxes_with_part_id(settings):
    order = load_order(settings)
    html = render(design_order(order, settings), order, settings)
    for part_id in order.parts:
        assert f">{part_id}</tspan>" in html


@pytest.mark.req("UI-02")
def test_manifest_is_hidden_until_the_click():
    page = (SRC_ROOT / "web" / "templates" / "index.html").read_text(encoding="utf-8")
    assert '<section id="manifest-section" hidden>' in page
    js = (SRC_ROOT / "web" / "static" / "app.js").read_text(encoding="utf-8")
    load_fn = js[js.index("async function load()") : js.index('$("design-btn").addEventListener')]
    assert "showOrder" not in load_fn


@pytest.mark.req("CFG-03")
def test_structure_item_must_be_in_catalog(tmp_path: Path):
    text = (REPO_ROOT / "config" / "crate_config.toml").read_text(encoding="utf-8")
    bad = tmp_path / "bad.toml"
    bad.write_text(text.replace('skid_item = "4x6"', 'skid_item = "9x9"'), encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_settings(bad)
    assert "structure.skid_item" in info.value.message


@pytest.mark.req("DES-08")
def test_fork_openings_meet_the_minimum(design, settings):
    skid = settings.lumber(settings.structure.skid_item)
    k = settings.structure.skid_count
    for c in design.crates:
        skid_len = next(p.length_mm for p in c.cut_list if p.role == "skid")
        span = c.outer[0] if abs(skid_len - c.outer[1]) < 1 else c.outer[1]
        assert (span - k * skid.thickness_mm) / (k - 1) >= settings.design.fork_opening_min_width_mm
        assert skid.width_mm >= settings.design.fork_opening_min_height_mm


@pytest.mark.req("CFG-06")
def test_config_has_every_appendix_a_key(settings):
    """CFG-06: every Appendix A key is in the config file (compliance A11, log #37)."""
    import re

    req = (REPO_ROOT / "requirements.md").read_text(encoding="utf-8")
    appendix = req[req.index("## Appendix A") : req.index("## Appendix B")]
    keys = set()
    for row in appendix.splitlines():
        cells = row.split("|")
        if len(cells) > 3 and "retired" not in cells[2]:
            keys |= set(re.findall(r"`([a-z_][a-z0-9_]*)`", cells[2]))
    flat = {
        k
        for section in settings.model_dump().values()
        if isinstance(section, dict)
        for k in section
    }
    flat |= set(settings.model_dump())
    assert keys and not (keys - flat), sorted(keys - flat)


@pytest.mark.req("CFG-03", "DES-16")
def test_max_crate_gross_zero_means_no_cap(tmp_path: Path, settings):
    assert settings.design.max_crate_gross_kg is None
    text = (REPO_ROOT / "config" / "crate_config.toml").read_text(encoding="utf-8")
    capped = tmp_path / "capped.toml"
    capped.write_text(
        re.sub(r"(?m)^max_crate_gross_kg = 0 ", "max_crate_gross_kg = 500 ", text), encoding="utf-8"
    )
    assert load_settings(capped).design.max_crate_gross_kg == 500
    bad = tmp_path / "bad.toml"
    bad.write_text(
        re.sub(r"(?m)^max_crate_gross_kg = 0 ", "max_crate_gross_kg = -5 ", text), encoding="utf-8"
    )
    with pytest.raises(ConfigError) as info:
        load_settings(bad)
    assert "design.max_crate_gross_kg" in info.value.message
    alias = tmp_path / "alias.toml"
    alias_text = re.sub(r"(?m)^max_crate_gross_kg = 0 ", 'max_crate_gross_kg = "none" ', text)
    alias.write_text(alias_text, encoding="utf-8")
    assert load_settings(alias).design.max_crate_gross_kg is None
