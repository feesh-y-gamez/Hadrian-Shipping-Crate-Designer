"""Split an order into crates by the lowest total cost (spec §4.3 Splitter, SPL-01..07).

A split is a list of crate contents. Instances of one part ID are identical, so a crate's
contents are its part counts: its *signature*, `((part_id, count), ...)` sorted by part ID. Each
signature is designed once (the crate function is the designer's `design_crate`) and reused.

Candidates, in this fixed order (SPL-03 ties go to the earlier one):
  (a) all parts in one crate; (b) one crate per part ID; (c) one crate per order line;
  (d) first-fit-decreasing (by mass, then volume, then part ID) under the oversize and
      overweight surcharge limits, and again under the person-lift limit;
  (x) every split, when the order has at most `exhaustive_split_max_parts` parts;
  (e) a local search from the best so far that moves one part to another (or a new) crate, or
      swaps two parts of different IDs, while the total cost falls.
The lowest total cost wins; ties go to fewer crates, then lower total weight, then the
candidate order. Mixing part IDs and lines in one crate is always allowed (SPL-04).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from decimal import Decimal

from ..config import Settings
from ..errors import DesignError
from ..model.design import CrateDesign, SplitOption
from ..model.order import Order
from ..units import LB_PER_KG, MM_PER_IN

Key = tuple[str, int, int]  # (part_id, line_no, instance): the fixed order (DES-14)
Signature = tuple[tuple[str, int], ...]  # ((part_id, count), ...) sorted by part ID
Split = tuple[Signature, ...]  # sorted, so equal splits compare equal
CrateFn = Callable[[list[Key]], CrateDesign]
IN_PER_FT = 12


@dataclass(frozen=True)
class SplitResult:
    """The chosen split: its crates in order (part instances given out, SPL-01), the chosen
    option and the other evaluated options with their totals (SPL-06), and notes."""

    crates: list[CrateDesign]
    chosen: SplitOption
    alternatives: list[SplitOption]
    notes: list[str] = field(default_factory=list)


def instances(order: Order) -> list[Key]:
    """Every part instance of every order line, sorted: (part_id, line_no, 1..quantity)."""
    return sorted(
        (ln.part_id, ln.line_no, k) for ln in order.lines for k in range(1, ln.quantity + 1)
    )


def signature(counts: Counter[str] | dict[str, int]) -> Signature:
    """A crate's contents as sorted (part_id, count) pairs, zero counts dropped."""
    return tuple(sorted((pid, n) for pid, n in counts.items() if n > 0))


def canonical(groups: list[Counter[str]]) -> Split:
    """A split as a sorted tuple of signatures, empty crates dropped."""
    return tuple(sorted(s for s in (signature(g) for g in groups) if s))


def size(sig: Signature) -> int:
    """The number of parts in a crate."""
    return sum(n for _, n in sig)


def set_partitions(items: list[str]) -> Iterator[list[list[str]]]:
    """Every partition of `items` into non-empty groups (Bell-number many), in a fixed order."""
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in set_partitions(rest):
        for i in range(len(part)):
            yield part[:i] + [[first, *part[i]]] + part[i + 1 :]
        yield [[first], *part]


def all_splits(totals: Counter[str]) -> list[Split]:
    """Every distinct split of the parts (SPL-03 exhaustive search), sorted."""
    items = [pid for pid, n in sorted(totals.items()) for _ in range(n)]
    seen = {canonical([Counter(g) for g in part]) for part in set_partitions(items)}
    return sorted(seen)


class _Crates:
    """Designs each signature once; None for one that cannot be crated (or is over the
    parts-per-package cap, SPL-07), with the reason kept."""

    def __init__(self, crate_fn: CrateFn, parts_per_package: int | None) -> None:
        self.crate_fn = crate_fn
        self.cap = parts_per_package
        self.done: dict[Signature, CrateDesign | None] = {}
        self.errors: dict[Signature, DesignError] = {}

    def get(self, sig: Signature) -> CrateDesign | None:
        if sig not in self.done:
            if self.cap is not None and size(sig) > self.cap:
                self.done[sig] = None
            else:
                keys = [(pid, 0, k) for pid, n in sig for k in range(1, n + 1)]
                try:
                    self.done[sig] = self.crate_fn(keys)
                except DesignError as exc:
                    self.done[sig] = None
                    self.errors[sig] = exc
        return self.done[sig]

    def score(self, split: Split, index: int) -> tuple | None:
        """(total cost, crates, total gross kg, candidate index), or None if any crate fails."""
        crates = [self.get(s) for s in split]
        if any(c is None for c in crates):
            return None
        total = sum((c.cost.total for c in crates), Decimal("0"))
        return (total, len(crates), sum(c.gross_kg for c in crates), index)


def first_fit(
    totals: Counter[str],
    order: Order,
    crates: _Crates,
    fits: Callable[[CrateDesign], bool],
    parts_kg_limit: float | None,
) -> Split:
    """First-fit-decreasing (mass, then envelope volume, then part ID): each part goes into the
    first crate that still `fits` with it, else into a new crate (SPL-05). A crate whose parts
    alone are over `parts_kg_limit` cannot fit, so it is not designed."""

    def volume(pid: str) -> float:
        e = order.parts[pid].envelope
        return e.l * e.w * e.h

    units = sorted(
        (pid for pid, n in totals.items() for _ in range(n)),
        key=lambda pid: (-order.parts[pid].mass_kg, -volume(pid), pid),
    )
    groups: list[Counter[str]] = []
    for pid in units:
        for g in groups:
            trial = g + Counter({pid: 1})
            parts_kg = sum(order.parts[p].mass_kg * n for p, n in trial.items())
            if parts_kg_limit is not None and parts_kg > parts_kg_limit:
                continue
            crate = crates.get(signature(trial))
            if crate is not None and fits(crate):
                g[pid] += 1
                break
        else:
            groups.append(Counter({pid: 1}))
    return canonical(groups)


def neighbours(split: Split) -> list[Split]:
    """Every split one step away: one part moved to another crate or a new one, or two parts
    of different IDs swapped between two crates. Sorted, without repeats."""
    groups = [Counter(dict(s)) for s in split]
    out: set[Split] = set()
    for i, gi in enumerate(groups):
        for pid in sorted(gi):
            for j in [*range(len(groups)), None]:
                if j == i:
                    continue
                if j is None and size(signature(gi)) == 1:
                    continue  # a lone part moved to a new crate changes nothing
                moved = [Counter(g) for g in groups]
                moved[i][pid] -= 1
                if j is None:
                    moved.append(Counter({pid: 1}))
                else:
                    moved[j][pid] += 1
                out.add(canonical(moved))
            for j in range(i + 1, len(groups)):
                for other in sorted(groups[j]):
                    if other == pid:
                        continue
                    swapped = [Counter(g) for g in groups]
                    swapped[i][pid] -= 1
                    swapped[i][other] += 1
                    swapped[j][other] -= 1
                    swapped[j][pid] += 1
                    out.add(canonical(swapped))
    out.discard(split)
    return sorted(out)


def local_search(start: Split, crates: _Crates, index: int, limit: int) -> Split:
    """Steepest descent from `start`: take the best neighbour while it costs less, at most
    `limit` steps (the cost falls at every step, so it always stops)."""
    best, best_score = start, crates.score(start, index)
    for _ in range(limit):
        scored = [(crates.score(n, index), n) for n in neighbours(best)]
        better = [(s, n) for s, n in scored if s is not None and s[:3] < best_score[:3]]
        if not better:
            break
        best_score, best = min(better)
    return best


def _option(description: str, split: Split, crates: _Crates) -> SplitOption:
    designs = [crates.get(s) for s in split]
    return SplitOption(
        description=description,
        crate_count=len(split),
        total_cost=sum((c.cost.total for c in designs), Decimal("0")),
        total_gross_kg=round(sum(c.gross_kg for c in designs), 2),
    )


def _give_out(split: Split, keys: list[Key], crates: _Crates) -> list[CrateDesign]:
    """Turn the chosen split into crates holding the real part instances (SPL-01): each part
    ID's instances, in key order, are given to its crates in split order and to their
    placements in placement order."""
    pending: dict[str, list[Key]] = {}
    for k in sorted(keys):
        pending.setdefault(k[0], []).append(k)
    out = []
    for sig in split:
        crate = crates.get(sig)
        placements = []
        for pl in crate.placements:
            key = pending[pl.part_id].pop(0)
            placements.append(pl.model_copy(update={"line_no": key[1]}))
        out.append(crate.model_copy(update={"placements": placements}))
    return out


def split(
    keys: list[Key],
    crate_fn: CrateFn,
    settings: Settings,
    order: Order,
    parts_per_package: int | None = None,
) -> SplitResult:
    """Choose the split of the part instances `keys` with the lowest total cost (SPL-03).

    `crate_fn` designs one crate for a list of keys (raising DesignError when it cannot).
    `order` gives the part masses and sizes for first fit. `parts_per_package` caps the parts
    per crate (SPL-07); None means no cap.

    Raises DesignError naming the part and the rule when one part alone cannot be crated
    (DES-16).
    """
    if not keys:
        raise DesignError("the order has no parts to crate", rule="SPL-01")
    if parts_per_package is not None and parts_per_package < 1:
        raise ValueError("parts_per_package must be at least 1")
    crates = _Crates(crate_fn, parts_per_package)
    totals = Counter(k[0] for k in keys)
    for pid in sorted(totals):  # DES-16: a part that cannot go in a crate even alone
        if crates.get(((pid, 1),)) is None:
            exc = crates.errors[((pid, 1),)]
            raise DesignError(
                f"part {pid} cannot be crated: {exc.message}", part_id=pid, rule=exc.rule
            )

    c, ds = settings.cost, settings.design
    weight_kg = float(c.overweight_lb) / LB_PER_KG
    length_mm = float(c.oversize_length_ft) * IN_PER_FT * MM_PER_IN

    def no_surcharge(crate: CrateDesign) -> bool:
        return crate.cost.oversize == 0 and crate.cost.overweight == 0

    def person_lift(crate: CrateDesign) -> bool:
        return crate.gross_kg <= ds.person_lift_max_kg

    by_line: dict[int, Counter[str]] = {}
    for pid, line, _ in keys:
        by_line.setdefault(line, Counter())[pid] += 1
    named: list[tuple[str, Split]] = [
        ("All parts in one crate", (signature(totals),)),
        ("One crate per part ID", canonical([Counter({p: n}) for p, n in totals.items()])),
        ("One crate per order line", canonical(list(by_line.values()))),
        (
            f"First fit under the surcharge limits ({length_mm:.0f} mm, {weight_kg:.1f} kg)",
            first_fit(totals, order, crates, no_surcharge, weight_kg),
        ),
        (
            f"First fit under the person-lift limit ({ds.person_lift_max_kg:g} kg)",
            first_fit(totals, order, crates, person_lift, ds.person_lift_max_kg),
        ),
    ]
    n_parts = len(keys)
    if n_parts <= ds.exhaustive_split_max_parts:
        every = all_splits(totals)
        feasible_all = [(sc, s) for s in every if (sc := crates.score(s, 0)) is not None]
        if feasible_all:
            named.append((f"Best of all {len(every)} splits", min(feasible_all)[1]))

    results = [(crates.score(s, i), name, s) for i, (name, s) in enumerate(named)]
    feasible = [r for r in results if r[0] is not None]
    if not feasible:  # cannot happen: one crate per part fits whenever each part fits alone
        raise DesignError("no split of the order can be crated", rule="SPL-01")
    _, best_name, best_split = min(feasible)
    searched = local_search(best_split, crates, len(named), n_parts)
    if searched != best_split:
        name = f"Local search from: {best_name}"
        results.append((crates.score(searched, len(named)), name, searched))
        named.append((name, searched))
        _, best_name, best_split = min(r for r in results if r[0] is not None)

    notes: list[str] = []
    single = named[0][1]
    if crates.score(single, 0) is None:
        exc = crates.errors.get(single[0])
        reason = exc.message if exc else "over the parts-per-package cap (SPL-07)"
        notes.append(f"The single-crate option is not possible: {reason}")
    seen = {best_split}
    alternatives = []
    for sc, name, s in results:
        if sc is None or s in seen:
            continue
        seen.add(s)
        alternatives.append(_option(name, s, crates))
    return SplitResult(
        crates=_give_out(best_split, keys, crates),
        chosen=_option(best_name, best_split, crates),
        alternatives=alternatives,
        notes=notes,
    )
