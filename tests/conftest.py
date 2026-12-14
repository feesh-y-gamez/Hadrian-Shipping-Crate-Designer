"""Shared test setup.

- Network: pytest-socket (``--allow-hosts`` in pyproject.toml) blocks every
  connection that is not to loopback, for the whole suite (DEP-03).
- Traceability: tag tests with ``@pytest.mark.req("DES-04", ...)``;
  ``scripts/trace_report.py`` maps requirement IDs to tests (NFR-03).
- Settings and store fixtures arrive with config (M1) and storage (M10).
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src" / "crate_designer"


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT
