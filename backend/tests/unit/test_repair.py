"""F8: suggestions must really work when re-audited, and failure must be admitted."""

from dataclasses import replace

from fixtures_tables import REFERENCE_HIDDEN, random_cases, reference, suppressed, table_from
from hypothesis import given, settings
from hypothesis import strategies as st

from cellguard.audit import audit
from cellguard.domain.config import Config
from cellguard.domain.table import Table
from cellguard.model.system import build_system
from cellguard.repair.search import suggest
from cellguard.solve.bounds import solve_bounds


def widths(table: Table, config: Config) -> dict[tuple[int, int], int]:
    return {r.cell: r.upper_bound - r.lower_bound  # type: ignore[operator]
            for r in solve_bounds(table, config)}


def apply(config: Config, cells) -> Config:  # type: ignore[no-untyped-def]
    return replace(config, complementary=config.complementary | frozenset(cells))


def test_added_complementary_cells_do_not_become_sensitive() -> None:
    system = build_system(reference(), apply(Config(), [(3, 0)]))
    assert system.sensitive == frozenset(REFERENCE_HIDDEN)


def test_reference_leak_is_repaired_with_the_smallest_cell() -> None:
    config = Config(required_width=5)
    plan = suggest(reference(), config)
    assert plan.added == ((3, 0),) and not plan.unresolved
    assert plan.before[(0, 2)] == (3, 3) and plan.after[(0, 2)] == (0, 16)
    assert (3, 0) in [cell for cell, _ in plan.steps[0].cycle]
    after = {r.cell: r.status for r in audit(reference(), apply(config, plan.added))}
    assert after[(0, 2)] == "no_disclosure"


def test_rejected_cells_are_never_suggested_again() -> None:
    config = Config(required_width=5)
    plan = suggest(reference(), config, rejected=frozenset({(3, 0)}))
    assert plan.added and (3, 0) not in plan.added
    assert widths(reference(), apply(config, plan.added))[(0, 2)] >= 5


def test_nothing_is_suggested_when_nothing_is_exposed() -> None:
    plan = suggest(reference(), Config(required_width=5, primary=frozenset({(0, 0)})))
    assert plan.added == () and not plan.unresolved and not plan.before


def test_a_lone_hidden_cell_needs_three_more() -> None:
    table = suppressed(table_from([[6, 7], [8, 9]]), [(0, 0)])
    config = Config(required_width=4)
    plan = suggest(table, config)
    assert set(plan.added) == {(0, 1), (1, 0), (1, 1)}
    assert widths(table, apply(config, plan.added))[(0, 0)] >= 4


def test_unprotectable_cells_are_reported_not_hidden_in_vain() -> None:
    table = suppressed(table_from([[1, 0], [0, 0]]), [(0, 0)])
    plan = suggest(table, Config(required_width=5))
    assert plan.added == () and plan.unresolved == {(0, 0): "unprotectable"}


def test_rejecting_every_route_says_no_repair_was_found() -> None:
    table = suppressed(table_from([[6, 7], [8, 9]]), [(0, 0)])
    plan = suggest(table, Config(required_width=4), rejected=frozenset({(1, 1)}))
    assert plan.unresolved == {(0, 0): "unprotectable"}


def test_expired_budget_is_unresolved_not_success() -> None:
    plan = suggest(reference(), Config(required_width=5), deadline=0.0)
    assert plan.added == () and set(plan.unresolved.values()) == {"unverified"}


@settings(max_examples=150, deadline=None)
@given(random_cases(max_side=4, max_value=6), st.integers(1, 6))
def test_plans_survive_a_fresh_audit_and_are_complete(case, width) -> None:  # type: ignore[no-untyped-def]
    full, hidden = case
    table = suppressed(full, hidden)
    config = Config(required_width=width)
    plan = suggest(table, config)
    assert not set(plan.added) & set(hidden)
    after = widths(table, apply(config, plan.added))
    everything = [(r, c) for r in range(table.shape[0]) for c in range(table.shape[1])
                  if (r, c) not in hidden]
    best = widths(table, apply(config, everything))
    for cell in hidden:
        if best[cell] >= width:
            assert after[cell] >= width and cell not in plan.unresolved
        else:
            assert plan.unresolved[cell] == "unprotectable"
