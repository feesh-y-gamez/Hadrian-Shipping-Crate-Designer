"""Plan and side views as inline SVG (BLP-04). Prototype: outlines and unit boxes only."""

from __future__ import annotations

from markupsafe import Markup, escape

from ..model.design import CrateDesign

W_PX = 640


def _view(
    width_mm: float,
    height_mm: float,
    rects: list[tuple[float, float, float, float, str]],
    title: str,
) -> Markup:
    scale = W_PX / max(width_mm, 1)
    h_px = max(height_mm * scale, 30)
    parts = [
        f'<svg class="view" viewBox="-30 -30 {W_PX + 60:.0f} {h_px + 70:.0f}" '
        f'role="img" aria-label="{escape(title)}">',
        f'<rect x="0" y="0" width="{W_PX:.1f}" height="{h_px:.1f}" class="crate"/>',
    ]
    for x, y, w, h, label in rects:
        parts.append(
            f'<rect x="{x * scale:.1f}" y="{y * scale:.1f}" width="{w * scale:.1f}" '
            f'height="{h * scale:.1f}" class="unit"/>'
        )
        if label and w * scale > 28 and h * scale > 24:  # BLP-04: part ID on every box
            cx, cy = (x + w / 2) * scale, (y + h / 2) * scale
            lines = label.split(" ")
            tspans = "".join(
                f'<tspan x="{cx:.1f}" dy="{0 if i == 0 else 12}">{escape(t)}</tspan>'
                for i, t in enumerate(lines)
            )
            parts.append(
                f'<text x="{cx:.1f}" y="{cy - 6 * (len(lines) - 1) + 4:.1f}" '
                f'class="ulabel">{tspans}</text>'
            )
    parts.append(
        f'<line x1="0" y1="{h_px + 18:.1f}" x2="{W_PX}" y2="{h_px + 18:.1f}" class="dim"/>'
        f'<text x="{W_PX / 2}" y="{h_px + 34:.1f}" class="dimt">{width_mm:.0f} mm</text>'
        f'<text x="-12" y="{h_px / 2:.1f}" class="dimt" '
        f'transform="rotate(-90 -12 {h_px / 2:.1f})">{height_mm:.0f} mm</text>'
    )
    parts.append("</svg>")
    return Markup("".join(parts))


def plan_view(crate: CrateDesign) -> Markup:
    L, W, _ = crate.interior
    rects = [
        (p.x, W - p.y - p.size[1], p.size[0], p.size[1], f"{p.part_id} #{p.instance_no}")
        for p in crate.placements
    ]
    return _view(L, W, rects, f"Plan view of crate {crate.crate_no}")


def side_view(crate: CrateDesign) -> Markup:
    L, _, H = crate.interior
    seen = {}
    for p in crate.placements:  # front row only
        seen.setdefault(round(p.x), p)
    rects = [
        (p.x, H - p.z - p.size[2], p.size[0], p.size[2], f"{p.part_id} #{p.instance_no}")
        for p in seen.values()
    ]
    return _view(L, H, rects, f"Side view of crate {crate.crate_no}")
