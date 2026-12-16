"""parts.json -> Order (ORD-01..09, NFR-07).

Every rejection is an `IntakeError` whose message names the part (when there is one)
and the field, e.g. `part PART-002: dimensions_mm: Input should be greater than 0`.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    StrictStr,
    ValidationError,
)

from ..config import Settings
from ..errors import IntakeError
from ..model.order import Order, OrderLine, Part
from .geometry import envelope

# JSON numbers only: "21.5" (a string) or true is a bad field, not a number (ORD-03).
_Positive = Annotated[StrictFloat | StrictInt, Field(gt=0)]
_Text = Annotated[StrictStr, Field(min_length=1)]

# The parts.json format this reader understands: schema_version "1" or "1.<minor>".
SCHEMA_MAJOR = "1"


class _ManifestPart(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: _Text
    name: _Text
    model: _Text
    material: _Text
    density_kg_m3: _Positive | None = None
    mass_kg: _Positive
    dimensions_mm: tuple[_Positive, _Positive, _Positive]
    suggested_quantities: list[StrictInt] | None = None


class _Manifest(BaseModel):
    model_config = ConfigDict(extra="allow")
    schema_version: _Text
    parts: list[_ManifestPart] = Field(min_length=1)


def _where(part_id: str | None, field: str) -> str:
    return f"part {part_id}: {field}" if part_id else f"manifest: {field}"


def _fail(reason: str, *, part_id: str | None, field: str, code: str | None = None):
    return IntakeError(
        f"{_where(part_id, field)}: {reason}", part_id=part_id, field=field, code=code
    )


class ManifestFileSource:
    def __init__(self, path: Path, settings: Settings) -> None:
        self.path = Path(path)
        self.settings = settings
        self.geometry_ms = 0.0  # time spent reading the 3D models in the last load (NFR-05)

    def load(self) -> Order:
        self.geometry_ms = 0.0
        try:
            raw = self.path.read_bytes()
            data = json.loads(raw)
        except OSError as exc:
            raise IntakeError(
                f"manifest: cannot read manifest {self.path.name}: {exc}", field="manifest_path"
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise IntakeError(f"manifest: not valid JSON: {exc}", field="manifest") from exc
        try:
            manifest = _Manifest.model_validate(data)
        except ValidationError as exc:
            err = exc.errors()[0]
            loc = err["loc"]
            part_id, field = None, "manifest"  # top level is not an object
            if len(loc) > 1 and loc[0] == "parts" and isinstance(loc[1], int):
                try:
                    pid = data["parts"][loc[1]].get("id")
                    part_id = str(pid) if pid not in (None, "") else f"#{loc[1] + 1}"
                except (KeyError, IndexError, AttributeError, TypeError):
                    part_id = f"#{loc[1] + 1}"
                # the field is the first name after the part index, not a tuple index
                names = [str(x) for x in loc[2:] if isinstance(x, str)]
                field = names[0] if names else "parts"
            elif loc:
                field = str(loc[0])
            raise _fail(err["msg"], part_id=part_id, field=field) from exc
        major = manifest.schema_version.split(".")[0]
        if major != SCHEMA_MAJOR:
            raise _fail(
                f"version '{manifest.schema_version}' is not supported "
                f"(this reader understands {SCHEMA_MAJOR}.x)",
                part_id=None,
                field="schema_version",
            )

        base = self.path.parent.resolve()
        tol = self.settings.design.geometry_tolerance_mm
        parts: dict[str, Part] = {}
        lines: list[OrderLine] = []
        assumed: list[str] = []
        for mp in manifest.parts:
            if mp.id in parts:
                raise _fail("duplicate part id", part_id=mp.id, field="id")
            model_path = (base / mp.model).resolve()
            if not model_path.is_relative_to(base):  # ORD-04 path confinement
                raise _fail(
                    "the model path points outside the manifest folder",
                    part_id=mp.id,
                    field="model",
                    code="model_path_outside_manifest",
                )
            if not model_path.is_file():
                raise _fail(f"3D model not found: {mp.model}", part_id=mp.id, field="model")
            t_glb = time.perf_counter()
            env = envelope(model_path, mp.id)
            self.geometry_ms += (time.perf_counter() - t_glb) * 1000
            dims = tuple(float(x) for x in mp.dimensions_mm)
            # ORD-05 (spec §4.2): sorted sizes and the axis-by-axis order must both match.
            pairs = [("axis", env.dims(), dims), ("sorted", sorted(env.dims()), sorted(dims))]
            for how, got, want in pairs:
                for axis, (a, b) in enumerate(zip(got, want, strict=True)):
                    if abs(a - b) > tol:
                        where = f"axis {'xyz'[axis]}" if how == "axis" else "sorted sizes"
                        raise _fail(
                            f"the 3D model measures {env.dims()} mm, which does not match "
                            f"dimensions_mm {dims} ({where}, tolerance +/-{tol} mm)",
                            part_id=mp.id,
                            field="dimensions_mm",
                        )
            parts[mp.id] = Part(
                id=mp.id,
                name=mp.name,
                material=mp.material,
                density_kg_m3=mp.density_kg_m3,
                mass_kg=mp.mass_kg,
                dimensions_mm=dims,
                model_path=mp.model,
                envelope=env,
            )
            quantities = mp.suggested_quantities
            if not quantities:
                quantities = [self.settings.order.default_quantity_if_missing]
                assumed.append(f"{mp.id}.quantity")
            for q in quantities:
                if q < 1:
                    raise _fail(
                        f"quantity {q} must be at least 1",
                        part_id=mp.id,
                        field="suggested_quantities",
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
