"""Builds the crate around a packed layout: base, floor, bearers, intermediate decks,
walls, lid, blocking.

Every member choice and layout rule comes from the `[structure]` config section (CFG-01).
PROTOTYPE: no strength check yet (M4 adds DES-10).
"""

from __future__ import annotations

import math

from ..config import Settings
from ..model.design import CutPiece
from .packer import Layout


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
        if qty <= 0:
            return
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


def _cleats(b: Builder, role: str, long_side: float, short_side: float, panels: int) -> None:
    """Two cleats along the long side, verticals at most `cleat_spacing_mm` apart."""
    st = b.s.structure
    verticals = max(2, math.ceil(long_side / st.cleat_spacing_mm) + 1)
    cleat_w = b.s.lumber(st.cleat_item).width_mm
    b.add("C", role, st.cleat_item, long_side, qty=2 * panels)
    b.add(
        "C",
        role,
        st.cleat_item,
        max(short_side - 2 * cleat_w, st.min_cleat_length_mm),
        qty=verticals * panels,
    )


def base_height(settings: Settings, forklift: bool) -> float:
    st = settings.structure
    return (
        settings.lumber(st.skid_item).width_mm
        if forklift
        else settings.lumber(st.runner_item).thickness_mm
    )


def build(
    grid: Layout, heavy: bool, forklift: bool, settings: Settings
) -> tuple[list[CutPiece], tuple[float, float, float], str]:
    """Returns (cut list, outer size, lift description)."""
    st = settings.structure
    b = Builder(settings)
    L, W, H = grid.interior
    wall = b.t(st.panel_item) + b.t(st.cleat_item)
    side_len = L + 2 * b.t(st.panel_item)  # sides overlap the ends
    out_l, out_w = L + 2 * wall, W + 2 * wall

    # Base (DES-08 forklift / DES-09 person lift)
    if forklift:
        skid = settings.lumber(st.skid_item)
        k = st.skid_count
        # Spec §4.3: forks enter from both ends (skids along the length) or from both
        # long sides (skids across the width). Use whichever gives the required opening.
        along = (out_w - k * skid.thickness_mm) / (k - 1)
        across = (out_l - k * skid.thickness_mm) / (k - 1)
        need = settings.design.fork_opening_min_width_mm
        if along >= need:
            skid_len, opening, entry = out_l, along, "both ends"
        else:
            skid_len, opening, entry = out_w, across, "both long sides"
        b.add("S", "skid", st.skid_item, skid_len, width=skid.width_mm, qty=k)
        lift = (
            f"Forklift: {k} skids ({st.skid_item} on edge, {skid.width_mm:.0f} mm high), "
            f"fork openings {opening:.0f} mm wide, entry from {entry}."
        )
        if opening < need:
            lift += " WARNING: openings are narrower than the configured minimum."
    else:
        b.add("R", "runner", st.runner_item, out_l, qty=2)
        lift = "Two-person lift: handhold cleats on both end panels."

    # Floor deck + support bearers under every row of boxes (DES-06)
    b.add("D", "floor_deck", st.deck_item, out_l, out_w)
    b.add("B", "floor_bearer", st.bearer_item, L, qty=st.bearers_per_row * grid.tiers[0].rows)

    # DES-06: each higher tier stands on bearers on an intermediate deck, laid on the
    # tallest box of the tier below and carried by cleats on the side walls.
    for tier in grid.tiers[1:]:
        b.add("I", "support", st.deck_item, L, W)
        b.add("B", "floor_bearer", st.bearer_item, L, qty=st.bearers_per_row * tier.rows)
        b.add("C", "support", st.cleat_item, L, qty=2)

    # Walls: 2 sides, 2 ends, with cleats
    b.add("W", "wall_panel", st.panel_item, side_len, H, qty=2)
    _cleats(b, "wall_cleat", side_len, H, 2)
    b.add("E", "end_panel", st.panel_item, W, H, qty=2)
    _cleats(b, "wall_cleat", W, H, 2)
    if not forklift:
        b.add("H", "handhold", st.handhold_item, min(st.handhold_length_mm, W), qty=2)

    # Lid with cleats
    b.add("L", "lid", st.panel_item, out_l, out_w)
    _cleats(b, "lid_cleat", out_l, out_w, 1)

    # DES-07: blocking on all four sides of every heavy box, hold-downs across the top
    # (per tier; hold-downs across the top tier only, the decks hold the lower tiers)
    if heavy:
        for k, tier in enumerate(grid.tiers):
            slots = [s for s in grid.slots if s.tier == k]
            uy = max(s.size[1] for s in slots)
            group_l = max(s.x + s.size[0] for s in slots) - min(s.x for s in slots)
            b.add("K", "blocking", st.blocking_item, group_l + 2 * grid.gap, qty=tier.rows + 1)
            b.add("K", "blocking", st.blocking_item, uy, qty=(tier.cols + 1) * tier.rows)
        b.add("K", "hold_down", st.hold_down_item, W, qty=grid.tiers[-1].cols)

    out_h = (
        base_height(settings, forklift)
        + b.t(st.deck_item)
        + H
        + b.t(st.panel_item)
        + b.t(st.cleat_item)
    )
    return b.pieces, (round(out_l), round(out_w), round(out_h)), lift


def piece_volume_m3(pieces: list[CutPiece], roles: set[str] | None = None) -> float:
    return (
        sum(
            p.length_mm * p.width_mm * p.thickness_mm * p.qty
            for p in pieces
            if roles is None or p.role in roles
        )
        / 1e9
    )


def lumber_mass_kg(pieces: list[CutPiece], settings: Settings) -> float:
    return sum(
        p.length_mm
        * p.width_mm
        * p.thickness_mm
        / 1e9
        * settings.lumber(p.catalog_item).density_kg_m3
        * p.qty
        for p in pieces
    )
