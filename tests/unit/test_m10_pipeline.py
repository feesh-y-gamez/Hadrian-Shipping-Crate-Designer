"""Tests for pipeline.py: run flow with checker, storage and logging (NFR-05, BLP-13, DES-12).

The pipeline now calls the M7 checker and raises CheckFailed before rendering or storing if any
rule fails (spec §2.3, §4.9). Every run logs run_start, steps (intake, geometry, split, check,
render, store) with duration_ms, then run_end or run_failed with the step, error and rule.
"""

from __future__ import annotations

import json

import pytest

from crate_designer.checker.rules import CheckReport, CheckResult
from crate_designer.errors import CheckFailed, DesignError, IntakeError
from crate_designer.logging_setup import setup_logging
from crate_designer.pipeline import check_failed, run
from crate_designer.storage.memory import InMemoryStore
from tests.unit.helpers import manifest_part, settings_with, write_glb, write_manifest


@pytest.mark.req("DES-12")
def test_check_failed():
    """check_failed: creates CheckFailed with every failure listed, first rule in .rule."""
    report = CheckReport(
        passed=False,
        results=[
            CheckResult(
                rule_id="DES-01", crate_no=1, ok=False, reason="member M1 not in catalog"
            ),
            CheckResult(
                rule_id="DES-10", crate_no=1, ok=False, reason="bearer B1 load exceeds capacity"
            ),
            CheckResult(
                rule_id="DES-10", crate_no=2, ok=False, reason="deck D1 load exceeds capacity"
            ),
        ],
    )
    exc = check_failed(report)
    assert isinstance(exc, CheckFailed)
    assert exc.rule == "DES-01"
    assert "3 failed" in exc.message
    assert "DES-01 crate 1: member M1 not in catalog" in exc.message
    assert "DES-10 crate 1: bearer B1 load exceeds capacity" in exc.message
    assert "DES-10 crate 2: deck D1 load exceeds capacity" in exc.message


@pytest.mark.req("NFR-05", "BLP-13", "BLP-14", "DES-12", "DES-16")
def test_run(tmp_path, settings_default, monkeypatch):
    """run: successful run logs all steps, stores blueprint; check failure logs run_failed and
    stores nothing; intake/design errors name the step."""

    # Set up a small test order
    test_dir = tmp_path / "test_run"
    test_dir.mkdir()
    write_glb(test_dir / "A.glb", (0.1, 0.08, 0.06))  # 100x80x60 mm
    manifest_path = write_manifest(test_dir, [manifest_part("A", suggested_quantities=[1])])

    # Configure settings with the test manifest (use forward slashes for TOML)
    cfg = settings_with(
        tmp_path,
        (
            'manifest_path = "../Sample Parts/parts.json"',
            f'manifest_path = "{str(manifest_path).replace(chr(92), "/")}"',
        ),
    )

    # Set up logging to tmp_path
    log_path = setup_logging(tmp_path / "logs")

    # Case 1: successful run
    store = InMemoryStore()
    result = run(cfg, store)

    assert result.order.order_id.startswith("ORD-")
    assert len(result.design.crates) > 0
    assert result.report.passed
    assert result.blueprint.filename.startswith(result.order.order_id)

    # Blueprint was stored
    assert store.latest(result.order.order_id) is not None
    html = store.open(result.blueprint.filename).decode("utf-8")
    assert "<html" in html.lower()
    # Design JSON was also stored
    design_json_name = result.blueprint.filename[:-5] + ".design.json"
    design_json = store.open(design_json_name).decode("utf-8")
    assert '"crates"' in design_json

    # Parse log lines
    log_lines = [
        json.loads(line) for line in log_path.read_text(encoding="utf-8").strip().split("\n")
    ]

    # Find the lines for this run (by order_id)
    run_lines = [line for line in log_lines if line.get("order_id") == result.order.order_id]

    # Check log structure: run_start, steps (intake, geometry, split, check, render, store), run_end
    events = [line["event"] for line in run_lines]
    assert events == ["run_start", "step", "step", "step", "step", "step", "step", "run_end"]

    # Check run_start
    start_line = run_lines[0]
    assert start_line["event"] == "run_start"
    assert start_line["parts"] == 1

    # Check steps
    steps = [line for line in run_lines if line["event"] == "step"]
    step_names = [s["step"] for s in steps]
    assert step_names == ["intake", "geometry", "split", "check", "render", "store"]

    # All steps have duration_ms
    for step in steps:
        assert "duration_ms" in step
        assert isinstance(step["duration_ms"], (int, float))
        assert step["duration_ms"] >= 0

    # Check step has passed and failures count
    check_step = [s for s in steps if s["step"] == "check"][0]
    assert check_step["passed"] is True
    assert check_step["failures"] == 0

    # Store step has file
    store_step = [s for s in steps if s["step"] == "store"][0]
    assert store_step["file"] == result.blueprint.filename

    # Check run_end
    end_line = run_lines[-1]
    assert end_line["event"] == "run_end"
    assert "duration_ms" in end_line
    assert end_line["file"] == result.blueprint.filename

    # Case 2: check failure - tamper with the design to make the checker reject it
    # We'll monkeypatch the check function to return a failure
    from crate_designer import pipeline

    def failing_check(design, settings):
        return CheckReport(
            passed=False,
            results=[
                CheckResult(
                    rule_id="DES-01",
                    crate_no=1,
                    ok=False,
                    reason="test: catalog item missing",
                ),
            ],
        )

    # Use context manager to scope the monkeypatch
    # Monkeypatch where check is used (in pipeline), not where it's defined
    with monkeypatch.context() as m:
        m.setattr(pipeline, "check", failing_check)

        # Clear the log
        log_path.write_text("", encoding="utf-8")

        # Run again - should fail at check step
        store2 = InMemoryStore()
        with pytest.raises(CheckFailed) as exc_info:
            run(cfg, store2)

        assert exc_info.value.rule == "DES-01"
        assert "1 failed" in exc_info.value.message
        assert "test: catalog item missing" in exc_info.value.message

        # Nothing was stored
        assert len(store2.files) == 0

        # Parse log lines for the failed run
        log_lines2 = [
            json.loads(line)
            for line in log_path.read_text(encoding="utf-8").strip().split("\n")
            if line
        ]
        assert len(log_lines2) > 0

        # Last line should be run_failed at check step
        failed_line = log_lines2[-1]
        assert failed_line["event"] == "run_failed"
        assert failed_line["step"] == "check"
        assert failed_line["code"] == "check_failed"
        assert failed_line["rule"] == "DES-01"
        assert "duration_ms" in failed_line

        # run_start and steps before check should still be there
        events2 = [line["event"] for line in log_lines2]
        assert "run_start" in events2
        assert "run_end" not in events2  # no run_end because it failed

    # Case 3: intake error
    # Create a manifest with a missing GLB in a separate directory
    bad_dir = tmp_path / "bad_manifest"
    bad_dir.mkdir()
    bad_manifest_path = write_manifest(bad_dir, [manifest_part("B", model="missing.glb")])
    cfg_bad = settings_with(
        tmp_path,
        (
            'manifest_path = "../Sample Parts/parts.json"',
            f'manifest_path = "{str(bad_manifest_path).replace(chr(92), "/")}"',
        ),
        name="cfg_bad.toml",
    )

    log_path.write_text("", encoding="utf-8")
    store3 = InMemoryStore()

    with pytest.raises(IntakeError) as exc_info2:
        run(cfg_bad, store3)

    assert "not found" in exc_info2.value.message
    assert exc_info2.value.part_id == "B"

    # Check log: run_failed at intake step
    log_lines3 = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").strip().split("\n")
        if line
    ]
    failed_line3 = [line for line in log_lines3 if line["event"] == "run_failed"][0]
    assert failed_line3["step"] == "intake"
    assert failed_line3["code"] == "intake_error"
    assert failed_line3["part_id"] == "B"
    assert failed_line3["order_id"] is None  # order not loaded yet

    # Nothing was stored
    assert len(store3.files) == 0

    # Case 4: design error
    # Monkeypatch design_order to raise DesignError
    from crate_designer import pipeline

    def failing_design_order(order, settings):
        raise DesignError("Part too large for crate", rule="DES-16", part_id="A")

    with monkeypatch.context() as m:
        m.setattr(pipeline, "design_order", failing_design_order)

        log_path.write_text("", encoding="utf-8")
        store4 = InMemoryStore()

        with pytest.raises(DesignError) as exc_info3:
            run(cfg, store4)

        assert exc_info3.value.rule == "DES-16"
        assert exc_info3.value.part_id == "A"

        # Check log: run_failed at split step (design happens during split)
        log_lines4 = [
            json.loads(line)
            for line in log_path.read_text(encoding="utf-8").strip().split("\n")
            if line
        ]
        failed_line4 = [line for line in log_lines4 if line["event"] == "run_failed"][0]
        assert failed_line4["step"] == "split"
        assert failed_line4["code"] == "design_error"
        assert failed_line4["rule"] == "DES-16"
        assert failed_line4["part_id"] == "A"
        assert failed_line4["order_id"].startswith("ORD-")  # order was loaded

        # Nothing was stored
        assert len(store4.files) == 0

    # Case 5: internal error (generic exception)
    # Monkeypatch render to raise RuntimeError (we already have pipeline imported)
    def failing_render(design, order, settings):
        raise RuntimeError("Unexpected rendering failure")

    with monkeypatch.context() as m:
        m.setattr(pipeline, "render", failing_render)

        log_path.write_text("", encoding="utf-8")
        store5 = InMemoryStore()

        with pytest.raises(RuntimeError) as exc_info4:
            run(cfg, store5)

        assert "Unexpected rendering failure" in str(exc_info4.value)

        # Check log: run_failed at render step with internal_error
        log_lines5 = [
            json.loads(line)
            for line in log_path.read_text(encoding="utf-8").strip().split("\n")
            if line
        ]
        failed_line5 = [line for line in log_lines5 if line["event"] == "run_failed"][0]
        assert failed_line5["step"] == "render"
        assert failed_line5["code"] == "internal_error"
        assert failed_line5["message"] == "RuntimeError"  # exception type name
        assert failed_line5["order_id"].startswith("ORD-")

        # Nothing was stored
        assert len(store5.files) == 0


@pytest.mark.req("NFR-05")
def test_manifest_source_tracks_geometry_ms(tmp_path, settings_default):
    """ManifestFileSource.geometry_ms: tracks time spent reading GLBs during load."""
    from crate_designer.intake.manifest_file import ManifestFileSource

    # Create a small order with two parts
    write_glb(tmp_path / "A.glb", (0.1, 0.08, 0.06))
    write_glb(tmp_path / "B.glb", (0.15, 0.1, 0.08))
    manifest_path = write_manifest(
        tmp_path,
        [
            manifest_part("A", model="A.glb", dims=(100.0, 80.0, 60.0), suggested_quantities=[1]),
            manifest_part("B", model="B.glb", dims=(150.0, 100.0, 80.0), suggested_quantities=[1]),
        ],
    )

    cfg = settings_with(
        tmp_path,
        (
            'manifest_path = "../Sample Parts/parts.json"',
            f'manifest_path = "{str(manifest_path).replace(chr(92), "/")}"',
        ),
    )

    source = ManifestFileSource(cfg.runtime.manifest_path, cfg)

    # Before load, geometry_ms is 0
    assert source.geometry_ms == 0.0

    # Load the order
    source.load()

    # After load, geometry_ms should be positive (time to read 2 GLBs)
    assert source.geometry_ms > 0
    assert isinstance(source.geometry_ms, float)

    # Load again - geometry_ms should reset and be a new value
    source.load()
    assert source.geometry_ms > 0
    # It should be in a reasonable range (reading the same files)
    # Timing can vary significantly due to disk caching and other factors
    assert source.geometry_ms < 100.0  # sanity check: less than 100ms for 2 small GLBs
