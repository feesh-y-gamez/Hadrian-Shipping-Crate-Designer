"""Measurements for the validate-intent-requirements-spec skill.

Runs pytest, ruff and the traceability report, designs the sample order, and measures
each crate against the numeric rules. Prints a markdown summary and writes it to
reports/compliance_measurements.md. Exit code 1 if any measurement fails.

    .venv/Scripts/python scripts/compliance_check.py
"""

from __future__ import annotations

import ast
import math
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crate_designer.config import load_settings  # noqa: E402
from crate_designer.design.designer import design_order  # noqa: E402
from crate_designer.pipeline import load_order  # noqa: E402
from crate_designer.units import kg_to_lb, mm_to_in  # noqa: E402

ALLOWED_LITERALS = {0, 1, 2, 3, 4, 12, 60, 100, 1000, 1e6, 1e9, 1e-6, 1e-9}


def run(cmd: list[str]) -> tuple[bool, str]:
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (res.stdout + res.stderr).strip().splitlines()
    return res.returncode == 0, (out[-1] if out else "")


def hardcoded() -> list[str]:
    found = []
    for folder in ("design", "cost"):
        for path in sorted((ROOT / "src" / "crate_designer" / folder).glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, (int, float))
                    and not isinstance(node.value, bool)
                    and node.value not in ALLOWED_LITERALS
                ):
                    found.append(f"{folder}/{path.name}:{node.lineno} = {node.value}")
    return found


def _faces_closed(c, gap: float, n: int = 5) -> bool:
    """True if every unit face has something solid within `gap` at every sample point."""
    L, W, H = c.interior
    solids = [
        (p.x, p.y, p.z, p.x + p.size[0], p.y + p.size[1], p.z + p.size[2]) for p in c.placements
    ]
    solids += [(b.x0, b.y0, b.z0, b.x1, b.y1, b.z1) for b in (m.box for m in c.members)]
    solids += [(b.x0, b.y0, b.z0, b.x1, b.y1, b.z1) for b in (f.box for f in c.foam_blocks)]
    tol = 1e-6

    def solid(pt) -> bool:
        if not all(-tol < pt[i] < (L, W, H)[i] + tol for i in range(3)):
            return True  # beyond the interior: the wall, floor or lid
        return any(all(s[i] - tol <= pt[i] <= s[i + 3] + tol for i in range(3)) for s in solids)

    for p in c.placements:
        lo = (p.x, p.y, p.z)
        hi = (p.x + p.size[0], p.y + p.size[1], p.z + p.size[2])
        for axis in range(3):
            a, b = (i for i in range(3) if i != axis)
            for face, sign in ((lo[axis], -1), (hi[axis], 1)):
                for ia in range(n):
                    for ib in range(n):
                        pt = [0.0, 0.0, 0.0]
                        pt[axis] = face + sign * gap
                        pt[a] = lo[a] + (ia + 0.5) / n * (hi[a] - lo[a])
                        pt[b] = lo[b] + (ib + 0.5) / n * (hi[b] - lo[b])
                        if not solid(pt):
                            return False
    return True


def main() -> int:
    py = sys.executable
    lines = ["# Compliance measurements", ""]
    fails: list[str] = []

    for name, cmd in (
        ("pytest", [py, "-m", "pytest", "-q"]),
        ("ruff", [py, "-m", "ruff", "check", "."]),
        ("traceability", [py, "scripts/trace_report.py"]),
    ):
        ok, last = run(cmd)
        lines.append(f"- **{name}:** {'ok' if ok else 'FAILED'} — {last}")
        if not ok:
            fails.append(name)

    hc = hardcoded()
    lines.append(
        f"- **CFG-01 hardcoded numbers in design/ and cost/:** {len(hc)}"
        + ("" if not hc else " — " + ", ".join(hc))
    )
    if hc:
        fails.append("CFG-01")

    s = load_settings()
    t0 = time.perf_counter()
    order = load_order(s)
    design = design_order(order, s)
    ms = (time.perf_counter() - t0) * 1000
    lines.append(
        f"- **Sample order:** {len(order.lines)} lines, {order.total_parts} parts, "
        f"{order.total_mass_kg:.1f} kg → {len(design.crates)} crates, "
        f"{design.total_gross_kg:.1f} kg, {s.cost.currency} "
        f"{design.total_cost.quantize(Decimal('0.01'))}; design time {ms:.0f} ms "
        f"(UI-08 ≤ 30 s: {'ok' if ms < 30000 else 'FAIL'})"
    )
    placed = sum(len(c.placements) for c in design.crates)
    if placed != order.total_parts:
        fails.append("SPL-01")
    lines += [
        "",
        "| Crate | Interior (mm) | m³ | Baseline m³ (DES-15a) | Waste beyond padding (≤ "
        f"{s.design.max_waste_ratio}, DES-15b) | Void incl. padding (info) "
        f"| Foam room (≥ {s.packaging.foam_min_wall_mm:.0f}) "
        "| Lift | Opening | Gross kg (DES-11 Δ) | Surcharges | Cost exact (CST-08) "
        "| Not on end (DES-05b) | Members (DES-01) | Strength checks pass (DES-10) "
        "| Fasteners (DES-02) | Restraints (DES-07) | Cut lists = volumes (BLP-06) "
        "| Foam blocks, faces closed (DES-07/18) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    fw = s.packaging.foam_min_wall_mm
    for c in design.crates:
        L, W, H = c.interior
        vol = L * W * H / 1e9
        best_fit_m3 = (L - c.lengthened_mm) * W * H / 1e9  # Q-18: end foam is exempt
        never_on_end = (
            H < L
            and c.outer[2] < c.outer[0]
            and all(p.size[2] < max(p.size) or min(p.size) == max(p.size) for p in c.placements)
        )
        void = 1 - sum(math.prod(p.size) for p in c.placements) / (L * W * H)
        # Q-22: waste beyond padding / interior before lengthening, per tier from the
        # placements: the tier's floor extent (boxes grown by the blocking gap) minus the
        # grown boxes, in box-area terms, times the tier height, plus the space above boxes
        # lower than the tier. For a grid of equal boxes: the empty slots x box volume.
        g = s.lumber(s.structure.blocking_item).thickness_mm if c.placements[0].blocked else 0
        waste_mm3 = 0.0
        for tier in sorted({p.tier for p in c.placements}):
            ps = [p for p in c.placements if p.tier == tier]
            ex = max(p.x + p.size[0] for p in ps) - min(p.x for p in ps) + g
            ey = max(p.y + p.size[1] for p in ps) - min(p.y for p in ps) + g
            th = max(p.size[2] for p in ps)
            grown = sum((p.size[0] + g) * (p.size[1] + g) for p in ps)
            area = sum(p.size[0] * p.size[1] for p in ps)
            waste_mm3 += (ex * ey - grown) * area / grown * th
            waste_mm3 += sum(p.size[0] * p.size[1] * (th - p.size[2]) for p in ps)
        waste = waste_mm3 / ((L - c.lengthened_mm) * W * H)
        room = min(
            min(p.x for p in c.placements),
            min(p.y for p in c.placements),
            L - max(p.x + p.size[0] for p in c.placements),
            W - max(p.y + p.size[1] for p in c.placements),
            H - max(p.z + p.size[2] for p in c.placements),
        )
        roles = {m.role for m in c.members}
        skids = [m for m in c.members if m.role == "skid"]
        if skids:
            # DES-08: measure the clear openings between the skids from their positions
            along_x = (skids[0].box.x1 - skids[0].box.x0) > (skids[0].box.y1 - skids[0].box.y0)
            spans = sorted(
                ((m.box.y0, m.box.y1) if along_x else (m.box.x0, m.box.x1)) for m in skids
            )
            opening = min(b0 - a1 for (_, a1), (b0, _) in zip(spans, spans[1:], strict=False))
            high = min(m.box.z1 - m.box.z0 for m in skids)
            lift = "forklift"
            ok_open = (
                opening >= s.design.fork_opening_min_width_mm - 1e-6
                and high >= s.design.fork_opening_min_height_mm
            )
            lift_ok = c.gross_kg > s.design.person_lift_max_kg
        else:
            opening, lift, ok_open = 0, "handholds", "handhold" in roles
            lift_ok = c.gross_kg <= s.design.person_lift_max_kg
        # DES-01: every member a catalog item, no larger than the catalog stock
        ids = {i.id: i for i in s.lumber_catalog}
        des01 = bool(c.members)
        for m in c.members:
            item = ids.get(m.catalog_item)
            if item is None:
                des01 = False
                continue
            dims = sorted((m.box.x1 - m.box.x0, m.box.y1 - m.box.y0, m.box.z1 - m.box.z0))
            limit = sorted((item.thickness_mm, item.width_mm, item.max_length_mm))
            des01 = des01 and all(d <= lim + 1e-3 for d, lim in zip(dims, limit, strict=True))
        # DES-02: only the allowed fastener types; DES-10: recompute each check's capacity
        des02 = all(f.type in s.materials.fastener_types for f in c.fasteners) and bool(c.fasteners)
        des10 = bool(c.strength_checks) and all(
            k.load_kg <= k.capacity_kg + 1e-9 for k in c.strength_checks
        )
        # DES-07: every unit has six restraint rows; heavy units name blocking on four sides
        des07 = len(c.restraints) == 6 * len(c.placements) and all(
            r.by.startswith("K")
            for r in c.restraints
            if r.direction[1] in "xy" and c.placements[r.instance_no - 1].blocked
        )
        # BLP-06: the cut list's lumber volume equals the members' volume within 1 %
        cut_m3 = sum(p.length_mm * p.width_mm * p.thickness_mm * p.qty for p in c.cut_list) / 1e9
        foam_m3 = sum(f.volume_m3 for f in c.foam_blocks)
        blp06 = abs(cut_m3 - c.lumber_volume_m3) <= 0.01 * c.lumber_volume_m3 and abs(
            foam_m3 - c.foam_volume_m3
        ) <= 0.01 * max(c.foam_volume_m3, 1e-9)
        # DES-07/DES-18: points just outside every unit face, max_free_gap_mm away, must be
        # inside something solid (a unit, a member, a foam block, or the wall beyond the
        # interior). Sampled on a 5 x 5 grid per face, independently of the designer.
        gap_ok = _faces_closed(c, s.packaging.max_free_gap_mm)
        delta = c.gross_kg - (
            c.parts_mass_kg + c.lumber_mass_kg + c.fastener_mass_kg + c.packaging_mass_kg
        )
        lb, ft = kg_to_lb(c.gross_kg), mm_to_in(max(c.outer)) / 12
        sur = [
            n
            for n, on in (
                ("oversize", ft > float(s.cost.oversize_length_ft)),
                ("overweight", lb > float(s.cost.overweight_lb)),
            )
            if on
        ]
        k_ = c.cost
        exact = k_.total == (
            k_.material
            + k_.fastener_allowance
            + k_.labor
            + k_.packaging
            + k_.freight
            + k_.oversize
            + k_.overweight
        )
        checks = {
            "DES-15a": best_fit_m3 <= c.baseline_volume_m3 * (1 + 1e-6),
            "DES-05b": never_on_end,
            "DES-15b": waste <= s.design.max_waste_ratio + 1e-9,
            "DES-04": room >= fw - 1e-6,
            "DES-08/09": ok_open and lift_ok,
            "DES-11": abs(delta) < 0.1,
            "CST-08": exact,
            "DES-01": des01,
            "DES-02": des02,
            "DES-07": des07,
            "DES-10": des10,
            "DES-18": gap_ok and bool(c.foam_blocks),
            "BLP-06": blp06,
            "CST-06": (k_.oversize > 0) == ("oversize" in sur)
            and (k_.overweight > 0) == ("overweight" in sur),
        }
        fails += [f"{r} (crate {c.crate_no})" for r, ok in checks.items() if not ok]
        mark = {r: ("" if ok else " ✗") for r, ok in checks.items()}
        lines.append(
            f"| {c.crate_no} — {c.contents} | {L:.0f} × {W:.0f} × {H:.0f} | {vol:.3f}"
            f"{mark['DES-15a']} | {c.baseline_volume_m3:.3f} | {waste:.2f}{mark['DES-15b']} | "
            f"{void:.2f} | "
            f"{room:.1f}{mark['DES-04']} | {lift}{mark['DES-08/09']} | {opening:.0f} | "
            f"{c.gross_kg:.1f} ({delta:+.2f}){mark['DES-11']} | {', '.join(sur) or 'none'}"
            f"{mark['CST-06']} | {'yes' if exact else 'no'}{mark['CST-08']} | "
            f"{'yes' if never_on_end else 'no'}{mark['DES-05b']} | "
            f"{len(c.members)}{mark['DES-01']} | {len(c.strength_checks)}{mark['DES-10']} | "
            f"{sum(f.count for f in c.fasteners)}{mark['DES-02']} | "
            f"{'yes' if des07 else 'no'}{mark['DES-07']} | "
            f"{'yes' if blp06 else 'no'}{mark['BLP-06']} | "
            f"{len(c.foam_blocks)}{mark['DES-18']} |"
        )
    lines += [
        "",
        f"**Result:** {'all measurements pass' if not fails else 'FAILED: ' + ', '.join(fails)}",
    ]
    text = "\n".join(lines) + "\n"
    out = ROOT / "reports" / "compliance_measurements.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
