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


@pytest.mark.req("UI-03", "ORD-01")
def test_current_order_summary_for_sample(client):
    d = client.get("/api/orders/current").json()
    assert d["total_parts"] == 33 and d["total_mass_kg"] == 621.9
    assert d["po_number"] == "PO-ASSUMED-001" and d["customer"] == "Assumed customer"
    assert len(d["lines"]) == 9 and d["blueprint"] is None
    first = d["lines"][0]
    assert first["part_id"] == "PART-001" and first["quantity"] == 1 and first["mass_kg"] == 21.5
    assert first["dimensions_mm"] == [360.0, 220.0, 258.0]


@pytest.mark.req("UI-05", "UI-06", "CST-07")
def test_design_response_matches_blueprint_and_store(small_settings):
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
    assert d["notes"] and d["blueprint"]["folder"] == str(tmp / "bp")
    html = c.get(d["blueprint"]["url"]).text
    assert f"USD {crate['cost']}" in html  # page figures equal blueprint figures
    assert (tmp / "bp" / d["blueprint"]["filename"]).is_file()
    # a "restart" (new app, same folder) still finds the blueprint (DEP-06)
    c2 = TestClient(create_app(settings, LocalFolderStore(tmp / "bp")))
    assert (
        c2.get("/api/orders/current").json()["blueprint"]["filename"] == d["blueprint"]["filename"]
    )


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


@pytest.mark.req("UI-04")
def test_page_has_no_quantity_controls_or_model_viewer(client):
    page = client.get("/").text.lower()
    assert "<input" not in page and "<select" not in page and "<canvas" not in page
    assert "model-viewer" not in page
