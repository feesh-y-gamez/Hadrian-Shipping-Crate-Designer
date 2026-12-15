"""render(design, order, settings) -> self-contained HTML (BLP-01..12, A6)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from jinja2 import Environment, PackageLoader, select_autoescape

from ..config import Settings
from ..cost.calculator import display_lines, total_of
from ..model.design import Design
from ..model.order import Order
from ..units import kg_to_lb, mm_to_in
from .svg_views import plan_view, side_view

_env = Environment(
    loader=PackageLoader("crate_designer.blueprint", "templates"),
    autoescape=select_autoescape(["html", "j2"]),
)


def cents(value: Decimal) -> str:
    """Display rounding to the cent; values stay exact in the design data (CST-08)."""
    return str(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


_env.filters["money"] = cents


def _mm_in(dims: tuple[float, ...]) -> str:
    mm = " × ".join(f"{x:.0f}" for x in dims)
    inch = " × ".join(f"{mm_to_in(x):.1f}" for x in dims)
    return f"{mm} mm ({inch} in)"


def render(
    design: Design, order: Order, settings: Settings, generated: datetime | None = None
) -> str:
    generated = generated or datetime.now(timezone.utc)
    crates = []
    for c in design.crates:
        unit = c.units[0] if c.units else None
        crates.append(
            {
                "c": c,
                "interior": _mm_in(c.interior),
                "outer": _mm_in(c.outer),
                "gross_lb": kg_to_lb(c.gross_kg),
                "plan": plan_view(c),
                "side": side_view(c),
                "unit": unit,
                "unit_outer": _mm_in(unit.outer) if unit else "",
                "unit_inside": _mm_in(unit.box_inside) if unit else "",
                "lines": sorted(Counter(p.line_no for p in c.placements).items()),
                "heavy": any(p.blocked for p in c.placements),
                "cost_lines": display_lines(c.cost) if c.cost else [],
            }
        )
    return _env.get_template("blueprint.html.j2").render(
        design=design,
        order=order,
        settings=settings,
        crates=crates,
        generated=generated.strftime("%Y-%m-%d %H:%M UTC"),
        total_gross_lb=kg_to_lb(design.total_gross_kg),
        assumed=settings.assumed_values(),
        cur=settings.cost.currency,
        total_lines=display_lines(total_of(design.costs)) if design.costs else [],
    )
