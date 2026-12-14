"""Import rules from spec §2.2, checked by walking every module with ``ast``."""

from __future__ import annotations

import ast
import socket
from pathlib import Path

import pytest

from tests.conftest import SRC_ROOT

PKG = "crate_designer"
HTTP_LIBS = {"fastapi", "starlette", "uvicorn", "httpx"}

# area -> app areas it may import (besides itself). None = no restriction from this table.
ALLOWED: dict[str, set[str] | None] = {
    "model": set(),  # model/ imports nothing from the app
    "checker": {"model", "config"},  # DES-12 independence
}
# area -> app areas it must not import.
FORBIDDEN: dict[str, set[str]] = {
    "design": {"intake", "blueprint", "storage", "web", "pipeline"},  # ORD-10
    "blueprint": {"design", "intake", "checker", "storage", "web", "pipeline"},  # BLP-16
    "cost": {"design", "checker", "intake", "blueprint", "storage", "web", "pipeline"},
}
HTTP_ALLOWED_AREAS = {"web", "__main__"}


def area_of(path: Path, root: Path) -> str:
    """'design' for design/packer.py, 'config' for config.py."""
    rel = path.relative_to(root)
    return rel.parts[0] if len(rel.parts) > 1 else rel.stem


def imported_modules(source: str, path: Path, root: Path) -> list[str]:
    """Absolute dotted names of everything a module imports (relative imports resolved)."""
    tree = ast.parse(source)
    rel = path.relative_to(root).with_suffix("")
    package = [PKG, *rel.parts[:-1]]  # the package that contains this module
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - (node.level - 1)]
                mod = ".".join(base + ([node.module] if node.module else []))
                names += [mod] if node.module else [f"{mod}.{a.name}" for a in node.names]
            elif node.module:
                names.append(node.module)
    return names


def violations(source: str, path: Path, root: Path) -> list[str]:
    area = area_of(path, root)
    found: list[str] = []
    for name in imported_modules(source, path, root):
        top = name.split(".")[0]
        if top in HTTP_LIBS and area not in HTTP_ALLOWED_AREAS:
            found.append(f"{path.name}: {area} imports {name} (only web/ knows HTTP)")
        if top != PKG:
            continue
        parts = name.split(".")
        if len(parts) < 2:
            continue
        target = parts[1]
        if target == area:
            continue
        allowed = ALLOWED.get(area)
        if allowed is not None and target not in allowed:
            found.append(f"{path.name}: {area} imports {name} (allowed: {sorted(allowed)})")
        if target in FORBIDDEN.get(area, set()):
            found.append(f"{path.name}: {area} must not import {name}")
    return found


@pytest.mark.req("DES-12", "NFR-01")
def test_package_obeys_import_rules():
    problems: list[str] = []
    files = sorted(SRC_ROOT.rglob("*.py"))
    assert files, "no source files found"
    for path in files:
        problems += violations(path.read_text(encoding="utf-8"), path, SRC_ROOT)
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    ("rel", "source", "bad"),
    [
        ("checker/rules.py", "from crate_designer.design import packer", True),
        ("checker/rules.py", "from ..design.packer import pack", True),
        ("checker/rules.py", "from ..model.design import Design", False),
        ("checker/rules.py", "import crate_designer.config", False),
        ("model/order.py", "from crate_designer.config import Settings", True),
        ("design/packer.py", "from crate_designer.intake import geometry", True),
        ("design/packer.py", "from . import orient", False),
        ("blueprint/renderer.py", "from crate_designer.design.packer import pack", True),
        ("pipeline.py", "import fastapi", True),
        ("web/app.py", "from fastapi import FastAPI", False),
    ],
)
def test_rule_checker_catches_violations(rel, source, bad):
    """The rule checker itself must flag a bad import and pass a good one."""
    path = SRC_ROOT / rel
    assert bool(violations(source, path, SRC_ROOT)) is bad


@pytest.mark.req("DEP-03")
@pytest.mark.filterwarnings("ignore:A test tried to use socket")
def test_network_is_blocked_except_loopback():
    """pytest-socket stops outbound connections during tests (no network use)."""
    with pytest.raises(Exception) as info:  # SocketBlockedError / SocketConnectBlockedError
        socket.create_connection(("192.0.2.1", 80), timeout=1)  # TEST-NET-1, never routable
    assert "socket" in type(info.value).__name__.lower() or "blocked" in str(info.value).lower()
