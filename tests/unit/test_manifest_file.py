"""Tests for intake/manifest_file.py and intake/geometry.py (ORD-01..09, UI-07 messages)."""

from __future__ import annotations

import json

import pytest

from crate_designer.errors import IntakeError
from crate_designer.intake.geometry import envelope
from crate_designer.intake.manifest_file import ManifestFileSource
from tests.unit.helpers import manifest_part, settings_with, write_glb, write_manifest

M = (0.1, 0.08, 0.06)  # metres, matches manifest_part() default dimensions_mm


def _load(tmp_path, parts, settings=None, glbs=None):
    for p in parts:
        glb = tmp_path / p["model"]
        if glbs is None or p["id"] in glbs:
            if not glb.exists():
                write_glb(glb, (glbs or {}).get(p["id"], M))
    path = write_manifest(tmp_path, parts)
    return ManifestFileSource(path, settings).load()


@pytest.fixture
def s(settings_default):
    return settings_default


@pytest.mark.req("ORD-05")
def test_envelope_converts_metres_to_mm(tmp_path):
    write_glb(tmp_path / "a.glb", (0.1, 0.08, 0.06))
    env = envelope(tmp_path / "a.glb", "P")
    assert env.dims() == pytest.approx((100.0, 80.0, 60.0), abs=0.01)


@pytest.mark.req("ORD-05", "UI-07")
def test_envelope_unreadable_model_names_part(tmp_path):
    (tmp_path / "junk.glb").write_bytes(b"not a glb at all")
    with pytest.raises(IntakeError) as info:
        envelope(tmp_path / "junk.glb", "P-9")
    assert info.value.part_id == "P-9" and info.value.field == "model"


@pytest.mark.req("ORD-03", "ORD-06", "ORD-07", "ORD-08")
def test_valid_manifest_becomes_an_order(tmp_path, s):
    parts = [
        manifest_part("A", suggested_quantities=[1, 4]),
        manifest_part("B", suggested_quantities=[2]),
    ]
    o = _load(tmp_path, parts, s)
    assert [(ln.line_no, ln.part_id, ln.quantity) for ln in o.lines] == [
        (1, "A", 1),
        (2, "A", 4),
        (3, "B", 2),
    ]
    assert o.total_parts == 7
    assert o.total_mass_kg == pytest.approx(5.0 * 7)
    assert o.po_number == "PO-ASSUMED-001" and o.customer == "Assumed customer"
    assert o.manifest_name == "parts.json"
    assert {"po_number", "customer"} <= set(o.assumed_fields)
    assert o.parts["A"].envelope.dims() == pytest.approx((100.0, 80.0, 60.0), abs=0.01)


@pytest.mark.req("ORD-06")
def test_missing_or_empty_quantities_give_one_line_of_default(tmp_path, s):
    parts = [manifest_part("A"), manifest_part("B", suggested_quantities=[])]
    o = _load(tmp_path, parts, s)
    assert [(ln.part_id, ln.quantity) for ln in o.lines] == [("A", 1), ("B", 1)]
    assert "A.quantity" in o.assumed_fields and "B.quantity" in o.assumed_fields


@pytest.mark.req("ORD-06", "CFG-04")
def test_default_quantity_comes_from_config(tmp_path):
    s3 = settings_with(
        tmp_path, ("default_quantity_if_missing = 1", "default_quantity_if_missing = 3")
    )
    o = _load(tmp_path, [manifest_part("A")], s3)
    assert o.lines[0].quantity == 3


@pytest.mark.req("ORD-06", "UI-07")
def test_quantity_below_one_is_rejected(tmp_path, s):
    with pytest.raises(IntakeError) as info:
        _load(tmp_path, [manifest_part("A", suggested_quantities=[2, 0])], s)
    assert info.value.part_id == "A" and info.value.field == "suggested_quantities"


@pytest.mark.req("ORD-07", "CFG-04")
def test_po_and_customer_come_from_config(tmp_path):
    cfg = settings_with(tmp_path, ('po_number = "PO-ASSUMED-001"', 'po_number = "PO-77"'),
                        ('customer = "Assumed customer"', 'customer = "Hadrian"'))  # fmt: skip
    o = _load(tmp_path, [manifest_part("A")], cfg)
    assert (o.po_number, o.customer) == ("PO-77", "Hadrian")


@pytest.mark.req("ORD-08")
def test_order_id_is_stable_and_tracks_inputs(tmp_path, s):
    parts = [manifest_part("A", suggested_quantities=[1, 2])]
    a = _load(tmp_path, parts, s)
    b = ManifestFileSource(tmp_path / "parts.json", s).load()
    assert a.order_id == b.order_id
    assert a.order_id.startswith("ORD-") and len(a.order_id) == 14
    int(a.order_id[4:], 16)  # hex digits
    c = _load(tmp_path, [manifest_part("A", suggested_quantities=[1, 3])], s)
    assert c.order_id != a.order_id
    cfg = settings_with(tmp_path, ('po_number = "PO-ASSUMED-001"', 'po_number = "PO-OTHER"'))
    d = ManifestFileSource(tmp_path / "parts.json", cfg).load()
    assert d.order_id != c.order_id


@pytest.mark.req("ORD-09")
def test_mass_is_the_supplied_mass_not_volume_times_density(tmp_path, s):
    """Box 100x80x60 mm in steel would be 0.00048 m3 x 7850 = 3.768 kg; the manifest says 12.5."""
    part = manifest_part("A", mass_kg=12.5, density_kg_m3=7850)
    o = _load(tmp_path, [part], s)
    assert o.parts["A"].mass_kg == 12.5


@pytest.mark.req("ORD-05")
def test_dimension_tolerance_boundary(tmp_path, s):
    """GLB is 100 mm; declared 101.0 is within 1 mm; declared 101.5 is not."""
    _load(tmp_path, [manifest_part("A", dims=(101.0, 80.0, 60.0))], s, glbs={"A": M})
    with pytest.raises(IntakeError) as info:
        _load(tmp_path, [manifest_part("B", dims=(101.5, 80.0, 60.0))], s, glbs={"B": M})
    assert info.value.part_id == "B" and info.value.field == "dimensions_mm"
    assert "axis x" in info.value.message


@pytest.mark.req("ORD-05")
def test_dimension_mismatch_names_the_axis(tmp_path, s):
    with pytest.raises(IntakeError) as info:
        _load(tmp_path, [manifest_part("A", dims=(100.0, 80.0, 70.0))], s)
    assert "axis z" in info.value.message


@pytest.mark.req("ORD-04", "UI-07")
def test_model_path_outside_manifest_folder_refused(tmp_path, s):
    sub = tmp_path / "sub"
    sub.mkdir()
    write_glb(tmp_path / "outside.glb", M)
    path = write_manifest(sub, [manifest_part("A", model="../outside.glb")])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, s).load()
    assert info.value.code == "model_path_outside_manifest"
    assert info.value.part_id == "A" and info.value.field == "model"


@pytest.mark.req("ORD-04")
def test_model_in_subfolder_loads(tmp_path, s):
    (tmp_path / "models").mkdir()
    write_glb(tmp_path / "models" / "a.glb", M)
    path = write_manifest(tmp_path, [manifest_part("A", model="models/a.glb")])
    assert ManifestFileSource(path, s).load().parts["A"].model_path == "models/a.glb"


@pytest.mark.req("ORD-03", "UI-07")
def test_missing_model_file(tmp_path, s):
    path = write_manifest(tmp_path, [manifest_part("A")])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, s).load()
    assert info.value.part_id == "A" and "not found" in info.value.message


@pytest.mark.req("ORD-03", "UI-07")
def test_duplicate_part_id(tmp_path, s):
    with pytest.raises(IntakeError) as info:
        _load(tmp_path, [manifest_part("A"), manifest_part("A")], s)
    assert info.value.part_id == "A" and info.value.field == "id"


@pytest.mark.req("ORD-03", "UI-07")
@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"mass_kg": 0}, "mass_kg"),
        ({"mass_kg": -2}, "mass_kg"),
        ({"dimensions_mm": [1, 2]}, "dimensions_mm"),
        ({"name": ""}, "name"),
        ({"material": ""}, "material"),
    ],
)
def test_invalid_field_names_part_and_field(tmp_path, s, override, field):
    path = write_manifest(tmp_path, [manifest_part("A", **override)])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, s).load()
    assert info.value.part_id == "A"
    assert info.value.field == field or info.value.field in ("0", "1", "2")


@pytest.mark.req("ORD-03", "UI-07")
def test_missing_required_field(tmp_path, s):
    part = manifest_part("A")
    del part["model"]
    path = write_manifest(tmp_path, [part])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, s).load()
    assert info.value.field == "model" and info.value.part_id == "A"


@pytest.mark.req("ORD-03", "UI-07")
def test_empty_parts_list_and_bad_json_and_missing_file(tmp_path, s):
    path = write_manifest(tmp_path, [])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, s).load()
    assert info.value.field == "parts" and info.value.part_id is None
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(bad, s).load()
    assert "not valid JSON" in info.value.message
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(tmp_path / "missing.json", s).load()
    assert "cannot read manifest" in info.value.message


@pytest.mark.req("ORD-03")
def test_top_level_must_be_an_object(tmp_path, s):
    p = tmp_path / "list.json"
    p.write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(IntakeError) as info:  # was an uncaught IndexError (bug fixed in P0)
        ManifestFileSource(p, s).load()
    assert info.value.field == "manifest" and info.value.part_id is None


@pytest.mark.req("ORD-05", "UI-07")
def test_corrupt_glb_reports_part(tmp_path, s):
    (tmp_path / "A.glb").write_bytes(b"garbage")
    path = write_manifest(tmp_path, [manifest_part("A")])
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(path, s).load()
    assert info.value.part_id == "A"


@pytest.mark.req("ORD-01", "ORD-06", "ORD-03")
def test_sample_manifest_gives_nine_lines(settings_default):
    o = ManifestFileSource(settings_default.runtime.manifest_path, settings_default).load()
    assert [ln.quantity for ln in o.lines] == [1, 4, 8, 1, 2, 4, 1, 4, 8]
    assert o.total_parts == 33
    assert round(o.total_mass_kg, 1) == 621.9  # 21.5*13 + 27*7 + 11.8*13 = 279.5+189+153.4


@pytest.mark.req("ORD-01")
def test_manifest_location_comes_from_config(tmp_path):
    from crate_designer.pipeline import load_order

    write_glb(tmp_path / "A.glb", M)
    mpath = write_manifest(tmp_path, [manifest_part("A")])
    cfg = settings_with(
        tmp_path,
        ('manifest_path = "../Sample Parts/parts.json"', f'manifest_path = "{mpath.name}"'),
    )
    assert list(load_order(cfg).parts) == ["A"]
