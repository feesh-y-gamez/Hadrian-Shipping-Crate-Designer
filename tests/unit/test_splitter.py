"""Tests for design/splitter.py (SPL-01..07, DES-14, DES-16)."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

import pytest

from crate_designer.design import splitter
from crate_designer.design.designer import design_crate
from crate_designer.errors import DesignError
from crate_designer.model.design import (
    CrateCost,
    CrateDesign,
    Lift,
    Orientation,
    PackedUnit,
    Placement,
    SplitOption,
)
from tests.unit.helpers import order_in_code, settings_with


def _stub_crate_from_sig(
    sig: tuple, total_cost: Decimal = Decimal("100"), gross_kg: float = 10.0
) -> CrateDesign:
    """Make a stub CrateDesign with all required fields for testing, from a signature."""
    n_parts = sum(n for _, n in sig)
    placements = [
        Placement(
            part_id=pid,
            instance_no=i + 1,
            line_no=0,
            orientation=Orientation(perm=(0, 1, 2), label="as-is"),
            size=(100, 100, 100),
            x=0,
            y=0,
            z=0,
            tier=0,
            blocked=False,
        )
        for pid, count in sig
        for i in range(count)
    ]
    units = [
        PackedUnit(
            part_id=pl.part_id,
            envelope=(100, 80, 60),
            box_inside=(120, 100, 80),
            outer=(134, 114, 94),
            wrap_area_m2=0.1,
            box_area_m2=0.05,
            part_mass_kg=1,
            packaging_mass_kg=0.1,
        )
        for pl in placements
    ]
    return CrateDesign(
        crate_no=1,
        contents="stub",
        interior=(1000, 1000, 1000),
        outer=(1100, 1100, 1100),
        placements=placements,
        units=units,
        members=[],
        cut_list=[],
        fasteners=[],
        restraints=[],
        foam_blocks=[],
        strength_checks=[],
        lift=Lift(kind="handholds", details="stub lift"),
        lumber_volume_m3=0.01,
        lumber_mass_kg=5,
        fastener_mass_kg=0.1,
        packaging_mass_kg=0.2,
        foam_volume_m3=0.005,
        parts_mass_kg=n_parts,
        gross_kg=gross_kg,
        baseline_volume_m3=1.0,
        lengthened_mm=0.0,
        waste_ratio=0.0,
        cost=CrateCost(
            material=total_cost / 7,
            fastener_allowance=total_cost / 7,
            labor=total_cost / 7,
            packaging=total_cost / 7,
            freight=total_cost / 7,
            oversize=Decimal("0"),
            overweight=Decimal("0"),
            total=total_cost,
        ),
    )


def _stub_crate_fn(total_cost: Decimal = Decimal("100"), gross_kg: float = 10.0):
    """Return a crate function that makes stubs from keys (for use with _Crates)."""

    def fn(keys):
        # keys is a list of (part_id, line_no, instance), convert to signature
        counts = Counter(k[0] for k in keys)
        sig = splitter.signature(counts)
        return _stub_crate_from_sig(sig, total_cost, gross_kg)

    return fn


@pytest.mark.req("SPL-01")
def test_instances():
    """Every part instance of every order line, sorted by (part_id, line_no, instance)."""
    order = order_in_code(
        ("A", 2.0, (100.0, 80.0, 60.0), 3),
        ("B", 3.0, (120.0, 90.0, 70.0), 1),
    )
    keys = splitter.instances(order)
    # sorted by (part_id, line_no, instance): A before B, line 1 before line 2
    assert keys == [
        ("A", 1, 1),
        ("A", 1, 2),
        ("A", 1, 3),
        ("B", 2, 1),
    ]


@pytest.mark.req("SPL-04")
def test_signature():
    """Crate contents as sorted (part_id, count) pairs, zero counts dropped."""
    assert splitter.signature(Counter({"B": 2, "A": 1})) == (("A", 1), ("B", 2))
    assert splitter.signature({"C": 3, "A": 0, "B": 1}) == (("B", 1), ("C", 3))
    assert splitter.signature(Counter()) == ()


@pytest.mark.req("SPL-04")
def test_canonical():
    """A split as sorted signatures, empty crates dropped."""
    groups = [Counter({"A": 2}), Counter(), Counter({"B": 1, "A": 1}), Counter({"A": 1})]
    split = splitter.canonical(groups)
    # sorted, empties dropped
    assert split == (
        (("A", 1),),
        (("A", 1), ("B", 1)),
        (("A", 2),),
    )


@pytest.mark.req("SPL-07")
def test_size():
    """Number of parts in a crate."""
    assert splitter.size((("A", 3), ("B", 2))) == 5
    assert splitter.size((("X", 1),)) == 1
    assert splitter.size(()) == 0


@pytest.mark.req("SPL-03")
def test_set_partitions():
    """Every partition of items into non-empty groups, in a fixed order."""
    # Bell numbers: 1, 1, 2, 5, 15, 52, 203, ...
    assert len(list(splitter.set_partitions([]))) == 1
    assert len(list(splitter.set_partitions(["a"]))) == 1
    assert len(list(splitter.set_partitions(["a", "b"]))) == 2
    assert len(list(splitter.set_partitions(["a", "b", "c"]))) == 5
    # check content: ["a", "b"] gives [["a"], ["b"]] and [["a", "b"]]
    parts = sorted([sorted([sorted(g) for g in p]) for p in splitter.set_partitions(["a", "b"])])
    assert parts == [[["a"], ["b"]], [["a", "b"]]]


@pytest.mark.req("SPL-03")
def test_all_splits():
    """Every distinct split of the parts, sorted."""
    totals = Counter({"A": 2, "B": 1})
    splits = splitter.all_splits(totals)
    # 2 A's + 1 B: partitions are {A A B}, {A | A B}, {A B | A}, {A | A | B}
    # but {A | A B} and {A B | A} are the same split when sorted
    assert len(splits) == 4
    assert ((("A", 2), ("B", 1)),) in splits  # all together
    assert ((("A", 1),), (("A", 1), ("B", 1))) in splits  # one A alone
    assert ((("A", 1),), (("A", 1),), (("B", 1),)) in splits  # all apart


@pytest.mark.req("SPL-07", "DES-16")
def test__Crates_get(settings_default, tmp_path):
    """Design each signature once; None for failures or over the cap."""
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 2))

    # with parts_per_package cap: at most 1 part per crate
    crates = splitter._Crates(
        lambda k: design_crate(k, order, settings_default), parts_per_package=1
    )
    assert crates.get((("A", 1),)) is not None
    assert crates.get((("A", 2),)) is None  # over the cap
    # cached: second call returns the same
    assert crates.get((("A", 1),)) is crates.done[(("A", 1),)]

    # with gross weight cap: heavy part over cap fails
    settings = settings_with(tmp_path, ("max_crate_gross_kg = 0", "max_crate_gross_kg = 5"))
    order2 = order_in_code(("A", 10.0, (100.0, 80.0, 60.0), 2))
    crates2 = splitter._Crates(lambda k: design_crate(k, order2, settings), parts_per_package=None)
    sig2 = (("A", 1),)
    c2 = crates2.get(sig2)
    assert c2 is None
    assert sig2 in crates2.errors


@pytest.mark.req("SPL-03")
def test__Crates_score(settings_default):
    """Score a split as (total cost, crates, gross kg, index), or None if any fails."""
    order = order_in_code(("A", 2.0, (100.0, 80.0, 60.0), 2))
    crates = splitter._Crates(
        lambda k: design_crate(k, order, settings_default), parts_per_package=None
    )

    split1 = ((("A", 1),), (("A", 1),))
    score1 = crates.score(split1, 0)
    assert score1 is not None
    assert len(score1) == 4
    assert isinstance(score1[0], Decimal)  # total cost
    assert score1[1] == 2  # two crates
    assert score1[2] > 0  # total gross kg
    assert score1[3] == 0  # index

    split2 = ((("A", 2),),)
    score2 = crates.score(split2, 1)
    assert score2 is not None
    assert score2[1] == 1  # one crate
    # one crate should be cheaper than two
    assert score2[0] < score1[0]


@pytest.mark.req("SPL-05")
def test_first_fit(settings_default):
    """First-fit-decreasing by mass, then volume, then part ID."""
    order = order_in_code(
        ("A", 10.0, (200.0, 100.0, 50.0), 1),  # heavy, large volume
        ("B", 5.0, (150.0, 100.0, 50.0), 1),  # lighter, medium volume
        ("C", 3.0, (100.0, 100.0, 50.0), 1),  # lightest, small volume
    )
    totals = Counter({"A": 1, "B": 1, "C": 1})

    # stub: always succeeds
    crates = splitter._Crates(_stub_crate_fn(Decimal("100"), 10.0), parts_per_package=None)

    # fits: always True
    split = splitter.first_fit(totals, order, crates, lambda c: True, parts_kg_limit=None)
    # all in one crate (they all fit)
    assert split == ((("A", 1), ("B", 1), ("C", 1)),)

    # parts_kg_limit prevents putting heavy parts together
    split2 = splitter.first_fit(totals, order, crates, lambda c: True, parts_kg_limit=12)
    # A is 10 kg, B is 5 kg, C is 3 kg
    # FFD order: A, B, C
    # A alone: 10 kg, fits
    # next B: A+B = 15 kg > 12, new crate
    # B alone: 5 kg, fits
    # next C: B+C = 8 kg, fits in crate with B
    assert len(split2) == 2


@pytest.mark.req("SPL-03")
def test_neighbours():
    """Every split one step away: moves and swaps, sorted without repeats."""
    split = ((("A", 2),), (("B", 1),))
    nbrs = splitter.neighbours(split)
    # crate 0: AA, crate 1: B
    # moves: one A from crate 0 to crate 1 -> (A, AB); one A from crate 0 to new -> (A, A, B);
    #        B from crate 1 to crate 0 -> (AAB) [B is alone, so moving to new changes nothing]
    # swaps: one A from crate 0 with B from crate 1 -> (AB, A)
    assert ((("A", 1),), (("A", 1), ("B", 1))) in nbrs  # one A moved to crate 1
    assert ((("A", 1),), (("A", 1),), (("B", 1),)) in nbrs  # one A to new
    assert ((("A", 2), ("B", 1)),) in nbrs  # B moved to crate 0
    # swap gives (AB, A) which sorts to ((A, 1), (AB, 1)) = ((("A", 1),), (("A", 1), ("B", 1)))
    # which is the same as "one A moved to crate 1", so it's not a separate neighbour
    # no repeats
    assert len(nbrs) == len(set(nbrs))


@pytest.mark.req("SPL-03")
def test_local_search():
    """Steepest descent: take the best neighbour while cost falls, at most limit steps."""
    # stub crates: cost per crate is 100, so fewer crates is cheaper
    crates = splitter._Crates(_stub_crate_fn(Decimal("100"), 5.0), parts_per_package=None)
    start = ((("A", 1),), (("A", 1),), (("B", 1),))  # 3 crates, cost 300
    # best neighbour: combine two A's -> 2 crates, cost 200
    result = splitter.local_search(start, crates, index=0, limit=10)
    assert len(result) < len(start)  # fewer crates


@pytest.mark.req("SPL-06")
def test__option():
    """Format a split as a SplitOption."""
    crates = splitter._Crates(_stub_crate_fn(Decimal("123.45"), 10.5), parts_per_package=None)
    split = ((("A", 2),), (("B", 1),))
    opt = splitter._option("Test split", split, crates)
    assert isinstance(opt, SplitOption)
    assert opt.description == "Test split"
    assert opt.crate_count == 2
    assert opt.total_cost == Decimal("246.90")
    assert opt.total_gross_kg == 21.0


@pytest.mark.req("SPL-01")
def test__give_out():
    """Assign real part instances to the split's crates, in key and placement order."""
    keys = [("A", 1, 1), ("A", 1, 2), ("A", 2, 1), ("B", 3, 1)]
    split = ((("A", 2),), (("A", 1), ("B", 1)))

    # _stub_crate makes placements for the signature
    crates = splitter._Crates(_stub_crate_fn(Decimal("100"), 5.0), parts_per_package=None)
    result = splitter._give_out(split, keys, crates)
    assert len(result) == 2
    # crate 0: AA, should get (A, 1, 1) and (A, 1, 2)
    assert [p.line_no for p in result[0].placements] == [1, 1]
    # crate 1: AB, should get (A, 2, 1) and (B, 3, 1)
    assert [p.line_no for p in result[1].placements] == [2, 3]


@pytest.mark.req("SPL-03", "SPL-04", "SPL-05", "SPL-06", "SPL-07", "DES-16")
@pytest.mark.parametrize(
    "scenario",
    [
        "lowest_cost",
        "mixed_ids",
        "split_to_avoid_surcharge",
        "keep_one_when_split_costs_more",
        "parts_per_package_cap",
        "part_over_cap",
        "alternatives_when_not_chosen",
    ],
)
def test_split(scenario, settings_default, tmp_path):
    """Main splitter: choose lowest cost, mix IDs, handle surcharges, cap, failures."""

    if scenario == "lowest_cost":
        # SPL-03: enumerate all splits manually (not using code under test)
        # and confirm lowest cost
        # For {A:2, B:1}, there are exactly 4 distinct splits:
        hand_splits = [
            ((("A", 2), ("B", 1)),),  # all together (AAB)
            ((("A", 2),), (("B", 1),)),  # AA | B
            ((("A", 1), ("B", 1)), (("A", 1),)),  # AB | A
            ((("A", 1),), (("A", 1),), (("B", 1),)),  # A | A | B
        ]
        # Stub costs per signature (not uniform per crate) so a multi-crate
        # split is the minimum:
        # AAB=300, AA=100, B=40, AB=150, A=60
        # Totals: AAB=300, AA|B=140 (min!), AB|A=210, A|A|B=160
        sig_costs = {
            (("A", 2), ("B", 1)): Decimal("300"),
            (("A", 2),): Decimal("100"),
            (("B", 1),): Decimal("40"),
            (("A", 1), ("B", 1)): Decimal("150"),
            (("A", 1),): Decimal("60"),
        }
        sig_gross = {
            (("A", 2), ("B", 1)): 30.0,
            (("A", 2),): 20.0,
            (("B", 1),): 5.0,
            (("A", 1), ("B", 1)): 15.0,
            (("A", 1),): 10.0,
        }

        def stub_cost_fn(keys):
            counts = Counter(k[0] for k in keys)
            sig = splitter.signature(counts)
            return _stub_crate_from_sig(sig, sig_costs[sig], sig_gross[sig])

        crates_stub = splitter._Crates(stub_cost_fn, parts_per_package=None)
        # Score each split
        scores = {s: crates_stub.score(s, i) for i, s in enumerate(hand_splits)}
        # Hand-computed minimum: AA|B with cost 140
        min_split = ((("A", 2),), (("B", 1),))
        assert scores[min_split][0] == Decimal("140"), "AA|B should cost 140"
        # Confirm it's the minimum
        assert min(scores.values()) == scores[min_split]

        # Run the real split and check it matches
        order = order_in_code(
            ("A", 1.0, (80.0, 60.0, 40.0), 2),
            ("B", 1.0, (80.0, 60.0, 40.0), 1),
        )
        result = splitter.split(splitter.instances(order), stub_cost_fn, settings_default, order)
        # Should choose AA|B with 2 crates
        assert len(result.crates) == 2
        chosen_sig = splitter.canonical(
            [Counter(pl.part_id for pl in c.placements) for c in result.crates]
        )
        assert chosen_sig == min_split

        # Also test a case where single-crate is minimum
        # AAB=50, AA=100, B=40, AB=150, A=60
        # Totals: AAB=50 (min!), AA|B=140, AB|A=210, A|A|B=160
        sig_costs_single = {
            (("A", 2), ("B", 1)): Decimal("50"),
            (("A", 2),): Decimal("100"),
            (("B", 1),): Decimal("40"),
            (("A", 1), ("B", 1)): Decimal("150"),
            (("A", 1),): Decimal("60"),
        }

        def stub_cost_fn_single(keys):
            counts = Counter(k[0] for k in keys)
            sig = splitter.signature(counts)
            return _stub_crate_from_sig(sig, sig_costs_single[sig], sig_gross[sig])

        result2 = splitter.split(
            splitter.instances(order), stub_cost_fn_single, settings_default, order
        )
        # Should choose AAB with 1 crate
        assert len(result2.crates) == 1

    elif scenario == "mixed_ids":
        # SPL-04: two small parts with different IDs share one crate when cheaper
        order = order_in_code(
            ("A", 1.0, (80.0, 60.0, 40.0), 1),
            ("B", 1.0, (80.0, 60.0, 40.0), 1),
        )
        result = splitter.split(
            splitter.instances(order),
            lambda k: design_crate(k, order, settings_default),
            settings_default,
            order,
        )
        # should be one crate (cheaper than two)
        assert len(result.crates) == 1
        pids = {pl.part_id for pl in result.crates[0].placements}
        assert pids == {"A", "B"}

    elif scenario == "split_to_avoid_surcharge":
        # SPL-05: prove (a) single crate HAS surcharges, (b) split has none,
        # (c) split is cheaper, (d) chosen
        # Use 4 small parts; together they're just over the limit, split avoids it
        # Make surcharge very high so splitting is worth it
        settings = settings_with(
            tmp_path,
            ('overweight_lb = "200"', 'overweight_lb = "100"'),
            ('overweight_surcharge = "200.00"', 'overweight_surcharge = "2000.00"'),
        )
        order = order_in_code(
            ("A", 12.0, (300.0, 200.0, 150.0), 4),
        )
        result = splitter.split(
            splitter.instances(order),
            lambda k: design_crate(k, order, settings),
            settings,
            order,
        )
        # (a) Design single-crate explicitly and assert it has surcharges
        single_keys = splitter.instances(order)
        single_crate = design_crate(single_keys, order, settings)
        assert single_crate.cost.oversize > 0 or single_crate.cost.overweight > 0, (
            "Single crate should have surcharges"
        )

        # (b) The chosen split has no surcharges on any crate
        assert all(c.cost.oversize == 0 and c.cost.overweight == 0 for c in result.crates), (
            "Chosen split should have no surcharges"
        )

        # (c) Split was chosen (at least 2 crates)
        assert len(result.crates) >= 2, "Should split to avoid surcharges"

        # (d) Single-crate total cost is higher than chosen split
        assert single_crate.cost.total > result.chosen.total_cost, (
            "Single crate should cost more than split"
        )

    elif scenario == "keep_one_when_split_costs_more":
        # SPL-05: prove one crate is kept because splitting costs more
        # Use an order with multiple parts to ensure splits are evaluated
        order = order_in_code(
            ("A", 1.0, (80.0, 60.0, 40.0), 2),
            ("B", 1.0, (80.0, 60.0, 40.0), 1),
        )
        result = splitter.split(
            splitter.instances(order),
            lambda k: design_crate(k, order, settings_default),
            settings_default,
            order,
        )
        # Chosen: one crate
        assert len(result.crates) == 1
        # Alternatives should include at least one split with more crates and higher cost
        splits_with_more = [alt for alt in result.alternatives if alt.crate_count > 1]
        assert len(splits_with_more) > 0, "Should have evaluated a split option"
        # All of them should cost more than the chosen single crate
        for alt in splits_with_more:
            assert alt.total_cost > result.chosen.total_cost, (
                f"Split {alt.description} should cost more than single crate"
            )

    elif scenario == "parts_per_package_cap":
        # SPL-07: cap of 4 gives crates of at most 4 parts
        order = order_in_code(
            ("A", 1.0, (80.0, 60.0, 40.0), 10),
        )
        result = splitter.split(
            splitter.instances(order),
            lambda k: design_crate(k, order, settings_default),
            settings_default,
            order,
            parts_per_package=4,
        )
        for c in result.crates:
            assert len(c.placements) <= 4

    elif scenario == "part_over_cap":
        # DES-16: a part over max_crate_gross_kg fails naming the part and rule
        settings = settings_with(tmp_path, ("max_crate_gross_kg = 0", "max_crate_gross_kg = 5"))
        order = order_in_code(
            ("A", 10.0, (100.0, 80.0, 60.0), 1),
        )
        with pytest.raises(DesignError) as exc:
            splitter.split(
                splitter.instances(order),
                lambda k: design_crate(k, order, settings),
                settings,
                order,
            )
        assert exc.value.part_id == "A"
        assert exc.value.rule == "DES-16"
        assert "max_crate_gross_kg" in exc.value.message

    elif scenario == "alternatives_when_not_chosen":
        # SPL-06: when single-crate is feasible but not chosen,
        # it's in alternatives with its cost
        # Use the split_to_avoid_surcharge fixture:
        # single crate is feasible (no hard cap) but not chosen
        settings = settings_with(
            tmp_path,
            ('overweight_lb = "200"', 'overweight_lb = "100"'),
            ('overweight_surcharge = "200.00"', 'overweight_surcharge = "2000.00"'),
        )
        order = order_in_code(
            ("A", 12.0, (300.0, 200.0, 150.0), 4),
        )
        result = splitter.split(
            splitter.instances(order),
            lambda k: design_crate(k, order, settings),
            settings,
            order,
        )
        # Split is chosen (at least 2 crates)
        assert len(result.crates) >= 2
        # Single-crate option should be in alternatives with crate_count=1
        single_crate_opts = [alt for alt in result.alternatives if alt.crate_count == 1]
        assert len(single_crate_opts) > 0, "Single-crate option should be in alternatives"
        # It should be the "All parts in one crate" option
        assert any(
            "all parts in one crate" in alt.description.lower() for alt in single_crate_opts
        ), "Should name single-crate option"
        # Its cost should be shown
        for alt in single_crate_opts:
            assert alt.total_cost > 0, "Alternative should have cost shown"

        # Also test the infeasible case: single-crate over cap
        settings2 = settings_with(tmp_path, ("max_crate_gross_kg = 0", "max_crate_gross_kg = 15"))
        order2 = order_in_code(("A", 10.0, (100.0, 80.0, 60.0), 2))
        result2 = splitter.split(
            splitter.instances(order2),
            lambda k: design_crate(k, order2, settings2),
            settings2,
            order2,
        )
        # Split is chosen
        assert len(result2.crates) == 2
        # Single-crate should be noted as impossible
        assert any("single-crate" in n.lower() for n in result2.notes)
