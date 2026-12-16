"""Unit test for scripts/trace_report.py main() (NFR-03).

One test function with cases: gaps → exit 1, --no-fail with gaps → exit 0, no gaps → exit 0,
and report file is written. Independent of live requirements.md by using a tmp tree.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

# Import trace_report.py as a module from scripts/ without package structure
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "trace_report.py"
spec = importlib.util.spec_from_file_location("trace_report", SCRIPT)
assert spec and spec.loader, f"cannot load {SCRIPT}"
trace_report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace_report)


@pytest.mark.req("NFR-03")
def test_trace_report_main_exit_codes_and_output(tmp_path, monkeypatch):
    """trace_report.main: exit codes and output for gaps, --no-fail, and report written."""
    # Set up a minimal requirements.md and tests/ folder
    requirements = tmp_path / "requirements.md"
    requirements.write_text(
        """
# Requirements
| ID | Phase | Requirement | Verify |
|---|---|---|---|
| TST-01 | P1 | Has a test | Test: check it. |
| TST-02 | F | No test yet | Test: later. |
| DEM-01 | P1 | Demo only | Demo: visually. |
"""
    )

    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_one.py").write_text(
        """
import pytest

@pytest.mark.req("TST-01")
def test_has_test():
    pass
"""
    )

    reports = tmp_path / "reports"
    reports.mkdir()

    # Monkeypatch ROOT to point to tmp_path so the script uses our test tree
    monkeypatch.setattr(trace_report, "ROOT", tmp_path)

    # Case 1: gaps (TST-02 has no test) → exit 1 by default
    exit_code = trace_report.main([])
    assert exit_code == 1
    report = reports / "traceability.md"
    assert report.is_file()
    text = report.read_text()
    assert "TST-01" in text and "TST-02" in text and "DEM-01" in text
    assert "**2 / 3**" in text
    assert "Without a test: TST-02." in text

    # Case 2: gaps but --no-fail → exit 0
    exit_code = trace_report.main(["--no-fail"])
    assert exit_code == 0
    assert report.is_file()

    # Case 3: add the missing test → no gaps → exit 0
    (tests_dir / "test_two.py").write_text(
        """
import pytest

@pytest.mark.req("TST-02")
def test_later():
    pass
"""
    )
    exit_code = trace_report.main([])
    assert exit_code == 0
    text = report.read_text()
    assert "**3 / 3**" in text
    assert "Without a test: none." in text

    # Case 4: unknown tag → exit 1
    (tests_dir / "test_bad.py").write_text(
        """
import pytest

@pytest.mark.req("UNKNOWN")
def test_bad():
    pass
"""
    )
    exit_code = trace_report.main([])
    assert exit_code == 1
    text = report.read_text()
    assert "UNKNOWN" in text
