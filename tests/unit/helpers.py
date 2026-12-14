"""Shared builders for the unit tests (no code under test is used to compute expectations)."""

from __future__ import annotations

import json
from pathlib import Path

import trimesh

from crate_designer.config import Settings, load_settings
from crate_designer.model.order import Envelope, Order, OrderLine, Part
from tests.conftest import REPO_ROOT

CONFIG_TEXT = (REPO_ROOT / "config" / "crate_config.toml").read_text(encoding="utf-8")


def settings_with(
    tmp_path: Path, *replacements: tuple[str, str], name: str = "cfg.toml"
) -> Settings:
    """Load the real config with literal text replacements (each must match exactly once)."""
    text = CONFIG_TEXT
    for old, new in replacements:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return load_settings(path)


def order_in_code(*items: tuple[str, float, tuple[float, float, float], int]) -> Order:
    """items: (part_id, mass_kg, dims_mm, quantity). ORD-10 style: no file."""
    parts, lines = {}, []
    for no, (pid, mass, dims, qty) in enumerate(items, 1):
        parts[pid] = Part(
            id=pid,
            name=f"Part {pid}",
            material="steel",
            mass_kg=mass,
            dimensions_mm=dims,
            model_path="none.glb",
            envelope=Envelope(l=dims[0], w=dims[1], h=dims[2]),
        )
        lines.append(OrderLine(line_no=no, part_id=pid, quantity=qty))
    return Order(
        order_id="ORD-0000000000",
        po_number="PO",
        customer="C",
        manifest_name="code",
        parts=parts,
        lines=lines,
    )


def write_glb(path: Path, extents_m: tuple[float, float, float]) -> None:
    trimesh.creation.box(extents=extents_m).export(str(path))


def write_manifest(folder: Path, parts: list[dict]) -> Path:
    path = folder / "parts.json"
    path.write_text(json.dumps({"schema_version": "1.0", "parts": parts}), encoding="utf-8")
    return path


def manifest_part(pid="P-1", dims=(100.0, 80.0, 60.0), **over) -> dict:
    d = {
        "id": pid,
        "name": f"Name {pid}",
        "model": f"{pid}.glb",
        "material": "steel",
        "mass_kg": 5.0,
        "dimensions_mm": list(dims),
    }
    d.update(over)
    return d
