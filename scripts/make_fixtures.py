"""Write the synthetic intake fixtures to tests/fixtures/ (plan.md M2, ORD-03..09).

    .venv/Scripts/python scripts/make_fixtures.py

Deterministic: running it again writes the same files. Two folders:

- `tests/fixtures/good/<name>/`: manifests the intake must accept (`expect.json` gives the
  lines, parts and mass worked out by hand).
- `tests/fixtures/bad/<name>/`: manifests the intake must reject (`expect.json` gives the
  part and field the error must name).

Each GLB is a single box mesh, so its bounds are exactly the extents written here.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def _glb(path: Path, mm: tuple[float, float, float], scale: float = 0.001) -> None:
    """A box GLB. `scale` converts mm to model units: 0.001 = metres (right), 1 = mm (wrong)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    trimesh.creation.box(extents=[x * scale for x in mm]).export(str(path))


def _part(pid: str, mm: tuple[float, float, float], mass: float, **extra) -> dict:
    part = {
        "id": pid,
        "name": f"Fixture part {pid}",
        "model": f"{pid}.glb",
        "material": "4140 steel",
        "mass_kg": mass,
        "dimensions_mm": list(mm),
        "suggested_quantities": [1, 2],
    }
    part.update(extra)
    return part


def _write(folder: Path, manifest: dict | str, expect: dict, glbs: dict[str, tuple]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, (mm, scale) in glbs.items():
        _glb(folder / name, mm, scale)
    text = manifest if isinstance(manifest, str) else json.dumps(manifest, indent=2)
    (folder / "parts.json").write_text(text + "\n", encoding="utf-8")
    (folder / "expect.json").write_text(json.dumps(expect, indent=2) + "\n", encoding="utf-8")


def _manifest(*parts: dict, version: str | None = "1.0") -> dict:
    m: dict = {} if version is None else {"schema_version": version}
    m["model_units"] = "meters"
    m["parts"] = list(parts)
    return m


def good() -> None:
    base = ROOT / "good"
    cases = {
        # name: (part, mm, lines, parts, mass)
        "long": (_part("LONG", (2400, 150, 150), 28.0), 2, 3, 84.0),
        "heavy": (_part("HEAVY", (400, 300, 300), 45.0), 2, 3, 135.0),
        "tiny": (_part("TINY", (5, 5, 5), 0.01), 2, 3, 0.03),
        "cube": (_part("CUBE", (300, 300, 300), 20.0), 2, 3, 60.0),
        # ORD-06: no suggested_quantities -> one line of default_quantity_if_missing (1)
        "missing_list": (_part("NOLIST", (200, 100, 50), 2.0), 1, 1, 2.0),
        "empty_list": (_part("EMPTY", (200, 100, 50), 2.0, suggested_quantities=[]), 1, 1, 2.0),
        # the name is data; the page and the blueprint must escape it (UI-10)
        "script_name": (
            _part("XSS", (200, 100, 50), 2.0, name="<script>alert(1)</script>"),
            2,
            3,
            6.0,
        ),
        # ORD-09: 0.1 x 0.1 x 0.1 m of steel at 7850 kg/m3 would be 7.85 kg; the manifest says 2.0
        "mass_vs_density": (
            _part("DENSE", (100, 100, 100), 2.0, density_kg_m3=7850),
            2,
            3,
            6.0,
        ),
        # the model in a subfolder of the manifest folder is allowed (ORD-04)
        "subfolder_model": (_part("SUB", (200, 100, 50), 2.0, model="models/SUB.glb"), 2, 3, 6.0),
    }
    for name, (part, n_lines, n_parts, mass) in cases.items():
        if name == "missing_list":
            del part["suggested_quantities"]
        expect = {"lines": n_lines, "parts": n_parts, "mass_kg": mass}
        _write(
            base / name,
            _manifest(part),
            expect,
            {part["model"]: (tuple(part["dimensions_mm"]), 0.001)},
        )


def bad() -> None:
    base = ROOT / "bad"
    ok = (200, 100, 50)

    def case(name, manifest, part_id, field, glbs=None):
        glbs = {"P.glb": (ok, 0.001)} if glbs is None else glbs
        _write(base / name, manifest, {"part_id": part_id, "field": field}, glbs)

    # ORD-03: one fixture per missing required field
    for field in ("id", "name", "model", "material", "mass_kg", "dimensions_mm"):
        p = _part("P", ok, 2.0)
        del p[field]
        case(f"missing_{field}", _manifest(p), "#1" if field == "id" else "P", field)
    # ORD-03: invalid values
    case("mass_zero", _manifest(_part("P", ok, 0)), "P", "mass_kg")
    case("mass_negative", _manifest(_part("P", ok, -1.5)), "P", "mass_kg")
    case("mass_string", _manifest(_part("P", ok, 2.0, mass_kg="2.0")), "P", "mass_kg")
    case("dims_two_numbers", _manifest(_part("P", ok, 2.0, dimensions_mm=[200, 100])), "P",
         "dimensions_mm")  # fmt: skip
    case("dims_zero", _manifest(_part("P", ok, 2.0, dimensions_mm=[200, 0, 50])), "P",
         "dimensions_mm")  # fmt: skip
    case("dims_text", _manifest(_part("P", ok, 2.0, dimensions_mm=["200", 100, 50])), "P",
         "dimensions_mm")  # fmt: skip
    case("name_empty", _manifest(_part("P", ok, 2.0, name="")), "P", "name")
    case("quantity_zero", _manifest(_part("P", ok, 2.0, suggested_quantities=[1, 0])), "P",
         "suggested_quantities")  # fmt: skip
    case("quantity_fraction", _manifest(_part("P", ok, 2.0, suggested_quantities=[1.5])), "P",
         "suggested_quantities")  # fmt: skip
    case("duplicate_id", _manifest(_part("P", ok, 2.0), _part("P", ok, 3.0)), "P", "id")
    # ORD-03: the manifest as a whole
    case("missing_schema_version", _manifest(_part("P", ok, 2.0), version=None), None,
         "schema_version")  # fmt: skip
    case("schema_version_2", _manifest(_part("P", ok, 2.0), version="2.0"), None,
         "schema_version")  # fmt: skip
    case("no_parts", _manifest(), None, "parts", glbs={})
    case("not_json", "{not json", None, "manifest", glbs={})
    case("top_level_list", "[]", None, "manifest", glbs={})
    # ORD-04: path confinement
    case("dotdot_path", _manifest(_part("P", ok, 2.0, model="../outside.glb")), "P", "model",
         glbs={})  # fmt: skip
    case("etc_hosts_path", _manifest(_part("P", ok, 2.0, model="../../etc/hosts")), "P", "model",
         glbs={})  # fmt: skip
    case("model_missing", _manifest(_part("P", ok, 2.0, model="nowhere.glb")), "P", "model",
         glbs={})  # fmt: skip
    # ORD-05: the GLB doesn't match dimensions_mm
    case("wrong_scale", _manifest(_part("P", ok, 2.0)), "P", "dimensions_mm",
         glbs={"P.glb": (ok, 1.0)})  # fmt: skip  # written in mm, read as metres: 1000x too big
    case("wrong_dimension", _manifest(_part("P", (200, 100, 52), 2.0)), "P", "dimensions_mm")
    case("swapped_axes", _manifest(_part("P", (100, 200, 50), 2.0)), "P", "dimensions_mm")
    case("not_a_glb", _manifest(_part("P", ok, 2.0)), "P", "model", glbs={})
    (base / "not_a_glb" / "P.glb").write_bytes(b"this is not a GLB file\n")


def main() -> None:
    if ROOT.exists():
        shutil.rmtree(ROOT)
    good()
    bad()
    # a model next to the bad folder, so ../outside.glb exists but is still refused
    _glb(ROOT / "bad" / "outside.glb", (200, 100, 50))
    print(f"fixtures written to {ROOT}")


if __name__ == "__main__":
    main()
