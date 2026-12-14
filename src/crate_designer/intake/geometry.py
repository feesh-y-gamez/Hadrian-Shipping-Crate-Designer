"""GLB -> Envelope in mm (ORD-05)."""

from __future__ import annotations

from pathlib import Path

import trimesh

from ..errors import IntakeError
from ..model.order import Envelope


def envelope(glb_path: Path, part_id: str) -> Envelope:
    try:
        scene = trimesh.load(str(glb_path), force="scene")
    except Exception as exc:  # trimesh raises many types
        raise IntakeError(f"cannot read 3D model: {exc}", part_id=part_id, field="model") from exc
    bounds = scene.bounds
    if bounds is None:
        raise IntakeError("3D model has no geometry", part_id=part_id, field="model")
    x, y, z = ((bounds[1] - bounds[0]) * 1000.0).tolist()  # metres -> mm
    return Envelope(l=round(x, 3), w=round(y, 3), h=round(z, 3))
