"""CFG-06: the config file contains all keys from Appendix A + spec §4.1/§7."""

from __future__ import annotations

import pytest

from crate_designer.config import DEFAULT_CONFIG, load_settings


@pytest.mark.req("CFG-06")
def test_config_file_has_all_appendix_a_keys_plus_spec_additions():
    """CFG-06: the actual config file has every key in requirements Appendix A, plus the
    new keys from spec §4.1 and §7 (ui_time_limit_s, log_dir, geometry_tolerance_mm,
    lateral_load_factor_g, fastener_mass_kg_per_crate_m2, exhaustive_split_max_parts,
    checker_grid_mm, structure section keys, lumber_catalog.allowable_udl_kg_per_m_at_1m)."""
    s = load_settings(DEFAULT_CONFIG)
    # Runtime (Appendix A + spec §4.1)
    assert s.runtime.host
    assert s.runtime.port
    assert s.runtime.manifest_path
    assert s.runtime.blueprint_dir
    assert s.runtime.orders_dir
    assert s.runtime.log_dir  # spec §4.1
    assert s.runtime.ui_time_limit_s  # spec §4.1
    # Order (Appendix A)
    assert s.order.po_number
    assert s.order.customer
    assert s.order.default_quantity_if_missing
    # Cost (Appendix A)
    assert s.cost.currency
    assert s.cost.material_cost_per_sqft >= 0
    assert s.cost.fastener_allowance_pct >= 0
    assert s.cost.labor_rate_per_hour >= 0
    assert s.cost.labor_minutes_per_piece >= 0
    assert s.cost.freight_rate_per_lb >= 0
    assert s.cost.dim_weight_divisor
    assert s.cost.oversize_length_ft > 0
    assert s.cost.oversize_surcharge >= 0
    assert s.cost.overweight_lb > 0
    assert s.cost.overweight_surcharge >= 0
    # Design (Appendix A + spec §4.1)
    assert s.design.person_lift_max_kg > 0
    assert s.design.fork_opening_min_height_mm > 0
    assert s.design.fork_opening_min_width_mm > 0
    assert s.design.max_waste_ratio >= 0
    # max_crate_gross_kg can be None (no cap) or positive
    assert s.design.max_crate_gross_kg is None or s.design.max_crate_gross_kg > 0
    assert s.design.geometry_tolerance_mm > 0  # spec §4.1
    assert s.design.lateral_load_factor_g > 0  # spec §4.1
    assert s.design.fastener_mass_kg_per_crate_m2 >= 0  # spec §4.1
    assert s.design.exhaustive_split_max_parts > 0  # spec §4.1
    assert s.design.checker_grid_mm > 0  # spec §4.1
    # Structure (spec §7)
    assert s.structure.skid_item
    assert s.structure.skid_count >= 3
    assert s.structure.runner_item
    assert s.structure.deck_item
    assert s.structure.bearer_item
    assert s.structure.bearers_per_row > 0
    assert s.structure.panel_item
    assert s.structure.cleat_item
    assert s.structure.cleat_spacing_mm > 0
    assert s.structure.min_cleat_length_mm > 0
    assert s.structure.handhold_item
    assert s.structure.handhold_length_mm > 0
    assert s.structure.blocking_item
    assert s.structure.hold_down_item
    assert s.structure.foam_blocks_per_unit >= 0
    assert s.structure.foam_blocks_per_crate >= 0
    # Materials (Appendix A)
    assert s.materials.wood_spec
    assert s.materials.fastener_types
    assert len(s.materials.fastener_types) > 0
    # Packaging (Appendix A)
    assert s.packaging.wrap_layers > 0
    assert s.packaging.wrap_thickness_mm > 0
    assert s.packaging.wrap_cost_per_m2 >= 0
    assert s.packaging.wrap_kg_per_m2 > 0
    assert s.packaging.box_wall_mm > 0
    assert s.packaging.box_max_part_kg > 0
    assert s.packaging.box_cost_per_m2 >= 0
    assert s.packaging.box_cost_per_box >= 0
    assert s.packaging.box_kg_per_m2 > 0
    assert s.packaging.foam_type
    assert s.packaging.foam_density_kg_m3 > 0
    assert s.packaging.foam_cost_per_m3 >= 0
    assert s.packaging.foam_min_wall_mm > 0
    assert s.packaging.foam_min_block_mm > 0
    assert s.packaging.foam_cut_increment_mm > 0
    assert s.packaging.foam_oversize_mm >= 0
    assert s.packaging.max_free_gap_mm >= 0
    assert s.packaging.foam_only_max_kg > 0
    assert s.packaging.pack_minutes_per_part >= 0
    assert s.packaging.foam_minutes_per_block >= 0
    # Lumber catalog (Appendix A + spec §4.1: allowable_udl_kg_per_m_at_1m)
    assert len(s.lumber_catalog) > 0
    for item in s.lumber_catalog:
        assert item.id
        assert item.kind in ("board", "sheet")
        assert item.thickness_mm > 0
        assert item.width_mm > 0
        assert item.max_length_mm > 0
        assert item.density_kg_m3 > 0
        assert item.allowable_udl_kg_per_m_at_1m > 0  # spec §4.1, new in M1
    # The shipped config has the standard items from spec §7
    ids = [item.id for item in s.lumber_catalog]
    expected_ids = ["1x4", "1x6", "2x4", "2x6", "4x4", "4x6", "ply12", "ply18"]
    for eid in expected_ids:
        assert eid in ids, f"Expected lumber item {eid} in catalog"


@pytest.mark.req("CFG-06")
def test_new_m1_lumber_items_1x6_and_2x6_in_catalog():
    """CFG-06: 1x6 and 2x6 (new in M1) are in the lumber catalog with strength ratings."""
    s = load_settings(DEFAULT_CONFIG)
    ids = {item.id: item for item in s.lumber_catalog}
    assert "1x6" in ids
    assert ids["1x6"].thickness_mm == 19
    assert ids["1x6"].width_mm == 140
    assert ids["1x6"].allowable_udl_kg_per_m_at_1m > 0
    assert "2x6" in ids
    assert ids["2x6"].thickness_mm == 38
    assert ids["2x6"].width_mm == 140
    assert ids["2x6"].allowable_udl_kg_per_m_at_1m > 0
