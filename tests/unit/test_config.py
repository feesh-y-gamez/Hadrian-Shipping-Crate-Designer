"""Tests for crate_designer.config (CFG-01..06, DEP-05, A12)."""

from __future__ import annotations

import pytest

from crate_designer.config import DEFAULT_CONFIG, load_settings
from crate_designer.errors import ConfigError
from tests.unit.helpers import CONFIG_TEXT, settings_with

CAP_LINE = "max_crate_gross_kg = 0 "


def _cap(tmp_path, value: str):
    text = CONFIG_TEXT
    assert text.count(CAP_LINE) == 1
    return settings_with(tmp_path, (CAP_LINE, f"max_crate_gross_kg = {value} #"))


@pytest.mark.req("CFG-02")
def test_crate_config_env_var_overrides_default(tmp_path, monkeypatch):
    """Point CRATE_CONFIG at a file with person_lift_max_kg = 31; the value changes (default 23)."""
    alt = tmp_path / "alt.toml"
    alt.write_text(
        CONFIG_TEXT.replace("person_lift_max_kg = 23", "person_lift_max_kg = 31"), encoding="utf-8"
    )
    monkeypatch.delenv("CRATE_CONFIG", raising=False)
    assert load_settings().design.person_lift_max_kg == 23
    monkeypatch.setenv("CRATE_CONFIG", str(alt))
    assert load_settings().design.person_lift_max_kg == 31
    assert load_settings().config_path == alt.resolve()


@pytest.mark.req("CFG-03")
def test_missing_key_names_the_key(tmp_path):
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("person_lift_max_kg = 23\n", ""))
    assert "design.person_lift_max_kg" in info.value.message
    assert info.value.field == "design.person_lift_max_kg"


@pytest.mark.req("CFG-03")
def test_negative_rate_names_the_key(tmp_path):
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ('labor_rate_per_hour = "45.00"', 'labor_rate_per_hour = "-1"'))
    assert "cost.labor_rate_per_hour" in info.value.message


@pytest.mark.req("CFG-03")
def test_wrong_type_and_out_of_range_rejected(tmp_path):
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("port = 8080", 'port = "eighty"'))
    assert "runtime.port" in info.value.message
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("port = 8080", "port = 70000"))
    assert "runtime.port" in info.value.message
    with pytest.raises(ConfigError):  # DES-08: at least 3 skids
        settings_with(tmp_path, ("skid_count = 3", "skid_count = 2"))
    with pytest.raises(ConfigError):  # waste ratio is in [0, 1) (Q-22)
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 1.5"))


@pytest.mark.req("CFG-03")
def test_unknown_key_is_rejected(tmp_path):
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("[materials]\n", "[materials]\nsurprise = 1\n"))
    assert "materials.surprise" in info.value.message


@pytest.mark.req("CFG-03")
def test_unreadable_and_invalid_toml(tmp_path):
    with pytest.raises(ConfigError) as info:
        load_settings(tmp_path / "nope.toml")
    assert "cannot read config file" in info.value.message
    bad = tmp_path / "bad.toml"
    bad.write_text("this is = = not toml", encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_settings(bad)
    assert "not valid TOML" in info.value.message


@pytest.mark.req("CFG-03")
def test_structure_item_not_in_catalog_names_the_key(tmp_path):
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ('blocking_item = "1x4" ', 'blocking_item = "7x7" '))
    assert info.value.field == "structure.blocking_item"
    assert "'7x7'" in info.value.message


@pytest.mark.req("CFG-05")
def test_config_hash_is_stable_and_tracks_content(tmp_path):
    a = settings_with(tmp_path, name="a.toml")
    b = settings_with(tmp_path, name="b.toml")
    assert a.config_hash == b.config_hash  # same bytes, different file name
    assert len(a.config_hash) == 12
    c = settings_with(
        tmp_path, ('material_cost_per_sqft = "6.00"', 'material_cost_per_sqft = "7.00"')
    )
    assert c.config_hash != a.config_hash


@pytest.mark.req("CFG-05")
def test_assumed_values_lists_every_value_flat(tmp_path):
    s = settings_with(
        tmp_path, ('material_cost_per_sqft = "6.00"', 'material_cost_per_sqft = "7.5"')
    )
    rows = {a.key: a.value for a in s.assumed_values()}
    assert rows["cost.material_cost_per_sqft"] == "7.5"
    assert rows["order.po_number"] == "PO-ASSUMED-001"
    assert rows["design.person_lift_max_kg"] == "23.0"
    assert rows["packaging.foam_oversize_mm"] == "3.0"
    # sections that hold only runtime or catalog data are not "assumed values"
    # runtime keys (host, port, paths) are deployment settings, not assumed values
    assert not any(k.startswith("runtime.") for k in rows)
    # the catalog's placeholder dimensions and strength ratings are (CFG-05, spec O-4; M1)
    assert rows["lumber_catalog.2x4.allowable_udl_kg_per_m_at_1m"] == "180.0"


@pytest.mark.req("CFG-04")
def test_changing_a_value_changes_the_loaded_setting(tmp_path):
    from decimal import Decimal

    s = settings_with(
        tmp_path, ('material_cost_per_sqft = "6.00"', 'material_cost_per_sqft = "12.00"')
    )
    assert s.cost.material_cost_per_sqft == Decimal("12.00")


@pytest.mark.req("DEP-05")
def test_runtime_paths_resolve_against_the_config_folder(tmp_path):
    s = settings_with(tmp_path)
    assert s.runtime.blueprint_dir == (tmp_path / "../blueprints").resolve()
    assert s.runtime.manifest_path == (tmp_path / "../Sample Parts/parts.json").resolve()
    assert s.runtime.blueprint_dir.is_absolute()
    # the shipped config resolves to folders next to config/
    assert load_settings(DEFAULT_CONFIG).runtime.log_dir == (DEFAULT_CONFIG.parent.parent / "logs")


@pytest.mark.req("CFG-03")
def test_lumber_lookup_and_unknown_item():
    s = load_settings()
    item = s.lumber("2x4")
    assert (item.thickness_mm, item.width_mm) == (38, 89)
    with pytest.raises(ConfigError) as info:
        s.lumber("9x9")
    assert info.value.field == "lumber_catalog"


@pytest.mark.req("CFG-03", "DES-16")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0", None),
        ("0.0", None),
        ('"none"', None),
        ('"None"', None),
        ('" NONE "', None),
        ("500", 500),
        ("0.5", 0.5),
    ],
)
def test_max_crate_gross_values(tmp_path, text, expected):
    """A12: 0 and the string "none" (any case) mean no cap; any positive number is the cap."""
    assert _cap(tmp_path, text).design.max_crate_gross_kg == expected


@pytest.mark.req("CFG-03", "DES-16")
@pytest.mark.parametrize("text", ["-1", '"abc"', "-0.001"])
def test_max_crate_gross_rejects_negative_and_junk(tmp_path, text):
    with pytest.raises(ConfigError) as info:
        _cap(tmp_path, text)
    assert "design.max_crate_gross_kg" in info.value.message


@pytest.mark.req("CFG-03")
def test_max_crate_gross_false_is_not_treated_as_zero(tmp_path):
    """A boolean must not slip through the 0 -> None rule."""
    with pytest.raises(ConfigError):
        _cap(tmp_path, "false")


@pytest.mark.req("CFG-03")
def test_max_waste_ratio_validation(tmp_path):
    """max_waste_ratio validation: accepts 0, rejects negative, rejects 1, rejects >1.

    Cases: 1=accepts 0, 2=rejects negative, 3=rejects 1, 4=rejects >1.
    """
    from crate_designer.errors import ConfigError
    from tests.unit.helpers import settings_with

    # Case 1: accepts 0
    s = settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 0.0"))
    assert s.design.max_waste_ratio == 0.0

    # Case 2: rejects negative
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = -0.1"))
    assert "design.max_waste_ratio" in info.value.message or "max_waste_ratio" in info.value.message

    # Case 3: rejects 1 (Field constraint: ge=0, lt=1)
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 1.0"))
    assert "design.max_waste_ratio" in info.value.message or "max_waste_ratio" in info.value.message

    # Case 4: rejects >1
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 1.5"))
    assert "design.max_waste_ratio" in info.value.message or "max_waste_ratio" in info.value.message
