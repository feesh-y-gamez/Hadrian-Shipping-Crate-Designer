"""M2 fixture tests: every good fixture loads with correct expectations; every bad fixture
fails with the correct part_id and field (ORD-03..09, NFR-07).

The expectations in expect.json are the spec; they were worked out by hand and checked.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from crate_designer.errors import IntakeError
from crate_designer.intake.manifest_file import ManifestFileSource
from tests.conftest import REPO_ROOT

FIXTURES_DIR = REPO_ROOT / "tests" / "fixtures"


def _fixture_cases(folder: str) -> list[tuple[str, Path]]:
    """Return (name, path) for every subfolder in fixtures/{folder}/, sorted."""
    base = FIXTURES_DIR / folder
    if not base.exists():
        return []
    return sorted((p.name, p) for p in base.iterdir() if p.is_dir())


@pytest.mark.parametrize(("name", "path"), _fixture_cases("good"))
@pytest.mark.req("ORD-03", "ORD-04", "ORD-05", "ORD-06", "ORD-09")
def test_good_fixture_loads_with_expected_values(name, path, settings_default):
    """Every good fixture loads, and its totals match the hand-computed expect.json."""
    expect = json.loads((path / "expect.json").read_text(encoding="utf-8"))
    manifest_path = path / "parts.json"
    order = ManifestFileSource(manifest_path, settings_default).load()
    assert len(order.lines) == expect["lines"], f"{name}: wrong number of lines"
    assert order.total_parts == expect["parts"], f"{name}: wrong total parts"
    assert round(order.total_mass_kg, 2) == expect["mass_kg"], f"{name}: wrong total mass"


@pytest.mark.parametrize(("name", "path"), _fixture_cases("bad"))
@pytest.mark.req("ORD-03", "ORD-04", "ORD-05", "NFR-07", "UI-07")
def test_bad_fixture_rejected_with_expected_part_and_field(name, path, settings_default):
    """Every bad fixture is rejected, and the error names the expected part_id and field."""
    expect = json.loads((path / "expect.json").read_text(encoding="utf-8"))
    manifest_path = path / "parts.json"
    with pytest.raises(IntakeError) as info:
        ManifestFileSource(manifest_path, settings_default).load()
    err = info.value
    # The expected part_id; None means top-level error (manifest:)
    expected_part = expect["part_id"]
    assert err.part_id == expected_part, (
        f"{name}: expected part_id {expected_part!r}, got {err.part_id!r}"
    )
    # The expected field name
    expected_field = expect["field"]
    assert err.field == expected_field, (
        f"{name}: expected field {expected_field!r}, got {err.field!r}"
    )
    # Every error message names the part (or "manifest") and the problem
    if expected_part is None:
        assert err.message.startswith("manifest:"), (
            f"{name}: manifest error should start with 'manifest:'"
        )
    else:
        assert err.message.startswith(f"part {expected_part}:"), (
            f"{name}: part error should start with 'part {expected_part}:'"
        )
