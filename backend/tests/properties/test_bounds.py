"""F5: solver bounds equal exhaustive enumeration, and every one is proven exactly."""

from dataclasses import replace

import pytest
from fixtures_tables import (
    REFERENCE_HIDDEN,
    REFERENCE_INTERVALS,
    random_cases,
    reference,
    suppressed,
    table_from,
)
from hypothesis import given, settings
from hypothesis import strategies as st
from oracle import enumerate_tables

from cellguard.domain.config import Config
from cellguard.domain.table import Table
from cellguard.model.system import build_system
from cellguard.solve.bounds import CellBounds, InfeasibleError, solve_bounds
from cellguard.verify.checker import check_certificate, check_witness


def prove(table: Table, config: Config, result: CellBounds) -> None:
    for side, claim in ((result.lower, result.lower_bound), (result.upper, result.upper_bound)):
        assert side is not None
        assert side.certificate.bound == claim
        assert check_certificate(table, config, side.certificate) == []
        assert check_witness(table, config, result.cell, claim, side.witness) == []


def test_reference_intervals_are_proven() -> None:
    results = list(solve_bounds(reference(), Config()))
    assert [r.cell for r in results] == REFERENCE_HIDDEN
    assert [(r.lower_bound, r.upper_bound) for r in results] == REFERENCE_INTERVALS
    for result in results:
        assert result.verified
        prove(reference(), Config(), result)


def test_two_by_two_block() -> None:
    table = suppressed(table_from([[5, 2], [7, 2]]), [(0, 0), (0, 1), (1, 0), (1, 1)])
    first = next(iter(solve_bounds(table, Config())))
    assert (first.lower_bound, first.upper_bound) == (3, 7)


def test_all_zero_line_and_single_hidden_cell_are_exact() -> None:
    zero = suppressed(table_from([[0, 0], [4, 5]]), [(0, 0), (0, 1)])
    assert [(r.lower_bound, r.upper_bound) for r in solve_bounds(zero, Config())] == [(0, 0)] * 2
    single = suppressed(table_from([[6, 1], [2, 3]]), [(0, 0)])
    (only,) = solve_bounds(single, Config())
    assert (only.lower_bound, only.upper_bound, only.verified) == (6, 6, True)


def test_contradictory_assumptions_are_infeasible_not_a_pass() -> None:
    # both hidden cells must be >= 1 but their row only holds 1
    table = suppressed(table_from([[1, 0], [3, 3]]), [(0, 0), (0, 1)])
    config = Config(primary=frozenset({(0, 0), (0, 1)}), primary_at_least_one=True)
    with pytest.raises(InfeasibleError):
        list(solve_bounds(table, config))


def test_expired_time_budget_reports_unverified() -> None:
    results = list(solve_bounds(reference(), Config(), deadline=0.0))
    assert len(results) == 9
    assert not any(r.verified for r in results)
    assert all(r.lower_bound is None and r.upper_bound is None for r in results)


def test_solver_failure_reports_unverified(monkeypatch: pytest.MonkeyPatch) -> None:
    from cellguard.solve import bounds

    monkeypatch.setattr(bounds._Model, "optimise", lambda self, i, sense, deadline: None)
    assert not any(r.verified for r in solve_bounds(reference(), Config()))


def test_a_wrong_solver_answer_cannot_become_verified(monkeypatch: pytest.MonkeyPatch) -> None:
    from cellguard.solve import bounds

    real = bounds._Model.optimise

    def lying(self, i, sense, deadline):  # type: ignore[no-untyped-def]
        x, y = real(self, i, sense, deadline)
        return x, [0.0] * len(y)  # useless multipliers

    monkeypatch.setattr(bounds._Model, "optimise", lying)
    results = {r.cell: r for r in solve_bounds(reference(), Config())}
    # R1.C1: its own limits [0, 13] are the answer, so even y = 0 proves them
    assert results[(0, 0)].verified
    # R1.C3: y = 0 only proves [0, 16], which does not match the solver claim of 3
    assert not results[(0, 2)].verified


@settings(max_examples=250, deadline=None)
@given(random_cases(), st.booleans(), st.booleans())
def test_bounds_match_enumeration_and_are_proven(case, cap, positive) -> None:  # type: ignore[no-untyped-def]
    full, hidden = case
    primary = frozenset(
        (r, c) for r, c in hidden
        if (not cap or full.values[r][c] <= 3) and (not positive or full.values[r][c] >= 1))
    config = Config(primary=primary, complementary=frozenset(hidden) - primary, threshold=3,
                    primary_at_most_threshold=cap, primary_at_least_one=positive)
    table = suppressed(full, hidden)
    system = build_system(table, config)
    limits = dict(zip(system.cells, zip(system.lower, system.upper, strict=True), strict=True))
    _, ranges = enumerate_tables(table, hidden, limits)
    for result in solve_bounds(table, config):
        r, c = result.cell
        assert result.verified
        assert (result.lower_bound, result.upper_bound) == ranges[result.cell]
        assert result.lower_bound <= full.values[r][c] <= result.upper_bound
        prove(table, config, result)


@settings(max_examples=80, deadline=None)
@given(random_cases(), st.randoms(use_true_random=False))
def test_hiding_more_never_narrows_and_transposing_only_permutes(case, rng) -> None:  # type: ignore[no-untyped-def]
    full, hidden = case
    table = suppressed(full, hidden)
    before = {r.cell: (r.lower_bound, r.upper_bound) for r in solve_bounds(table, Config())}

    others = [(r, c) for r in range(full.shape[0]) for c in range(full.shape[1])
              if (r, c) not in hidden]
    if others:
        extra = rng.choice(others)
        more = Config(complementary=frozenset({extra}))
        after = {r.cell: (r.lower_bound, r.upper_bound) for r in solve_bounds(table, more)}
        for cell, (low, high) in before.items():
            assert after[cell][0] <= low and after[cell][1] >= high

    flipped = replace(table, row_labels=table.col_labels, col_labels=table.row_labels,
                      values=tuple(zip(*table.values, strict=True)),
                      row_totals=table.col_totals, col_totals=table.row_totals)
    mirrored = {(r.cell[1], r.cell[0]): (r.lower_bound, r.upper_bound)
                for r in solve_bounds(flipped, Config())}
    assert mirrored == before
