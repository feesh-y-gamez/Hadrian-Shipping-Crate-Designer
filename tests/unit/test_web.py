"""Tests for web/app.py and web/routes.py (UI-01..07, DEP-04, DEP-06, BLP-15)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from crate_designer.storage.local import LocalFolderStore
from crate_designer.storage.memory import InMemoryStore
from crate_designer.web.app import create_app
from tests.unit.helpers import manifest_part, settings_with, write_glb, write_manifest


@pytest.fixture
def client(settings_default):
    return TestClient(create_app(settings_default, InMemoryStore()))


@pytest.fixture
def small_settings(tmp_path):
    """A config whose manifest is one tiny part, so tests are quick and the totals are known."""
    write_glb(tmp_path / "A.glb", (0.1, 0.08, 0.06))
    mpath = write_manifest(tmp_path, [manifest_part("A", mass_kg=2.0, suggested_quantities=[3])])
    return settings_with(
        tmp_path,
        ('manifest_path = "../Sample Parts/parts.json"', f'manifest_path = "{mpath.name}"'),
    ), tmp_path


@pytest.mark.req("UI-01")
def test_index_page_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert 'id="design-btn"' in r.text


@pytest.mark.req("DEP-04")
def test_healthz_ok_and_not_writable(settings_default):
    assert TestClient(create_app(settings_default, InMemoryStore())).get("/healthz").json() == {
        "ok": True
    }

    class Broken(InMemoryStore):
        def writable(self):
            return False

    r = TestClient(create_app(settings_default, Broken())).get("/healthz")
    assert r.status_code == 503 and r.json() == {"ok": False, "reason": "store not writable"}


@pytest.mark.req("UI-02", "UI-03", "ORD-01", "NFR-06")
def test_current_order_summary_for_sample(client, tmp_path):
    """UI-02: manifest rows with line_mass_kg; packed_mm is None until designed (Appendix B).
    NFR-06: part name with <script> round-trips as plain text in JSON."""
    d = client.get("/api/orders/current").json()
    assert d["total_parts"] == 33 and d["total_mass_kg"] == 621.9
    assert d["po_number"] == "PO-ASSUMED-001" and d["customer"] == "Assumed customer"
    assert len(d["lines"]) == 9 and d["blueprint"] is None
    first = d["lines"][0]
    assert first["part_id"] == "PART-001" and first["quantity"] == 1 and first["mass_kg"] == 21.5
    assert first["line_mass_kg"] == 21.5  # UI-02: line mass = mass_kg × qty
    assert first["dimensions_mm"] == [360.0, 220.0, 258.0]
    assert first["packed_mm"] is None  # not designed yet
    # UI-02 Appendix B: line masses sum to total (279.5 + 189.0 + 153.4 = 621.9)
    line_masses = [ln["line_mass_kg"] for ln in d["lines"]]
    assert sum(line_masses) == 621.9

    # NFR-06: a manifest part name with <script> is shown as plain text in JSON
    write_glb(tmp_path / "X.glb", (0.1, 0.08, 0.06))
    mpath = write_manifest(
        tmp_path,
        [manifest_part("X", name="<script>alert('xss')</script>", dims=(100.0, 80.0, 60.0))],
    )
    cfg = settings_with(
        tmp_path,
        ('manifest_path = "../Sample Parts/parts.json"', f'manifest_path = "{mpath.name}"'),
    )
    c2 = TestClient(create_app(cfg, InMemoryStore()))
    d2 = c2.get("/api/orders/current").json()
    # The name field in JSON contains the literal string, not escaped HTML
    assert d2["lines"][0]["name"] == "<script>alert('xss')</script>"
    r2 = c2.post("/api/design")
    assert r2.status_code == 200
    assert r2.json()["lines"][0]["name"] == "<script>alert('xss')</script>"


@pytest.mark.req("UI-02", "UI-05", "UI-06", "CST-07")
def test_design_response_matches_blueprint_and_store(small_settings):
    """UI-02: packed_mm from design; line_mass_kg = mass × qty."""
    settings, tmp = small_settings
    store = LocalFolderStore(tmp / "bp")
    c = TestClient(create_app(settings, store))
    r = c.post("/api/design")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["total_parts"] == 3 and d["currency"] == "USD"
    assert len(d["crates"]) == 1
    crate = d["crates"][0]
    assert crate["crate_no"] == 1 and len(crate["outer_mm"]) == 3 and crate["gross_kg"] > 6
    assert d["total_cost"] == crate["cost"]  # one crate: total equals the crate line
    assert float(d["total_cost"]) > 0 and d["total_gross_kg"] == round(crate["gross_kg"], 1)
    assert d["notes"] == [] and d["blueprint"]["folder"] == str(tmp / "bp")  # Q-45: none left
    html = c.get(d["blueprint"]["url"]).text
    assert f"USD {crate['cost']}" in html  # page figures equal blueprint figures
    assert (tmp / "bp" / d["blueprint"]["filename"]).is_file()
    # a "restart" (new app, same folder) still finds the blueprint (DEP-06)
    c2 = TestClient(create_app(settings, LocalFolderStore(tmp / "bp")))
    assert (
        c2.get("/api/orders/current").json()["blueprint"]["filename"] == d["blueprint"]["filename"]
    )
    # UI-02: packed_mm is the packed unit outer from the design; line_mass = mass × qty
    line = d["lines"][0]
    assert line["part_id"] == "A" and line["quantity"] == 3 and line["mass_kg"] == 2.0
    assert line["line_mass_kg"] == 6.0  # 2.0 × 3
    assert line["packed_mm"] is not None and len(line["packed_mm"]) == 3
    # packed_mm should be envelope + 2×wrap + 2×box_wall (default: +2×10 + 2×7 = +34 mm per axis)
    # small fixture: A.glb is (100, 80, 60) mm
    for i, env_dim in enumerate([100.0, 80.0, 60.0]):
        assert line["packed_mm"][i] == env_dim + 34.0


@pytest.mark.req("BLP-14")
def test_two_runs_make_two_blueprints(small_settings):
    settings, tmp = small_settings
    c = TestClient(create_app(settings, LocalFolderStore(tmp / "bp")))
    a = c.post("/api/design").json()["blueprint"]["filename"]
    b = c.post("/api/design").json()["blueprint"]["filename"]
    assert a != b and len(list((tmp / "bp").glob("*.html"))) == 2
    assert c.get("/api/orders/current").json()["blueprint"]["filename"] == b


@pytest.mark.req("UI-07", "ORD-03")
def test_domain_error_is_422_with_field_and_part(tmp_path, settings_default):
    write_glb(tmp_path / "A.glb", (0.1, 0.08, 0.06))
    mpath = write_manifest(tmp_path, [manifest_part("A", dims=(100.0, 80.0, 99.0))])
    cfg = settings_with(
        tmp_path,
        ('manifest_path = "../Sample Parts/parts.json"', f'manifest_path = "{mpath.name}"'),
    )
    c = TestClient(create_app(cfg, InMemoryStore()))
    for call in (lambda: c.get("/api/orders/current"), lambda: c.post("/api/design")):
        r = call()
        assert r.status_code == 422
        body = r.json()
        assert body["code"] == "intake_error" and body["part_id"] == "A"
        assert body["field"] == "dimensions_mm" and "Traceback" not in r.text


@pytest.mark.req("UI-07", "DES-16", "DES-17")
def test_design_error_is_422_with_rule(tmp_path):
    write_glb(tmp_path / "A.glb", (0.1, 0.1, 0.1))
    # 31 kg is over box_max_part_kg (30): pack_part raises DesignError DES-17
    mpath = write_manifest(tmp_path, [manifest_part("A", dims=(100.0, 100.0, 100.0), mass_kg=31.0)])
    cfg = settings_with(
        tmp_path,
        ('manifest_path = "../Sample Parts/parts.json"', f'manifest_path = "{mpath.name}"'),
    )
    store = InMemoryStore()
    r = TestClient(create_app(cfg, store)).post("/api/design")
    assert r.status_code == 422
    assert r.json()["rule"] == "DES-17" and r.json()["part_id"] == "A"
    assert store.files == {}  # nothing published on failure


@pytest.mark.req("UI-07")
def test_unexpected_error_is_500_without_trace(settings_default, monkeypatch):
    from crate_designer import pipeline

    def boom(*_a, **_k):
        raise RuntimeError("secret internals")

    monkeypatch.setattr(pipeline, "run", boom)
    r = TestClient(
        create_app(settings_default, InMemoryStore()), raise_server_exceptions=False
    ).post("/api/design")
    assert r.status_code == 500
    assert r.json()["code"] == "internal_error"
    assert "secret internals" not in r.text and "Traceback" not in r.text


@pytest.mark.req("BLP-13")
def test_blueprint_route_404_for_unsafe_or_missing(client):
    for path in ("/blueprints/../etc/passwd", "/blueprints/..%2Fsecret.html",
        "/blueprints/nothing.html",
                 "/blueprints/ORD-0123456789_20260101T000000Z.html"):  # fmt: skip
        assert client.get(path).status_code == 404, path


@pytest.mark.req("BLP-15")
def test_blueprint_served_as_html(small_settings):
    settings, _ = small_settings
    c = TestClient(create_app(settings, InMemoryStore()))
    url = c.post("/api/design").json()["blueprint"]["url"]
    r = c.get(url)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert r.text.lstrip().lower().startswith("<!doctype html")


@pytest.mark.req("UI-04", "NFR-06")
def test_page_has_no_quantity_controls_or_model_viewer(client):
    """UI-04: no controls or model viewer. NFR-06: app.js uses textContent only, never innerHTML."""
    page = client.get("/").text.lower()
    assert "<input" not in page and "<select" not in page and "<canvas" not in page
    assert "model-viewer" not in page
    # NFR-06: app.js only uses textContent (line 7, 18, 24, etc.), never innerHTML, so the browser
    # will render injected text as plain text, not execute it
    from pathlib import Path

    app_js = (
        Path(__file__).parents[2] / "src" / "crate_designer" / "web" / "static" / "app.js"
    ).read_text()
    assert "textContent" in app_js
    # Check that innerHTML/outerHTML/insertAdjacentHTML are not used in code (skip comment lines)
    for line in app_js.splitlines():
        if "//" in line:
            line = line[: line.index("//")]  # strip comment
        assert (
            "innerHTML" not in line and "outerHTML" not in line and "insertAdjacentHTML" not in line
        )


@pytest.mark.req("UI-02")
def test_packed_sizes_from_design(small_settings):
    """_packed_sizes(design) returns part_id → packed outer size from the design's units."""
    from crate_designer.web.routes import _packed_sizes

    settings, tmp = small_settings
    store = LocalFolderStore(tmp / "bp")
    # Also get the internal design to test _packed_sizes directly
    from crate_designer import pipeline

    res = pipeline.run(settings, store)
    packed = _packed_sizes(res.design)
    assert "A" in packed and len(packed["A"]) == 3
    # The small fixture has one part A, envelope (100, 80, 60), packed = envelope + 34 per axis
    assert packed["A"] == [134.0, 114.0, 94.0]
