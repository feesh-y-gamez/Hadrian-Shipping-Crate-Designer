"""Packs packed units into one crate: tiers, MaxRects in 2D, candidate floor widths
(spec §4.3 packer, M3).

- DES-06: parts never rest on parts, so height is built as tiers. Tier 1 stands on the
  floor bearers; each higher tier stands on bearers on an intermediate deck laid on the
  tallest unit of the tier below.
- Each tier is packed in 2D by a deterministic MaxRects with best-short-side-fit, in a
  strip of a candidate floor width. Every allowed orientation is tried (DES-05: 90° turns
  only, never the longest side vertical): the in-plane turn inside MaxRects, the vertical
  side by the candidate's height policy.
- Boxes heavier than `foam_only_max_kg` are spaced by the blocking thickness (DES-07): each
  footprint is grown by the gap for packing, and the gap is taken off the far edges.
- DES-15(a): the baseline (one row along x, every box in its lowest-height orientation, one
  tier, the same foam room and spacing) is always a candidate, and every candidate larger
  than it is dropped, so the result is never larger than the baseline.
- DES-15(b): every candidate whose waste beyond padding is over `max_waste_ratio` is
  dropped. The baseline has no waste, so a candidate always remains.
- Interior = packed extent + `foam_min_wall_mm` to the walls and the lid (DES-04).
- DES-14: inputs are sorted and every tie is broken by a fixed key; no randomness.

The designer scores the remaining candidates by crate cost (spec §4.3 step 5).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .orient import orientations

EPS = 1e-6


@dataclass(frozen=True)
class Item:
    """One packed unit to place: its outer box size (l, w, h), mass and sort key."""

    outer: tuple[float, float, float]
    mass_kg: float
    key: tuple  # (part_id, line_no, instance_no): the fixed order (DES-14)


@dataclass(frozen=True)
class Slot:
    """Where one item goes: its index in the input list, its oriented (x, y, z) size, the
    min corner of the packed unit in crate-interior coordinates (mm), and its tier."""

    index: int
    size: tuple[float, float, float]
    x: float
    y: float
    z: float
    tier: int  # 0 = the bottom tier


@dataclass(frozen=True)
class Tier:
    z0: float  # top of this tier's bearers: where its boxes stand
    height: float  # the tallest box in the tier
    rows: int  # distinct y positions (for the prototype bearer count)
    cols: int  # distinct x positions (for the prototype blocking and hold-down count)


@dataclass(frozen=True)
class Layout:
    label: str
    slots: tuple[Slot, ...]
    tiers: tuple[Tier, ...]
    gap: float
    interior: tuple[float, float, float]
    baseline_volume_mm3: float
    waste_ratio: float  # DES-15(b), before any DES-05(b) lengthening

    @property
    def volume_mm3(self) -> float:
        return self.interior[0] * self.interior[1] * self.interior[2]

    @property
    def on_end(self) -> bool:
        """DES-05(b): the designer must lengthen a crate whose interior is not lower than long."""
        return self.interior[2] >= self.interior[0]

    @property
    def nx(self) -> int:
        return max(t.cols for t in self.tiers)

    @property
    def ny(self) -> int:
        return max(t.rows for t in self.tiers)

    @property
    def unit(self) -> tuple[float, float, float]:
        """The largest oriented box size on each axis."""
        return tuple(max(s.size[i] for s in self.slots) for i in range(3))


def _lowest(outer: tuple[float, float, float]) -> tuple[float, float, float]:
    """Lowest-height orientation: shortest side vertical, longer footprint side along x."""
    a, b, c = sorted(outer)
    return (c, b, a)


def baseline_volume_of(items: list[Item], wall: float, gap: float, base_h: float) -> float:
    """DES-15(a): one row along x of every box lying in its lowest-height orientation, with
    the foam room and the spacing; the smaller of the two in-plane turns (log #47)."""
    vols = []
    for along_long in (True, False):
        sizes = []
        for it in items:
            x, y, z = _lowest(it.outer)
            sizes.append((x, y, z) if along_long else (y, x, z))
        lx = sum(s[0] for s in sizes) + (len(sizes) - 1) * gap + 2 * wall
        ly = max(s[1] for s in sizes) + 2 * wall
        lz = base_h + max(s[2] for s in sizes) + wall
        vols.append(lx * ly * lz)
    return min(vols)


def baseline_volume(n, outer, wall, gap, base_h) -> float:
    """DES-15(a) baseline for n identical boxes of size `outer`."""
    items = [Item(outer=tuple(outer), mass_kg=0.0, key=(i,)) for i in range(n)]
    return baseline_volume_of(items, wall, gap, base_h)


# ---- 2D MaxRects (best short side fit) in a strip -------------------------------------


def _q(v: float) -> int:
    """A float as a whole number of EPS steps, so tie-breaks ignore rounding noise."""
    return round(v / EPS)


@dataclass(frozen=True)
class _Rect:
    x: float
    y: float
    w: float  # along x
    h: float  # along y

    def contains(self, o: _Rect) -> bool:
        return (
            o.x >= self.x - EPS
            and o.y >= self.y - EPS
            and o.x + o.w <= self.x + self.w + EPS
            and o.y + o.h <= self.y + self.h + EPS
        )


def _split(free: _Rect, used: _Rect) -> list[_Rect]:
    """The maximal free rectangles left of `free` after `used` is taken out of it."""
    if (
        used.x >= free.x + free.w - EPS
        or used.x + used.w <= free.x + EPS
        or used.y >= free.y + free.h - EPS
        or used.y + used.h <= free.y + EPS
    ):
        return [free]
    out = []
    if used.x > free.x + EPS:
        out.append(_Rect(free.x, free.y, used.x - free.x, free.h))
    if used.x + used.w < free.x + free.w - EPS:
        out.append(_Rect(used.x + used.w, free.y, free.x + free.w - used.x - used.w, free.h))
    if used.y > free.y + EPS:
        out.append(_Rect(free.x, free.y, free.w, used.y - free.y))
    if used.y + used.h < free.y + free.h - EPS:
        out.append(_Rect(free.x, used.y + used.h, free.w, free.y + free.h - used.y - used.h))
    return out


def maxrects(
    footprints: list[list[tuple[float, float]]], width: float
) -> list[tuple[float, float, int]] | None:
    """Pack rectangles into a strip `width` wide (along y), unbounded along x.

    `footprints[i]` lists item i's allowed (x, y) footprints in a fixed order. Items are
    placed in the given order; each goes where its short-side fit is best, ties to the
    smaller far x edge, then lower y, then lower x, then the earlier footprint. Returns
    (x, y, footprint index) per item, or None if an item is wider than the strip."""
    length = sum(max(max(f) for f in fps) for fps in footprints) + 1.0
    free = [_Rect(0.0, 0.0, length, width)]
    placed: list[tuple[float, float, int]] = []
    for fps in footprints:
        best = None
        for r in free:
            for k, (w, h) in enumerate(fps):
                if w <= r.w + EPS and h <= r.h + EPS:
                    short = min(r.w - w, r.h - h)
                    score = (_q(short), _q(r.x + w), _q(r.y), _q(r.x), k)
                    if best is None or score < best[0]:
                        best = (score, r.x, r.y, k, w, h)
        if best is None:
            return None
        _, x, y, k, w, h = best
        used = _Rect(x, y, w, h)
        nxt: list[_Rect] = []
        for r in free:
            nxt.extend(_split(r, used))
        # drop rectangles inside others (keep the first of equal ones)
        pruned = []
        for i, r in enumerate(nxt):
            if not any(
                j != i and o.contains(r) and (not r.contains(o) or j < i) for j, o in enumerate(nxt)
            ):
                pruned.append(r)
        free = sorted(pruned, key=lambda r: (r.x, r.y, r.w, r.h))
        placed.append((x, y, k))
    return placed


# ---- candidates ------------------------------------------------------------------------


def _turns(outer: tuple[float, float, float], policy: str) -> list[tuple[float, float, float]]:
    """The allowed (x, y, z) orientations for a height policy: "low" = the lowest allowed
    height, "mid" = the next one (DES-05(b) never allows the longest side up)."""
    allowed = orientations(outer)
    heights = sorted({o[2] for o in allowed})
    z = heights[0] if policy == "low" or len(heights) == 1 else heights[1]
    return sorted(o for o in allowed if o[2] == z)


def _tier_split(order: list[int], tiers: int) -> list[list[int]]:
    """Split the items (heaviest first) into `tiers` groups of nearly equal count."""
    per = math.ceil(len(order) / tiers)
    groups = [order[i : i + per] for i in range(0, len(order), per)]
    return groups if len(groups) == tiers else []


def _waste(tier_slots: list[list[Slot]], tiers: list[Tier], gap: float, volume: float) -> float:
    """DES-15(b): volume that is neither a packed unit nor required padding, ÷ interior.

    Per tier: the empty floor area of the tier's packed extent (each footprint grown by
    the blocking gap, as packed), scaled from grown to box area, times the tier height;
    plus the space above boxes lower than their tier. For a grid of equal boxes this is
    exactly the empty slots × box volume (requirements DES-15 Verify)."""
    waste = 0.0
    for slots, tier in zip(tier_slots, tiers, strict=True):
        ex = max(s.x + s.size[0] for s in slots) - min(s.x for s in slots) + gap
        ey = max(s.y + s.size[1] for s in slots) - min(s.y for s in slots) + gap
        grown = sum((s.size[0] + gap) * (s.size[1] + gap) for s in slots)
        boxes = sum(s.size[0] * s.size[1] for s in slots)
        waste += max(ex * ey - grown, 0.0) * boxes / grown * tier.height
        waste += sum(s.size[0] * s.size[1] * (tier.height - s.size[2]) for s in slots)
    return waste / volume


def _layout(
    label: str,
    tier_sizes: list[list[tuple[int, tuple[float, float, float], float, float]]],
    gap: float,
    wall: float,
    base_h: float,
    tier_step: float,
    limit: float,
) -> Layout:
    """Build a Layout from per-tier (index, size, x, y) lists with x, y from 0."""
    ex = max(x + s[0] for t in tier_sizes for _, s, x, _ in t)
    ey = max(y + s[1] for t in tier_sizes for _, s, _, y in t)
    if ey > ex + EPS:  # keep the crate's long axis along x: turn the whole layout
        tier_sizes = [[(i, (s[1], s[0], s[2]), y, x) for i, s, x, y in t] for t in tier_sizes]
        ex, ey = ey, ex
    slots: list[Slot] = []
    tiers: list[Tier] = []
    per_tier: list[list[Slot]] = []
    z0 = base_h
    for k, t in enumerate(tier_sizes):
        height = max(s[2] for _, s, _, _ in t)
        these = [
            Slot(
                index=i, size=s, x=round(wall + x, 3), y=round(wall + y, 3), z=round(z0, 3), tier=k
            )
            for i, s, x, y in t
        ]
        tiers.append(
            Tier(
                z0=round(z0, 3),
                height=height,
                rows=len({round(s.y, 3) for s in these}),
                cols=len({round(s.x, 3) for s in these}),
            )
        )
        per_tier.append(these)
        slots.extend(these)
        z0 += height + tier_step
    top = tiers[-1].z0 + tiers[-1].height
    interior = (round(ex + 2 * wall, 3), round(ey + 2 * wall, 3), round(top + wall, 3))
    volume = interior[0] * interior[1] * interior[2]
    return Layout(
        label=label,
        slots=tuple(sorted(slots, key=lambda s: s.index)),
        tiers=tuple(tiers),
        gap=gap,
        interior=interior,
        baseline_volume_mm3=limit,
        waste_ratio=_waste(per_tier, tiers, gap, volume),
    )


def _baseline_layout(items, gap, wall, base_h, tier_step, limit) -> Layout:
    best = None
    for along_long in (True, False):
        row, x = [], 0.0
        for i, it in enumerate(items):
            lx, ly, lz = _lowest(it.outer)
            size = (lx, ly, lz) if along_long else (ly, lx, lz)
            row.append((i, size, x, 0.0))
            x += size[0] + gap
        lay = _layout("baseline", [row], gap, wall, base_h, tier_step, limit)
        if best is None or lay.volume_mm3 < best.volume_mm3 - EPS:
            best = lay
    return best


def _widths(sizes: list[tuple[float, float, float]], gap: float, tiers: int) -> list[float]:
    """Candidate strip widths: each footprint side, sums of the widest sides, and the
    side of a square with the tier's grown floor area."""
    sides = sorted({round(v, 3) for s in sizes for v in (s[0], s[1])})
    widest = sorted((max(s[0], s[1]) for s in sizes), reverse=True)
    narrow = sorted((min(s[0], s[1]) for s in sizes), reverse=True)
    out = set(sides)
    per_tier = math.ceil(len(sizes) / tiers)
    for run in (widest, narrow):
        total = 0.0
        for k, v in enumerate(run[:per_tier]):
            total += v + (gap if k else 0.0)
            out.add(round(total, 3))
    area = sum((s[0] + gap) * (s[1] + gap) for s in sizes) / tiers
    root = math.sqrt(area) - gap
    if root > 0:
        out.add(round(root, 3))
    return sorted(out)


def candidates(
    items: list[Item],
    wall: float,
    gap: float,
    base_h: float,
    tier_step: float,
    max_waste_ratio: float,
) -> list[Layout]:
    """Every layout within the baseline (DES-15a) and the waste limit (DES-15b), in a fixed
    order: the baseline first, then by tiers, height policy and floor width."""
    if not items:
        raise ValueError("no items to pack")
    limit = baseline_volume_of(items, wall, gap, base_h)
    base = _baseline_layout(items, gap, wall, base_h, tier_step, limit)
    out = [base]
    seen = {(base.interior, tuple((s.x, s.y, s.z, s.size) for s in base.slots))}
    # heaviest at the bottom; then the fixed key (DES-14)
    order = sorted(range(len(items)), key=lambda i: (-items[i].mass_kg, items[i].key))
    for tiers in range(1, len(items) + 1):
        groups = _tier_split(order, tiers)
        if not groups:
            continue
        for policy in ("low", "mid"):
            turns = {i: _turns(items[i].outer, policy) for i in order}
            for width in _widths([turns[i][0] for i in order], gap, tiers):
                tier_sizes = []
                for group in groups:
                    # MaxRects order: footprint area (largest first), then the fixed key
                    seq = sorted(
                        group, key=lambda i: (-turns[i][0][0] * turns[i][0][1], items[i].key)
                    )
                    fps = [[(o[0] + gap, o[1] + gap) for o in turns[i]] for i in seq]
                    placed = maxrects(fps, width + gap)
                    if placed is None:
                        break
                    tier_sizes.append(
                        [(i, turns[i][k], x, y) for i, (x, y, k) in zip(seq, placed, strict=True)]
                    )
                else:
                    lay = _layout(
                        f"T{tiers} {policy} W{width:g}",
                        tier_sizes,
                        gap,
                        wall,
                        base_h,
                        tier_step,
                        limit,
                    )
                    sig = (lay.interior, tuple((s.x, s.y, s.z, s.size) for s in lay.slots))
                    if sig in seen:
                        continue
                    seen.add(sig)
                    if lay.volume_mm3 > limit * (1 + EPS):
                        continue  # DES-15(a)
                    if lay.waste_ratio > max_waste_ratio + EPS:
                        continue  # DES-15(b)
                    out.append(lay)
    return out
