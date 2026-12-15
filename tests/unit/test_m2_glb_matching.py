"""M2 GLB dimension matching: axis-by-axis and sorted checks (ORD-05).

The GLB bounds (in mm) must match dimensions_mm within tolerance on BOTH:
- axis-by-axis (x matches x, y matches y, z matches z)
- sorted (smallest matches smallest, etc.)

This catches swapped axes, wrong scale, and wrong dimensions.
"""

from __future__ import annotations

import pytest

from crate_designer.errors import IntakeError
from crate_designer.intake.manifest_file import ManifestFileSource
from tests.unit.helpers import manifest_part, write_glb, write_manifest

M = (0.1, 0.08, 0.06)  # metres = 100 x 80 x 60 mm


@pytest.mark.req("ORD-05")
def test_glb_dimensions_match_exactly(tmp_path, settings_default):
    """When GLB and dimensions_mm match exactly, the part loads."""
    write_glb(tmp_path / "A.glb", M)
    path = write_manifest(tmp_path, [manifest_part("A", dims=(100.0, 80.0, 60.0))])
    order = ManifestFileSource(path, settings_default).load()
    assert order.parts["A"].dimensions_mm == (100.0, 80.0, 60.0)


@pytest.mark.req("ORD-05")
def test_glb_dimensions_within_tolerance_accepted(tmp_path, settings_default):
    """GLB is 100.0 x 80.0 x 60.0 mm; declared 100.9 x 80.0 x 60.0 is within ±1 mm."""
    write_glb(tmp_path / "A.glb", M)
    path = write_manifest(tmp_path, [manifest_part("A", dims=(100.9, 80.0, 60.0))])
    order = ManifestFileSource(path, settings_default).load()
    assert "A" in order.parts


@pytest.mark.req("ORD-05")
def test_glb_dimensions_just_at_tolerance_accepted(tmp_path, settings_default):
    """GLB is 100.0 mm; declared 101.0 mm is exactly at the ±1 mm boundary."""
    write_glb(tmp_path / "A.glb", M)
    path = write_manifest(tmp_path, [manifest_part("A", dims=(101.0, 80.0, 60.0))])
    order = ManifestFileSource(path, settings_default).load()
    assert "A" in order.parts


@pytest.mark.req("ORD-05")
def test_glb_dimensions_just_over_tolerance_rejected(tmp_path, settings_default):
    """GLB is 100.0 mm; declared 101.1 mm is just over the ±1 mm tolerance."""
    write_glb(tmp_path / "B.glb", M)
    path = write_manifest(tmp_path, [manifest_part("B", dims=(101.1, 80.0, 60.0))])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, settings_default).load()
    err = info.value
    assert err.part_id == "B"
    assert err.field == "dimensions_mm"
    assert "axis x" in err.message


@pytest.mark.req("ORD-05")
def test_swapped_axes_rejected_even_if_sorted_match(tmp_path, settings_default):
    """GLB is 100 x 80 x 60; declared 80 x 100 x 60 (swapped x and y).

    The sorted sizes match: [60, 80, 100] == [60, 80, 100].
    But the axis-by-axis check fails: x=100 vs x=80.
    """
    write_glb(tmp_path / "C.glb", M)  # 100 x 80 x 60 mm
    path = write_manifest(tmp_path, [manifest_part("C", dims=(80.0, 100.0, 60.0))])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, settings_default).load()
    err = info.value
    assert err.part_id == "C"
    assert err.field == "dimensions_mm"
    # The error should mention an axis mismatch
    assert "axis" in err.message.lower()


@pytest.mark.req("ORD-05")
def test_wrong_scale_rejected_in_sorted_check(tmp_path, settings_default):
    """GLB written with scale=1.0 (mm) instead of 0.001 (metres): 1000x too large.

    The model measures 100000 x 80000 x 60000 mm, far outside tolerance.
    This fails the sorted check even if somehow the axis order were right.
    """
    # Write a GLB with the wrong scale: mm instead of metres
    import trimesh

    trimesh.creation.box(extents=[100.0, 80.0, 60.0]).export(str(tmp_path / "D.glb"))
    path = write_manifest(tmp_path, [manifest_part("D", dims=(100.0, 80.0, 60.0))])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, settings_default).load()
    err = info.value
    assert err.part_id == "D"
    assert err.field == "dimensions_mm"


@pytest.mark.req("ORD-05")
def test_one_dimension_too_large(tmp_path, settings_default):
    """GLB is 100 x 80 x 60; declared 100 x 80 x 62 (z is 2 mm over tolerance)."""
    write_glb(tmp_path / "E.glb", M)
    path = write_manifest(tmp_path, [manifest_part("E", dims=(100.0, 80.0, 62.0))])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, settings_default).load()
    err = info.value
    assert err.part_id == "E"
    assert err.field == "dimensions_mm"
    assert "axis z" in err.message


@pytest.mark.req("ORD-05")
def test_sorted_sizes_mismatch_caught(tmp_path, settings_default):
    """GLB is 100 x 80 x 60; declared 100 x 80 x 50 (sorted: [50,80,100] vs [60,80,100]).

    This fails the dimension check (the axis-by-axis check catches it on axis z).
    """
    write_glb(tmp_path / "F.glb", M)
    path = write_manifest(tmp_path, [manifest_part("F", dims=(100.0, 80.0, 50.0))])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, settings_default).load()
    err = info.value
    assert err.part_id == "F"
    assert err.field == "dimensions_mm"
    # The axis-by-axis check catches this (z: 60 vs 50)
    assert "axis" in err.message.lower() or "sorted" in err.message.lower()


@pytest.mark.req("ORD-05")
def test_error_message_includes_measured_and_declared(tmp_path, settings_default):
    """The error message includes both the GLB-measured dims and the declared dims."""
    write_glb(tmp_path / "G.glb", M)  # 100 x 80 x 60
    path = write_manifest(tmp_path, [manifest_part("G", dims=(105.0, 80.0, 60.0))])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, settings_default).load()
    err = info.value
    # The message should include both the measured dims and the declared dims
    assert "(100" in err.message or "100.0" in err.message  # measured
    assert "(105" in err.message or "105.0" in err.message  # declared
