"""parts.json -> Order (ORD-01..09)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..config import Settings
from ..errors import IntakeError
from ..model.order import Order, OrderLine, Part
from .geometry import envelope


class _ManifestPart(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    model: str = Field(min_length=1)
    material: str = Field(min_length=1)
    density_kg_m3: float | None = Field(default=None, gt=0)
    mass_kg: float = Field(gt=0)
    dimensions_mm: tuple[float, float, float]
    suggested_quantities: list[int] | None = None


class _Manifest(BaseModel):
    model_config = ConfigDict(extra="allow")
    parts: list[_ManifestPart] = Field(min_length=1)


class ManifestFileSource:
    def __init__(self, path: Path, settings: Settings) -> None:
        self.path = Path(path)
        self.settings = settings

    def load(self) -> Order:
        try:
            raw = self.path.read_bytes()
            data = json.loads(raw)
        except OSError as exc:
            raise IntakeError(f"cannot read manifest {self.path.name}: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise IntakeError(f"manifest is not valid JSON: {exc}") from exc
        try:
            manifest = _Manifest.model_validate(data)
        except ValidationError as exc:
            err = exc.errors()[0]
            loc = err["loc"]
            part_id = None
            if len(loc) > 1 and loc[0] == "parts" and isinstance(loc[1], int):
                try:
                    part_id = data["parts"][loc[1]].get("id")
                except (KeyError, IndexError, AttributeError, TypeError):
                    part_id = None
            field = str(loc[-1]) if loc else "manifest"  # top level is not an object
            raise IntakeError(
                f"manifest field '{field}': {err['msg']}", part_id=part_id, field=field
            ) from exc

        base = self.path.parent.resolve()
        tol = self.settings.design.geometry_tolerance_mm
        parts: dict[str, Part] = {}
        lines: list[OrderLine] = []
        assumed: list[str] = []
        for mp in manifest.parts:
            if mp.id in parts:
                raise IntakeError("duplicate part id", part_id=mp.id, field="id")
            model_path = (base / mp.model).resolve()
            if not model_path.is_relative_to(base):  # ORD-04 path confinement
                raise IntakeError(
                    "model path points outside the manifest folder",
                    part_id=mp.id,
                    field="model",
                    code="model_path_outside_manifest",
                )
            if not model_path.is_file():
                raise IntakeError(f"3D model not found: {mp.model}", part_id=mp.id, field="model")
            env = envelope(model_path, mp.id)
            for axis, (a, b) in enumerate(zip(env.dims(), mp.dimensions_mm, strict=True)):
                if abs(a - b) > tol:
                    raise IntakeError(
                        f"model size {env.dims()} mm does not match dimensions_mm "
                        f"{mp.dimensions_mm} on axis {'xyz'[axis]} (tolerance {tol} mm)",
                        part_id=mp.id,
                        field="dimensions_mm",
                    )
            parts[mp.id] = Part(
                id=mp.id,
                name=mp.name,
                material=mp.material,
                density_kg_m3=mp.density_kg_m3,
                mass_kg=mp.mass_kg,
                dimensions_mm=mp.dimensions_mm,
                model_path=mp.model,
                envelope=env,
            )
            quantities = mp.suggested_quantities
            if not quantities:
                quantities = [self.settings.order.default_quantity_if_missing]
                assumed.append(f"{mp.id}.quantity")
            for q in quantities:
                if q < 1:
                    raise IntakeError(
                        "quantity must be at least 1", part_id=mp.id, field="suggested_quantities"
                    )
                lines.append(OrderLine(line_no=len(lines) + 1, part_id=mp.id, quantity=q))

        cfg = self.settings.order
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256((canonical + cfg.po_number + cfg.customer).encode()).hexdigest()
        return Order(
            order_id="ORD-" + digest[:10],
            po_number=cfg.po_number,
            customer=cfg.customer,
            manifest_name=self.path.name,
            parts=parts,
            lines=lines,
            assumed_fields=["po_number", "customer", *assumed],
        )
