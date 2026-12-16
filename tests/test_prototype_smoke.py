"""Smoke tests for the end-to-end prototype (log #32).

They prove the thin slice works; the milestone tests M1-M12 replace them with
real per-requirement tests.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from crate_designer.config import load_settings
from crate_designer.design.designer import design_order
from crate_designer.pipeline import load_order
from crate_designer.storage.memory import InMemoryStore
from crate_designer.web.app import create_app


@pytest.fixture(scope="module")
def settings():
    return load_settings()


@pytest.fixture(scope="module")
def order(settings):
    return load_order(settings)


@pytest.mark.req("ORD-01", "ORD-06")
def test_sample_order_loads(order):
    assert len(order.lines) == 9
    assert order.total_parts == 33
    assert round(order.total_mass_kg, 1) == 621.9


@pytest.mark.req("SPL-01", "DES-17")
def test_every_part_is_placed_once_in_its_own_box(order, settings):
    design = design_order(order, settings)
    placed = sum(len(c.placements) for c in design.crates)
    assert placed == order.total_parts
    for c in design.crates:
        for u in c.units:
            assert all(abs(o - e - 34) < 1e-6 for o, e in zip(u.outer, u.envelope, strict=True))


def test_boxes_fit_inside_and_do_not_overlap(order, settings):
    for c in design_order(order, settings).crates:
        L, W, H = c.interior
        # M8: a crate can have several tiers, so boxes are compared in 3D
        boxes = [
            (p.x, p.y, p.z, p.x + p.size[0], p.y + p.size[1], p.z + p.size[2]) for p in c.placements
        ]
        for x0, y0, z0, x1, y1, z1 in boxes:
            assert x0 >= 0 and y0 >= 0 and z0 >= 0 and x1 <= L and y1 <= W and z1 <= H
        for i, a in enumerate(boxes):
            for b in boxes[i + 1 :]:
                assert any(a[k + 3] <= b[k] or b[k + 3] <= a[k] for k in range(3))


@pytest.mark.req("DES-14")
def test_design_is_deterministic(order, settings):
    # Sample order: 2 runs (each takes ~4.4s)
    assert design_order(order, settings) == design_order(order, settings)

    # DES-14: 10 identical designs for a small order
    from tests.unit.helpers import order_in_code

    small_order = order_in_code(
        ("A", 2.0, (100.0, 80.0, 60.0), 3),
        ("B", 5.0, (150.0, 120.0, 80.0), 2),
    )
    first = design_order(small_order, settings)
    first_json = first.model_dump_json()
    for _ in range(9):
        assert design_order(small_order, settings).model_dump_json() == first_json


def test_one_click_through_the_web_app(settings):
    store = InMemoryStore()
    client = TestClient(create_app(settings, store))
    assert client.get("/").status_code == 200
    assert client.get("/healthz").json()["ok"] is True
    current = client.get("/api/orders/current").json()
    assert current["total_parts"] == 33 and current["blueprint"] is None

    res = client.post("/api/design")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["crates"] and float(data["total_cost"]) > 0
    page = client.get(data["blueprint"]["url"])
    assert page.status_code == 200
    html = page.text
    assert "Packing list" in html and "Cut list" in html
    # every PROTOTYPE note is closed (M8, M10), so no banner (Q-45); placeholders stay labelled
    assert "PROTOTYPE" not in html and "assumed placeholder rates" in html
    assert "http://" not in html and "https://" not in html  # self-contained (A6)
    assert client.get("/api/orders/current").json()["blueprint"]["filename"]
    assert client.get("/blueprints/..%2Fsecret.html").status_code == 404
