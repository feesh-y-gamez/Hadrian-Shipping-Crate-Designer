"""Extended configuration tests for M1: new keys, unit extraction, every key required."""

from __future__ import annotations

import pytest

from crate_designer.config import load_settings, unit_of
from crate_designer.errors import ConfigError
from tests.unit.helpers import CONFIG_TEXT, settings_with


@pytest.mark.req("CFG-01", "CFG-03")
def test_every_config_key_is_required_no_defaults():
    """Remove each major key one at a time; every one fails to load with the key named."""
    # Sample of keys from each section to prove none have defaults
    critical_keys = [
        ("ui_time_limit_s = 30", "runtime.ui_time_limit_s"),
        ("po_number =", "order.po_number"),
        ("customer =", "order.customer"),
        ("material_cost_per_sqft =", "cost.material_cost_per_sqft"),
        ("freight_rate_per_lb =", "cost.freight_rate_per_lb"),
        ("checker_grid_mm =", "design.checker_grid_mm"),
        ("lateral_load_factor_g =", "design.lateral_load_factor_g"),
        ("exhaustive_split_max_parts =", "design.exhaustive_split_max_parts"),
        ("skid_item =", "structure.skid_item"),
        ("bearer_item =", "structure.bearer_item"),
        ("wrap_layers =", "packaging.wrap_layers"),
        ("foam_density_kg_m3 =", "packaging.foam_density_kg_m3"),
        ("wood_spec =", "materials.wood_spec"),
        ("fastener_types =", "materials.fastener_types"),
    ]
    for line_start, expected_field in critical_keys:
        # Find the line and comment it out
        lines = CONFIG_TEXT.splitlines()
        found = False
        for i, line in enumerate(lines):
            if line.strip().startswith(line_start):
                lines[i] = "# " + line
                found = True
                break
        assert found, f"Test setup: could not find line starting with {line_start!r}"
        text = "\n".join(lines)
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            path = tmp_path / "broken.toml"
            path.write_text(text, encoding="utf-8")
            with pytest.raises(ConfigError) as info:
                load_settings(path)
            assert expected_field in info.value.message, (
                f"Missing {line_start!r} did not name {expected_field} in error; "
                f"got: {info.value.message}"
            )


@pytest.mark.req("CFG-05")
def test_unit_of_extracts_unit_from_key_name(tmp_path):
    """unit_of() reads the unit suffix from a key name, with currency substitution."""
    s = settings_with(tmp_path)
    cur = s.cost.currency
    assert unit_of("material_cost_per_sqft", cur) == f"{cur}/ft²"
    assert unit_of("freight_rate_per_lb", cur) == f"{cur}/lb"
    assert unit_of("labor_rate_per_hour", cur) == f"{cur}/h"
    assert unit_of("wrap_cost_per_m2", cur) == f"{cur}/m²"
    assert unit_of("foam_cost_per_m3", cur) == f"{cur}/m³"
    assert unit_of("box_cost_per_box", cur) == f"{cur} per box"
    assert unit_of("oversize_surcharge", cur) == cur
    assert unit_of("dim_weight_divisor", cur) == "in³/lb"
    assert unit_of("fastener_allowance_pct", cur) == "%"
    assert unit_of("max_waste_ratio", cur) == "share"
    assert unit_of("person_lift_max_kg", cur) == "kg"
    assert unit_of("oversize_length_ft", cur) == "ft"
    assert unit_of("overweight_lb", cur) == "lb"
    assert unit_of("lateral_load_factor_g", cur) == "g"
    assert unit_of("ui_time_limit_s", cur) == "s"
    assert unit_of("foam_min_wall_mm", cur) == "mm"
    assert unit_of("wrap_kg_per_m2", cur) == "kg/m²"
    assert unit_of("foam_density_kg_m3", cur) == "kg/m³"
    assert unit_of("fastener_mass_kg_per_crate_m2", cur) == "kg per m² of crate surface"
    assert unit_of("allowable_udl_kg_per_m_at_1m", cur) == "kg/m at 1 m span"
    assert unit_of("labor_minutes_per_piece", cur) == "min per piece"
    assert unit_of("pack_minutes_per_part", cur) == "min per part"
    assert unit_of("foam_minutes_per_block", cur) == "min per block"
    # keys with no unit suffix return ""
    assert unit_of("host", cur) == ""
    assert unit_of("port", cur) == ""
    assert unit_of("wood_spec", cur) == ""


@pytest.mark.req("CFG-05")
def test_assumed_values_include_new_m1_keys(tmp_path):
    """The new M1 keys appear in assumed_values() with their units."""
    s = settings_with(tmp_path)
    rows = {a.key: a for a in s.assumed_values()}
    # New keys from spec §4.1 and §7
    assert rows["design.checker_grid_mm"].value == "5.0"
    assert rows["design.checker_grid_mm"].unit == "mm"
    assert rows["design.lateral_load_factor_g"].value == "0.5"
    assert rows["design.lateral_load_factor_g"].unit == "g"
    assert rows["design.exhaustive_split_max_parts"].value == "8"
    assert rows["design.exhaustive_split_max_parts"].unit == ""
    # Catalog strength ratings are assumed values (spec O-4, Appendix C Q3)
    assert "lumber_catalog.2x4.allowable_udl_kg_per_m_at_1m" in rows
    assert rows["lumber_catalog.2x4.allowable_udl_kg_per_m_at_1m"].unit == "kg/m at 1 m span"
    assert "lumber_catalog.1x6.allowable_udl_kg_per_m_at_1m" in rows
    assert "lumber_catalog.2x6.allowable_udl_kg_per_m_at_1m" in rows


@pytest.mark.req("CFG-03")
def test_duplicate_lumber_catalog_id_rejected(tmp_path):
    """Two lumber items with the same id fail to load with the duplicate named."""
    # Duplicate the 2x4 entry with a new one also named "2x4"
    text = CONFIG_TEXT + "\n[[lumber_catalog]]\nid = \"2x4\"\nkind = \"board\"\n"
    text += "thickness_mm = 50\nwidth_mm = 100\nmax_length_mm = 5000\ndensity_kg_m3 = 500\n"
    text += "allowable_udl_kg_per_m_at_1m = 200\n"
    path = tmp_path / "dup.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_settings(path)
    assert "2x4" in info.value.message
    assert "duplicate" in info.value.message.lower()


@pytest.mark.req("CFG-03")
def test_config_error_messages_start_with_config_error_prefix():
    """Unreadable file and bad TOML both start with 'config error:' (M1 change)."""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # Unreadable file
        with pytest.raises(ConfigError) as info:
            load_settings(tmp / "does-not-exist.toml")
        assert info.value.message.startswith("config error:")
        # Bad TOML
        bad = tmp / "bad.toml"
        bad.write_text("this is = = broken", encoding="utf-8")
        with pytest.raises(ConfigError) as info:
            load_settings(bad)
        assert info.value.message.startswith("config error:")


@pytest.mark.req("CFG-03")
def test_non_string_runtime_path_does_not_crash():
    """A runtime path that is not a string (e.g. a number) fails cleanly, not with a crash."""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # Make manifest_path an integer instead of a string
        text = CONFIG_TEXT.replace(
            'manifest_path = "../Sample Parts/parts.json"', "manifest_path = 123"
        )
        path = tmp / "bad.toml"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ConfigError) as info:
            load_settings(path)
        # Should mention the field, not crash with AttributeError
        assert (
            "runtime.manifest_path" in info.value.message
            or "manifest_path" in info.value.message
        )
