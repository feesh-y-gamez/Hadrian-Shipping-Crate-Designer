"""Tests for logging_setup.py: JSON-lines logging (NFR-05, spec §4.9)."""

from __future__ import annotations

import json
import logging

import pytest

from crate_designer.logging_setup import JsonFormatter, event, setup_logging


@pytest.mark.req("NFR-05")
def test_json_formatter_format():
    """JsonFormatter.format: ts (UTC ISO 8601), level, event, fields, error (if exception)."""
    formatter = JsonFormatter()

    # Normal record with no fields
    rec = logging.LogRecord(
        "test", logging.INFO, "file.py", 10, "simple event", (), None
    )
    rec.created = 1234567890.123  # fixed timestamp
    line = json.loads(formatter.format(rec))
    assert line["ts"] == "2009-02-13T23:31:30.123+00:00"
    assert line["level"] == "INFO"
    assert line["event"] == "simple event"
    assert "error" not in line

    # Record with fields
    rec2 = logging.LogRecord(
        "test", logging.WARNING, "file.py", 20, "event with data", (), None
    )
    rec2.created = 1234567890.456
    rec2.fields = {"order_id": "ORD-1234567890", "step": "intake", "duration_ms": 123.4}
    line2 = json.loads(formatter.format(rec2))
    assert line2["event"] == "event with data"
    assert line2["level"] == "WARNING"
    assert line2["order_id"] == "ORD-1234567890"
    assert line2["step"] == "intake"
    assert line2["duration_ms"] == 123.4

    # Record with exception
    try:
        raise ValueError("test error")
    except ValueError:
        import sys
        rec3 = logging.LogRecord(
            "test", logging.ERROR, "file.py", 30, "failed", (), None
        )
        rec3.exc_info = sys.exc_info()
        rec3.created = 1234567890.789
        line3 = json.loads(formatter.format(rec3))
        assert line3["event"] == "failed"
        assert line3["level"] == "ERROR"
        assert "error" in line3
        assert "ValueError: test error" in line3["error"]
        assert "Traceback" in line3["error"]


@pytest.mark.req("NFR-05")
def test_setup_logging(tmp_path):
    """setup_logging: creates log_dir, writes to log_dir/crate_designer.log and console,
    replaces handlers on second call."""
    log_dir = tmp_path / "logs"
    assert not log_dir.exists()

    # First call: creates folder and returns path
    path = setup_logging(log_dir)
    assert path == log_dir / "crate_designer.log"
    assert log_dir.is_dir()

    # Log something
    log = logging.getLogger("crate_designer")
    event(log, "test_event", order_id="ORD-test", value=42)

    # File exists and has JSON line
    assert path.exists()
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").strip().split("\n")]
    assert len(lines) == 1
    assert lines[0]["event"] == "test_event"
    assert lines[0]["order_id"] == "ORD-test"
    assert lines[0]["value"] == 42

    # Second call: replaces handlers (no duplicate writes)
    path2 = setup_logging(log_dir)
    assert path2 == path
    event(log, "second_event")
    lines2 = [json.loads(line) for line in path.read_text(encoding="utf-8").strip().split("\n")]
    # Should have 2 lines total (one from first setup, one from second), not 3
    # (which would happen if handlers weren't replaced)
    assert len(lines2) == 2
    assert lines2[1]["event"] == "second_event"

    # Third call with different level
    setup_logging(log_dir, level=logging.DEBUG)
    log.debug("debug_event")
    lines3 = [json.loads(line) for line in path.read_text(encoding="utf-8").strip().split("\n")]
    assert any(line["event"] == "debug_event" and line["level"] == "DEBUG" for line in lines3)


@pytest.mark.req("NFR-05")
def test_event():
    """event: logs with extra fields, default level INFO."""
    import io

    # Capture stderr to check console output
    log = logging.getLogger("crate_designer_test_event")
    log.setLevel(logging.INFO)
    log.handlers.clear()

    # Add a handler that writes to a string
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    log.addHandler(handler)

    # Log with fields at INFO (default)
    event(log, "step_completed", order_id="ORD-abc", step="render", duration_ms=45.6)

    # Log with fields at ERROR
    event(log, "step_failed", logging.ERROR, order_id="ORD-def", step="check", code="DES-01")

    # Parse output
    output = stream.getvalue().strip().split("\n")
    assert len(output) == 2

    line1 = json.loads(output[0])
    assert line1["event"] == "step_completed"
    assert line1["level"] == "INFO"
    assert line1["order_id"] == "ORD-abc"
    assert line1["step"] == "render"
    assert line1["duration_ms"] == 45.6

    line2 = json.loads(output[1])
    assert line2["event"] == "step_failed"
    assert line2["level"] == "ERROR"
    assert line2["order_id"] == "ORD-def"
    assert line2["step"] == "check"
    assert line2["code"] == "DES-01"

    log.handlers.clear()
