"""Builds the crate around a packed grid: base, floor, bearers, walls, lid, blocking.

PROTOTYPE: fixed member choices and simple rules, no strength check (M4 adds DES-10).
"""

from __future__ import annotations

import math

from ..config import Settings
from ..model.design import CutPiece

BEARER = "2x4"  # laid flat: 38 mm high
PANEL = "ply12"
DECK = "ply18"
CLEAT = "1x4"
SKID = "4x6"  # on edge: 140 mm high, clears the 100 mm fork opening
RUNNER = "2x4"
HOLD_DOWN = "2x4"
CLEAT_SPACING_MM = 610


class Builder:
    def __init__(self, settings: Settings) -> None:
        self.s = settings
        self.pieces: list[CutPiece] = []
        self._n: dict[str, int] = {}

    def add(
        self,
        prefix: str,
        role: str,
        item: str,
        length: float,
        width: float | None = None,
        qty: int = 1,
    ) -> None:
        cat = self.s.lumber(item)
        self._n[prefix] = self._n.get(prefix, 0) + 1
        self.pieces.append(
            CutPiece(
                label=f"{prefix}{self._n[prefix]}",
                role=role,
                catalog_item=item,
                length_mm=round(length),
                width_mm=round(width if width is not None else cat.width_mm),
                thickness_mm=cat.thickness_mm,
                qty=qty,
            )
        )

    def t(self, item: str) -> float:
        return self.s.lumber(item).thickness_mm


def _cleats(
    b: Builder, prefix: str, role: str, long_side: float, short_side: float, qty_panels: int
) -> None:
    """Frame cleats on a panel: two along the long side, verticals every CLEAT_SPACING_MM."""
    verticals = max(2, math.ceil(long_side / CLEAT_SPACING_MM) + 1)
    b.add(prefix, role, CLEAT, long_side, qty=2 * qty_panels)
    b.add(
        prefix,
        role,
        CLEAT,
        max(short_side - 2 * b.s.lumber(CLEAT).width_mm, 50),
        qty=verticals * qty_panels,
    )


def build(
    interior: tuple[float, float, float],
    rows_y: int,
    cols_x: int,
    heavy: bool,
    parts_and_packaging_kg: float,
    settings: Settings,
) -> tuple[list[CutPiece], tuple[float, float, float], str]:
    """Returns (cut list, outer size, lift description)."""
    b = Builder(settings)
    L, W, H = interior
    wall = b.t(PANEL) + b.t(CLEAT)
    side_len = L + 2 * b.t(PANEL)  # sides overlap the ends
    out_l, out_w = L + 2 * wall, W + 2 * wall

    # Base (DES-08 / DES-09)
    forklift = parts_and_packaging_kg > settings.design.person_lift_max_kg
    if forklift:
        skid = b.s.lumber(SKID)
        b.add("S", "skid", SKID, out_l, width=skid.width_mm, qty=3)
        base_h = skid.width_mm  # on edge
        opening = (out_w - 3 * skid.thickness_mm) / 2
        lift = (
            f"Forklift: 3 skids ({SKID} on edge, {skid.width_mm:.0f} mm high), "
            f"fork openings {opening:.0f} mm wide, entry from both ends."
        )
        if opening < settings.design.fork_opening_min_width_mm:
            lift += " WARNING: openings are narrower than the configured minimum."
    else:
        b.add("R", "runner", RUNNER, out_l, qty=2)
        base_h = b.t(RUNNER)
        lift = "Two-person lift: handhold cleats on both end panels."

    # Floor deck + support bearers under every row of units (DES-06)
    b.add("D", "floor_deck", DECK, out_l, out_w)
    b.add("B", "floor_bearer", BEARER, L, qty=2 * rows_y)

    # Walls: 2 sides, 2 ends, with cleats
    b.add("W", "wall_panel", PANEL, side_len, H, qty=2)
    _cleats(b, "C", "wall_cleat", side_len, H, 2)
    b.add("E", "end_panel", PANEL, W, H, qty=2)
    _cleats(b, "C", "wall_cleat", W, H, 2)
    if not forklift:
        b.add("H", "handhold", CLEAT, min(300, W), qty=2)

    # Lid with cleats
    b.add("L", "lid", PANEL, out_l, out_w)
    _cleats(b, "C", "lid_cleat", out_l, out_w, 1)

    # Restraint for heavy units (DES-07): blocking round the group, hold-downs across the top
    if heavy:
        b.add("K", "blocking", CLEAT, L - 2 * b.t(CLEAT), qty=2)
        b.add("K", "blocking", CLEAT, W - 2 * b.t(CLEAT), qty=2)
        b.add("K", "hold_down", HOLD_DOWN, W, qty=cols_x)

    out_h = base_h + b.t(DECK) + H + b.t(PANEL) + b.t(CLEAT)
    return b.pieces, (round(out_l), round(out_w), round(out_h)), lift


def lumber_mass_kg(pieces: list[CutPiece], settings: Settings) -> float:
    total = 0.0
    for p in pieces:
        vol = p.length_mm * p.width_mm * p.thickness_mm / 1e9
        total += vol * settings.lumber(p.catalog_item).density_kg_m3 * p.qty
    return total
