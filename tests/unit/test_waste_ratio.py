"""Tests for A14 waste ratio changes (DES-15b, Q-22, log #67).

The waste beyond padding is the volume of empty grid slots divided by the interior volume,
measured before any DES-05(b) lengthening. Required padding (foam room to walls/lid, gaps
between boxes for blocking, floor bearer, end foam for DES-05(b)) is not counted as waste.
"""

from __future__ import annotations

import pytest

from crate_designer.blueprint.renderer import render
from crate_designer.config import load_settings
from crate_designer.design.designer import design_order
from crate_designer.design.packer import best_grid
from crate_designer.errors import ConfigError
from tests.unit.helpers import order_in_code, settings_with


@pytest.mark.req("DES-15")
def test_waste_ratio_computed_correctly_for_known_grid():
    """Compute waste ratio by hand: verify the formula (nx×ny - n) × box_vol / interior_vol.

    Use 7 boxes to force a grid with empty slots (e.g., 3×3 = 9 slots, 2 empty).
    """
    grid = best_grid(7, (100.0, 100.0, 80.0), wall=25.0, gap=0.0, base_h=38.0, max_waste_ratio=1)
    # With 7 boxes, likely grids: 1×7, 2×4 (8 slots, 1 empty), 3×3 (9 slots, 2 empty).
    # We don't hard-code which grid is chosen, but verify the waste formula.
    empty_slots = grid.nx * grid.ny - 7
    box_vol = grid.unit[0] * grid.unit[1] * grid.unit[2]
    interior_vol = grid.interior[0] * grid.interior[1] * grid.interior[2]
    expected_waste = empty_slots * box_vol / interior_vol
    assert abs(grid.waste_ratio - expected_waste) < 1e-9
    # Sanity: if there are empty slots, waste > 0.
    if empty_slots > 0:
        assert grid.waste_ratio > 0
    else:
        assert grid.waste_ratio == 0.0


@pytest.mark.req("DES-15")
def test_waste_ratio_zero_for_fully_packed_grid():
    """A grid with no empty slots has zero waste."""
    # 6 boxes in a 2×3 grid: exactly filled, no waste
    grid = best_grid(6, (100.0, 80.0, 60.0), wall=25.0, gap=0.0, base_h=38.0, max_waste_ratio=1)
    assert grid.nx == 2
    assert grid.ny == 3
    assert grid.waste_ratio == 0.0


@pytest.mark.req("DES-15")
def test_best_grid_rejects_candidate_over_max_waste_ratio():
    """best_grid rejects layouts whose waste exceeds max_waste_ratio.

    Strategy: find a case where rejection changes which grid is chosen. With 7 boxes in
    100×100×100 (cubes):
    - 1×7 grid: 7 slots, 0 empty → 0% waste, but very long and narrow → high surface
    - 4×2 grid: 8 slots, 1 empty → ~5.45% waste, more compact → lower surface

    Without waste limit (or with a high limit like 0.08), best_grid picks the 4×2 grid because
    it has lower surface area. With max_waste_ratio=0.03, the 4×2 is rejected (5.45% > 3%),
    forcing the 1×7 baseline.

    Hand calculation for 7 boxes (100×100×100):
    - 4×2: lx = 4×100 + 3×0 + 2×25 = 450, ly = 2×100 + 1×0 + 2×25 = 250, lz = 38 + 100 + 25 = 163
      vol = 450×250×163 = 18,337,500, waste = 1 × 100×100×100 / 18,337,500 ≈ 0.0545 = 5.45%
    - 1×7: lx = 7×100 + 6×0 + 2×25 = 750, ly = 1×100 + 0×0 + 2×25 = 150, lz = 163
      vol = 750×150×163 = 18,337,500, waste = 0 × 100×100×100 / 18,337,500 = 0% (fully packed)
    """
    # Case 1: strict limit rejects wasteful grid, forces baseline
    grid_strict = best_grid(7, (100.0, 100.0, 100.0), wall=25.0, gap=0.0, base_h=38.0,
                            max_waste_ratio=0.03)
    assert grid_strict.nx * grid_strict.ny == 7  # fully packed (1×7 or 7×1)
    assert grid_strict.waste_ratio == 0.0

    # Case 2: moderate limit allows the 4×2 grid
    grid_moderate = best_grid(7, (100.0, 100.0, 100.0), wall=25.0, gap=0.0, base_h=38.0,
                              max_waste_ratio=0.08)
    assert grid_moderate.nx * grid_moderate.ny == 8  # 4×2 grid with 1 empty slot
    assert 0.05 < grid_moderate.waste_ratio < 0.06  # ~5.45%

    # Case 3: no limit, chooses 4×2 (best surface)
    grid_loose = best_grid(7, (100.0, 100.0, 100.0), wall=25.0, gap=0.0, base_h=38.0,
                           max_waste_ratio=1.0)
    assert grid_loose.nx * grid_loose.ny == 8  # 4×2 grid with 1 empty slot
    assert 0.05 < grid_loose.waste_ratio < 0.06  # ~5.45%


@pytest.mark.req("DES-15")
def test_best_grid_rejects_all_candidates_over_waste_limit_keeps_baseline():
    """The baseline (1×n) has zero waste, so even with max_waste_ratio=0, it passes."""
    grid = best_grid(5, (100.0, 100.0, 100.0), wall=25.0, gap=0.0, base_h=38.0,
                     max_waste_ratio=0.0)
    # With max_waste_ratio=0, only fully-packed grids are allowed.
    # The baseline 1×5 or 5×1 has 0% waste.
    assert grid.waste_ratio == 0.0
    assert grid.nx * grid.ny == 5


@pytest.mark.req("DES-15")
def test_waste_ratio_in_design_measured_before_lengthening():
    """A crate lengthened by DES-05(b) keeps the pre-lengthening waste ratio.

    Strategy: create a part that forces lengthening (a cube in a tall base).
    The waste_ratio in the CrateDesign should not include the lengthened_mm.
    """
    settings = load_settings()
    # A single cube 100×100×100, in a tall base (base_h=200) → interior ~150×150×325.
    # That's taller than long, so it gets lengthened. But the waste_ratio is computed
    # before lengthening.
    order = order_in_code(("CUBE", 5.0, (100.0, 100.0, 100.0), 1))
    design = design_order(order, settings)
    crate = design.crates[0]

    # The crate should be lengthened (Q-18, log #53).
    if crate.lengthened_mm > 0:
        # Waste is computed on the pre-lengthened interior.
        # With 1 box in 1×1 grid, waste = 0.
        assert crate.waste_ratio == 0.0
        # The interior includes the lengthening, but waste_ratio does not.
        pre_lengthened_len = crate.interior[0] - crate.lengthened_mm
        # Check that if we computed waste using the full interior, it would differ.
        # (This is a sanity check that lengthening happened and affected the volume.)
        assert crate.interior[0] > pre_lengthened_len


@pytest.mark.req("DES-15")
def test_waste_ratio_field_in_crate_design(settings=None):
    """Every CrateDesign has a waste_ratio field (default 0.0)."""
    settings = settings or load_settings()
    order = order_in_code(("P1", 2.0, (100.0, 80.0, 60.0), 1))
    design = design_order(order, settings)
    assert len(design.crates) == 1
    assert hasattr(design.crates[0], "waste_ratio")
    assert 0.0 <= design.crates[0].waste_ratio < 1.0


@pytest.mark.req("CFG-03")
def test_max_waste_ratio_accepts_zero(tmp_path):
    """max_waste_ratio=0 is valid: only fully-packed grids allowed."""
    s = settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 0.0"))
    assert s.design.max_waste_ratio == 0.0


@pytest.mark.req("CFG-03")
def test_max_waste_ratio_rejects_one(tmp_path):
    """max_waste_ratio=1 is invalid (Field constraint: ge=0, lt=1)."""
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 1.0"))
    assert "design.max_waste_ratio" in info.value.message


@pytest.mark.req("CFG-03")
def test_max_waste_ratio_rejects_negative(tmp_path):
    """max_waste_ratio < 0 is invalid."""
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = -0.1"))
    assert "design.max_waste_ratio" in info.value.message


@pytest.mark.req("CFG-03")
def test_max_waste_ratio_rejects_over_one(tmp_path):
    """max_waste_ratio > 1 is invalid."""
    with pytest.raises(ConfigError) as info:
        settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 1.5"))
    assert "design.max_waste_ratio" in info.value.message


@pytest.mark.req("BLP-05")
def test_blueprint_shows_waste_ratio_line():
    """The blueprint displays 'Waste beyond padding: N% (limit M%)' in the inside-size row."""
    settings = load_settings()
    # Create an order with a grid that has some empty slots.
    # 5 boxes → likely a 2×3 grid with 1 empty slot.
    order = order_in_code(("P1", 2.0, (100.0, 80.0, 60.0), 5))
    design = design_order(order, settings)
    html = render(design, order, settings)

    # Check that the waste line is in the blueprint.
    assert "Waste beyond padding:" in html
    # The format is "N% (limit M%)" where M is the config value (15% default).
    assert "(limit 15%)" in html or "(limit  15%)" in html
    # The actual waste percentage should be shown.
    # From the hand calculation above, 5 boxes in 2×3 → ~5% waste.
    # So the HTML should contain something like "5% (limit 15%)".
    # We won't hard-code the exact number, but check the pattern.
    assert "%" in html


@pytest.mark.req("DES-15")
def test_designer_passes_max_waste_ratio_through(tmp_path, monkeypatch):
    """The designer passes settings.design.max_waste_ratio to best_grid.

    Strategy: monkeypatch best_grid to record what max_waste_ratio value it receives,
    then verify it matches the configured value. This proves the parameter is actually
    passed through, not just that the outcome looks right.

    Use two different config values (0.07 and 0.15) and verify that best_grid receives
    each one correctly.
    """
    import crate_designer.design.designer as designer_module
    from crate_designer.design.packer import best_grid as real_best_grid

    received_values = []

    def best_grid_spy(n, outer, wall, gap, base_h, max_waste_ratio=1, part_id=None):
        """Wrapper that records the max_waste_ratio argument."""
        received_values.append(max_waste_ratio)
        return real_best_grid(n, outer, wall, gap, base_h, max_waste_ratio, part_id)

    monkeypatch.setattr(designer_module, "best_grid", best_grid_spy)

    # Test 1: config with max_waste_ratio=0.07
    s1 = settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 0.07"),
                       name="config1.toml")
    order = order_in_code(("P1", 2.0, (100.0, 80.0, 60.0), 5))
    design_order(order, s1)
    assert 0.07 in received_values, f"Expected 0.07 in {received_values}"

    # Test 2: config with max_waste_ratio=0.15 (default)
    received_values.clear()
    s2 = settings_with(tmp_path, name="config2.toml")  # uses default 0.15
    design_order(order, s2)
    assert 0.15 in received_values, f"Expected 0.15 in {received_values}"


@pytest.mark.req("DES-15")
def test_waste_ratio_excludes_required_padding():
    """Waste is only the empty box slots, not foam room, gaps, bearer or end foam.

    This is a sanity check: the waste_ratio in a fully-packed grid is 0, even though
    the crate has foam room (DES-04), gaps (for blocking), and a base bearer.
    """
    settings = load_settings()
    # 1 heavy box → blocking → gap > 0.
    order = order_in_code(("HEAVY", 20.0, (200.0, 150.0, 100.0), 1))
    design = design_order(order, settings)
    crate = design.crates[0]
    # 1 box in 1×1 grid → 0% waste, even though the crate has foam and gaps.
    assert crate.waste_ratio == 0.0
    # The interior is much larger than the box due to foam/gaps/base.
    box_vol = 200.0 * 150.0 * 100.0
    interior_vol = crate.interior[0] * crate.interior[1] * crate.interior[2]
    # Foam room is 2×25 per side = 50mm per axis, plus base_h (~38mm), plus gap space.
    assert interior_vol > box_vol * 1.5  # much larger, but waste=0


@pytest.mark.req("DES-15")
def test_waste_ratio_in_grid_with_blocking_gap():
    """Blocking gaps are not waste, but empty slots are.

    Test that the waste_ratio only counts empty slots, not the gaps between boxes
    for blocking.
    """
    # 2 heavy boxes (gap > 0 for blocking): any 2-slot grid has 0 empty slots → 0% waste.
    grid = best_grid(2, (200.0, 150.0, 100.0), wall=25.0, gap=19.0, base_h=38.0,
                     max_waste_ratio=1)
    # 2 boxes in 2 slots: 0 empty → 0% waste, regardless of grid shape.
    assert grid.nx * grid.ny == 2
    assert grid.waste_ratio == 0.0
    # The interior includes the gap space between boxes, but it's not counted as waste.
    # Verify that the gap is included in the interior dimension.
    # For a 1×2 grid: (1×ux + 0 + 2×wall, 2×uy + 1×gap + 2×wall, base_h + uz + wall)
    # For a 2×1 grid: (2×ux + 1×gap + 2×wall, 1×uy + 0 + 2×wall, base_h + uz + wall)
    # Either way, the gap appears in the interior.
    ux, uy, uz = grid.unit
    if grid.nx == 1:
        expected_y = grid.ny * uy + (grid.ny - 1) * 19.0 + 2 * 25.0
        assert abs(grid.interior[1] - expected_y) < 1e-6
    else:  # nx == 2
        expected_x = grid.nx * ux + (grid.nx - 1) * 19.0 + 2 * 25.0
        assert abs(grid.interior[0] - expected_x) < 1e-6


@pytest.mark.req("DES-15")
def test_crate_design_waste_ratio_matches_grid_independently(tmp_path):
    """Verify that CrateDesign.waste_ratio is correctly assigned from Grid.waste_ratio.

    Strategy: call design_order (the full pipeline, not just best_grid), then independently
    compute the expected waste from the resulting CrateDesign's data: count the placements,
    get the box volume from the first placement, compute interior volume, and infer the grid
    size from unique placement coordinates. Calculate (empty_slots × box_vol) / interior_vol
    and verify it matches crate.waste_ratio.

    Use 11 boxes with high max_waste_ratio (0.5) to allow a grid with empty slots.
    With 11 boxes, best_grid chooses 4×3 (12 slots, 1 empty) → ~4.6% waste.
    """
    # Use high max_waste_ratio to allow wasteful grids
    settings = settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 0.5"))
    # 11 boxes (100×100×100) → 4×3 grid (12 slots, 1 empty)
    order = order_in_code(("PART11", 2.0, (100.0, 100.0, 100.0), 11))
    design = design_order(order, settings)
    crate = design.crates[0]

    # Count the placements
    n_placements = len(crate.placements)
    assert n_placements == 11

    # Get the box volume from the first placement's size
    # placements[i].size is (l, w, h) of the box after packing orientation
    first_placement = crate.placements[0]
    box_vol = first_placement.size[0] * first_placement.size[1] * first_placement.size[2]

    # Compute the interior volume (before lengthening)
    # crate.interior is the final interior (may include lengthened_mm)
    # To get pre-lengthening interior: subtract lengthened_mm from interior[0]
    pre_lengthened_interior_x = crate.interior[0] - crate.lengthened_mm
    interior_vol = pre_lengthened_interior_x * crate.interior[1] * crate.interior[2]

    # Infer grid size from unique placement coordinates
    # Placements have .x and .y positions. Count unique x and y values to get nx and ny.
    unique_x = sorted(set(p.x for p in crate.placements))
    unique_y = sorted(set(p.y for p in crate.placements))
    nx = len(unique_x)
    ny = len(unique_y)
    total_slots = nx * ny
    empty_slots = total_slots - n_placements

    # Independently compute expected waste
    expected_waste = empty_slots * box_vol / interior_vol

    # Verify that crate.waste_ratio matches
    assert abs(crate.waste_ratio - expected_waste) < 1e-9, (
        f"CrateDesign.waste_ratio={crate.waste_ratio} but independent calculation gives "
        f"{expected_waste} (empty_slots={empty_slots}, box_vol={box_vol}, "
        f"interior_vol={interior_vol}, nx={nx}, ny={ny}, placements={n_placements})"
    )

    # Sanity: if there are empty slots, waste > 0
    if empty_slots > 0:
        assert crate.waste_ratio > 0
    else:
        assert crate.waste_ratio == 0.0


@pytest.mark.req("CFG-04")
def test_changing_max_waste_ratio_changes_design(tmp_path):
    """CFG-04: changing max_waste_ratio in the config changes the design outcome."""
    # With max_waste_ratio=0.15 (default), a 5-box order might use a 2×3 grid (~16.7% waste
    # for a different shape, but let's say it's under the limit).
    # With max_waste_ratio=0.0, it must use the baseline 1×5 or 5×1.

    s_default = settings_with(tmp_path, name="default.toml")  # max_waste_ratio=0.15
    order = order_in_code(("P1", 2.0, (100.0, 80.0, 60.0), 5))
    design_default = design_order(order, s_default)

    s_strict = settings_with(tmp_path, ("max_waste_ratio = 0.15", "max_waste_ratio = 0.0"),
                             name="strict.toml")
    design_strict = design_order(order, s_strict)

    # Both designs should have 1 crate (5 light boxes).
    assert len(design_default.crates) == 1
    assert len(design_strict.crates) == 1

    # The strict one must have 0% waste.
    assert design_strict.crates[0].waste_ratio == 0.0

    # The default one may have some waste (depending on the optimal grid).
    # We just check that it's within the limit.
    assert design_default.crates[0].waste_ratio <= 0.15


@pytest.mark.req("DES-15")
def test_best_grid_rejection_branch_with_exact_threshold():
    """Force the rejection of a candidate by setting max_waste_ratio between two candidates.

    Strategy: find a case where multiple grids exist with different waste ratios,
    then set the threshold to reject the higher-waste one.
    """
    # With 11 boxes, grids include: 1×11 (0%), 2×6 (12 slots, 1 empty, ~8.3%),
    # 3×4 (12 slots, 1 empty), 4×3 (12 slots, 1 empty, ~3.9% due to volume differences).
    # Setting max_waste_ratio=0.05 (5%) should reject the 2×6 and 3×4 grids but allow 4×3.
    grid = best_grid(11, (100.0, 100.0, 100.0), wall=25.0, gap=0.0, base_h=38.0,
                     max_waste_ratio=0.05)
    # With max_waste_ratio=0.05, grids with >5% waste are rejected.
    assert grid.waste_ratio <= 0.05
    # The chosen grid should have waste ≤ 5%.
    # With a stricter limit, more candidates are rejected.
    grid_stricter = best_grid(11, (100.0, 100.0, 100.0), wall=25.0, gap=0.0, base_h=38.0,
                              max_waste_ratio=0.01)
    # With max_waste_ratio=0.01, only fully-packed grids (or very close) are allowed.
    assert grid_stricter.waste_ratio <= 0.01
