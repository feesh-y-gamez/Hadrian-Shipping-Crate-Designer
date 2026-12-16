"""M1 integration tests: changing config changes outcomes (CFG-04), __main__ exit codes (CFG-03)."""

from __future__ import annotations

import subprocess
import sys
from decimal import Decimal

import pytest

from crate_designer.cost.calculator import cost_crate
from crate_designer.model.design import (
    CrateDesign,
    Lift,
    Orientation,
    PackedUnit,
    Placement,
)
from tests.unit.helpers import settings_with


@pytest.mark.req("CFG-04")
def test_doubling_material_cost_per_sqft_doubles_material_line(tmp_path):
    """CFG-04: double material_cost_per_sqft; the material cost line doubles."""
    # Create a simple crate design
    unit = PackedUnit(
        part_id="P-1",
        envelope=(100, 80, 60),
        box_inside=(120, 100, 80),
        outer=(134, 114, 94),
        wrap_area_m2=0.05,
        box_area_m2=0.08,
        part_mass_kg=5.0,
        packaging_mass_kg=0.3,
    )
    placement = Placement(
        part_id="P-1",
        instance_no=0,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(134, 114, 94),
        x=50,
        y=50,
        z=0,
        tier=0,
        blocked=False,
    )
    from crate_designer.model.design import CutPiece

    cut_list = [
        CutPiece(
            label="S1",
            role="skid",
            catalog_item="4x6",
            length_mm=1000,
            width_mm=140,
            thickness_mm=89,
            qty=3,
        ),
        CutPiece(
            label="D1",
            role="floor_deck",
            catalog_item="ply18",
            length_mm=400,
            width_mm=400,
            thickness_mm=18,
            qty=1,
        ),
    ]
    crate = CrateDesign(
        crate_no=1,
        contents="1 × P-1",
        interior=(300, 300, 200),
        outer=(350, 350, 250),
        placements=[placement],
        units=[unit],
        cut_list=cut_list,
        lift=Lift(kind="handholds", details="End panels"),
        lumber_volume_m3=0.01,
        lumber_mass_kg=5.0,
        fastener_mass_kg=0.5,
        packaging_mass_kg=0.3,
        foam_volume_m3=0.02,
        foam_blocks_est=4,
        parts_mass_kg=5.0,
        gross_kg=11.0,
        baseline_volume_m3=0.03,
    )
    # Cost with default rate
    s1 = settings_with(tmp_path)
    cost1 = cost_crate(crate, s1)
    # Cost with doubled rate
    s2 = settings_with(
        tmp_path, ('material_cost_per_sqft = "6.00"', 'material_cost_per_sqft = "12.00"')
    )
    cost2 = cost_crate(crate, s2)
    # Material line should double
    assert cost2.material == cost1.material * 2
    # Other lines stay the same (within rounding)
    assert abs(cost2.packaging - cost1.packaging) < Decimal("0.01")
    # Total changes because material changed
    assert cost2.total != cost1.total


@pytest.mark.req("CFG-04")
def test_changing_oversize_length_makes_surcharge_appear_or_disappear(tmp_path):
    """CFG-04: change oversize_length_ft; the surcharge appears or disappears."""
    # Create a crate with outer dimensions such that longest side is ~6.5 ft (1980 mm)
    unit = PackedUnit(
        part_id="P-1",
        envelope=(1800, 300, 200),
        box_inside=(1820, 320, 220),
        outer=(1834, 334, 234),
        wrap_area_m2=0.5,
        box_area_m2=0.8,
        part_mass_kg=10.0,
        packaging_mass_kg=1.0,
    )
    placement = Placement(
        part_id="P-1",
        instance_no=0,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(1834, 334, 234),
        x=50,
        y=50,
        z=50,
        tier=0,
        blocked=True,
    )
    from crate_designer.model.design import CutPiece

    cut_list = [
        CutPiece(
            label="S1",
            role="skid",
            catalog_item="4x6",
            length_mm=2000,
            width_mm=140,
            thickness_mm=89,
            qty=3,
        ),
    ]
    # Outer: (1934 mm, 434 mm, 334 mm) → longest is 1934 mm ≈ 6.345 ft
    crate = CrateDesign(
        crate_no=1,
        contents="1 × P-1",
        interior=(1834, 334, 234),
        outer=(1934, 434, 334),
        placements=[placement],
        units=[unit],
        cut_list=cut_list,
        lift=Lift(kind="forklift", details="Two opposite sides"),
        lumber_volume_m3=0.03,
        lumber_mass_kg=15.0,
        fastener_mass_kg=1.0,
        packaging_mass_kg=1.0,
        foam_volume_m3=0.05,
        foam_blocks_est=6,
        parts_mass_kg=10.0,
        gross_kg=27.0,
        baseline_volume_m3=0.15,
    )
    # With limit at 6 ft, surcharge applies
    s1 = settings_with(tmp_path, ('oversize_length_ft = "6"', 'oversize_length_ft = "6"'))
    cost1 = cost_crate(crate, s1)
    assert cost1.oversize > 0  # surcharge applies
    # With limit at 7 ft, no surcharge
    s2 = settings_with(tmp_path, ('oversize_length_ft = "6"', 'oversize_length_ft = "7"'))
    cost2 = cost_crate(crate, s2)
    assert cost2.oversize == 0  # surcharge does not apply


@pytest.mark.req("CFG-03", "DEP-02")
def test_main_exits_with_code_2_on_config_error(tmp_path, monkeypatch):
    """CFG-03: __main__.main() exits with code 2 when config has an error.
    DEP-02: __main__.main() passes settings.runtime.host and port to uvicorn.run."""
    # CFG-03: bad config
    from tests.unit.helpers import CONFIG_TEXT

    text = CONFIG_TEXT.replace("person_lift_max_kg = 23", "# person_lift_max_kg = 23")
    bad_cfg = tmp_path / "bad.toml"
    bad_cfg.write_text(text, encoding="utf-8")
    # Run the main entry point with CRATE_CONFIG pointing at the bad config
    env = {"CRATE_CONFIG": str(bad_cfg)}
    result = subprocess.run(
        [sys.executable, "-m", "crate_designer"],
        capture_output=True,
        text=True,
        env={**dict(subprocess.os.environ), **env},
    )
    # Should exit with code 2 and mention the missing key
    assert result.returncode == 2
    assert "person_lift_max_kg" in result.stderr or "person_lift_max_kg" in result.stdout

    # DEP-02: host and port passed to uvicorn.run
    from crate_designer import __main__

    cfg = settings_with(
        tmp_path, ('host = "127.0.0.1"', 'host = "localhost"'), ("port = 8080", "port = 9999")
    )
    monkeypatch.setattr(__main__, "load_settings", lambda: cfg)
    captured = {}

    def fake_uvicorn_run(app, host, port, log_level):
        captured["host"] = host
        captured["port"] = port

    import uvicorn

    monkeypatch.setattr(uvicorn, "run", fake_uvicorn_run)
    result = __main__.main()
    assert result == 0
    assert captured["host"] == "localhost"
    assert captured["port"] == 9999


@pytest.mark.req("CFG-04")
def test_changing_packaging_costs_changes_total(tmp_path):
    """CFG-04: changing a packaging cost parameter changes the packaging line and total."""
    unit = PackedUnit(
        part_id="P-1",
        envelope=(100, 80, 60),
        box_inside=(120, 100, 80),
        outer=(134, 114, 94),
        wrap_area_m2=0.05,
        box_area_m2=0.08,
        part_mass_kg=5.0,
        packaging_mass_kg=0.3,
    )
    placement = Placement(
        part_id="P-1",
        instance_no=0,
        line_no=1,
        orientation=Orientation(perm=(0, 1, 2), label="R0"),
        size=(134, 114, 94),
        x=50,
        y=50,
        z=0,
        tier=0,
        blocked=False,
    )
    from crate_designer.model.design import CutPiece

    cut_list = [
        CutPiece(
            label="S1",
            role="skid",
            catalog_item="4x6",
            length_mm=1000,
            width_mm=140,
            thickness_mm=89,
            qty=3,
        ),
    ]
    crate = CrateDesign(
        crate_no=1,
        contents="1 × P-1",
        interior=(300, 300, 200),
        outer=(350, 350, 250),
        placements=[placement],
        units=[unit],
        cut_list=cut_list,
        lift=Lift(kind="handholds", details="End panels"),
        lumber_volume_m3=0.01,
        lumber_mass_kg=5.0,
        fastener_mass_kg=0.5,
        packaging_mass_kg=0.3,
        foam_volume_m3=0.02,
        foam_blocks_est=4,
        parts_mass_kg=5.0,
        gross_kg=11.0,
        baseline_volume_m3=0.03,
    )
    # Cost with default wrap_cost_per_m2
    s1 = settings_with(tmp_path)
    cost1 = cost_crate(crate, s1)
    # Cost with tripled wrap cost
    s2 = settings_with(tmp_path, ('wrap_cost_per_m2 = "0.70"', 'wrap_cost_per_m2 = "2.10"'))
    cost2 = cost_crate(crate, s2)
    # Packaging line should change (wrap is part of it)
    assert cost2.packaging > cost1.packaging
    # Total changes
    assert cost2.total > cost1.total
