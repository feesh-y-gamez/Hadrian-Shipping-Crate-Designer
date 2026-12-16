"""End-to-end: the sample order through the real HTTP server on loopback (NFR-02, Appendix B).

A real uvicorn server is started on 127.0.0.1 on a free port, with the shipped config and
a temporary blueprint folder. The test then does what the page does, over HTTP, and checks
the reference scenario of spec §6.
"""

from __future__ import annotations

import socket
import threading
import time
from decimal import Decimal

import httpx
import pytest
import uvicorn

from crate_designer.checker.rules import check
from crate_designer.config import load_settings
from crate_designer.model.design import Design
from crate_designer.storage.local import LocalFolderStore
from crate_designer.web.app import create_app

# Appendix B: part -> (quantity per line, mass each in kg)
APPENDIX_B = {
    "PART-001": ([1, 4, 8], 21.5),
    "PART-002": ([1, 2, 4], 27.0),
    "PART-003": ([1, 4, 8], 11.8),
}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def server(tmp_path):
    """A real server on loopback; yields (base URL, settings, blueprint folder)."""
    settings = load_settings()
    folder = tmp_path / "blueprints"
    port = _free_port()
    config = uvicorn.Config(
        create_app(settings, LocalFolderStore(folder)),
        host="127.0.0.1",
        port=port,
        log_level="warning",
    )
    srv = uvicorn.Server(config)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not srv.started:
        assert thread.is_alive() and time.monotonic() < deadline, "server did not start"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", settings, folder
    srv.should_exit = True
    thread.join(timeout=10)


@pytest.mark.req("NFR-02", "NFR-09", "UI-08", "UI-01", "UI-02", "UI-03", "UI-05", "UI-06", "DEP-04")
def test_reference_scenario(server):
    base, settings, folder = server
    with httpx.Client(base_url=base, timeout=settings.runtime.ui_time_limit_s + 30) as http:
        assert http.get("/healthz").json() == {"ok": True}
        assert 'id="design-btn"' in http.get("/").text

        start = time.monotonic()
        r = http.post("/api/design")  # the button
        elapsed = time.monotonic() - start
        assert r.status_code == 200, r.text  # 200 means the checker passed (DES-12)
        d = r.json()

        # UI-08: click to blueprint saved within the limit
        assert elapsed < settings.runtime.ui_time_limit_s, f"{elapsed:.1f} s"

        # Appendix B: 9 lines, 33 parts, 621.9 kg, line by line
        assert len(d["lines"]) == 9 and d["total_parts"] == 33 and d["total_mass_kg"] == 621.9
        for pid, (qtys, mass) in APPENDIX_B.items():
            rows = [row for row in d["lines"] if row["part_id"] == pid]
            assert [row["quantity"] for row in rows] == qtys
            assert all(row["mass_kg"] == mass and row["packed_mm"] for row in rows)
        assert round(sum(row["line_mass_kg"] for row in d["lines"]), 1) == 621.9

        # the blueprint is served and saved where the page says (UI-06)
        bp = d["blueprint"]
        html = http.get(bp["url"]).text
        assert d["order_id"] in html and f"USD {d['total_cost']}" in html
        saved = folder / bp["filename"]
        assert saved.is_file() and bp["folder"] == str(folder)

    # NFR-09 (phase 1 part; /orders/<id> is phase 2, Q-46): a fresh client with no shared
    # state opens the blueprint and the current order by URL alone
    with httpx.Client(base_url=base, timeout=30) as fresh:
        assert fresh.get(bp["url"]).text == html
        assert fresh.get("/api/orders/current").json()["blueprint"]["filename"] == bp["filename"]

    # spec §6 reference scenario, from the stored design itself
    design = Design.model_validate_json(saved.with_name(saved.stem + ".design.json").read_text())
    assert check(design, settings).passed  # every crate passes the independent checker
    assert len(design.crates) == len(d["crates"])
    assert sum(len(c.placements) for c in design.crates) == 33  # every part placed once
    for c in design.crates:
        L, W, H = c.interior
        best_fit_m3 = (L - c.lengthened_mm) * W * H / 1e9
        assert best_fit_m3 <= c.baseline_volume_m3 * (1 + 1e-6)  # DES-15(a) compactness
        assert c.waste_ratio <= settings.design.max_waste_ratio  # DES-15(b)
    options = [design.chosen_split, *design.alternatives]
    assert any(o.crate_count == 1 for o in options)  # the single-crate option (SPL-06)
    assert design.total_cost <= min(o.total_cost for o in options)  # lowest cost (SPL-03)
    assert Decimal(d["total_cost"]) == design.total_cost.quantize(Decimal("0.01"))
