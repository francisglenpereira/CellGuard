"""F3: published figures become Ax = b with bounds."""

from dataclasses import replace

import pytest
from fixtures_tables import (
    REFERENCE_HIDDEN,
    REFERENCE_INTERVALS,
    REFERENCE_TRUE,
    random_cases,
    reference,
    suppressed,
    table_from,
)
from hypothesis import given, settings
from oracle import enumerate_tables

from cellguard.domain.config import Config
from cellguard.model.system import apply_threshold, build_system, validate_config


def test_reference_table_equations() -> None:
    system = build_system(reference(), Config())
    assert list(system.cells) == REFERENCE_HIDDEN
    assert {(x.kind, x.index): x.rhs for x in system.lines} == {
        ("row", 0): 17, ("row", 1): 14, ("row", 2): 11, ("row", 3): 14,
        ("col", 0): 13, ("col", 1): 15, ("col", 2): 16, ("col", 3): 12}
    assert next(x for x in system.lines if (x.kind, x.index) == ("row", 0)).members == (0, 1, 2)
    assert set(system.lower) == {0}
    assert system.upper[2] == 16 and system.upper[0] == 13  # min of the two line residuals


def test_hidden_true_values_never_influence_the_model() -> None:
    """The attacker sees only published figures."""
    full = table_from([list(r) for r in REFERENCE_TRUE])
    config = Config(complementary=frozenset(REFERENCE_HIDDEN))
    seen_by_publisher = build_system(full, config)
    seen_by_attacker = build_system(reference(), Config())
    assert replace(seen_by_publisher, sensitive=seen_by_attacker.sensitive) == seen_by_attacker


def test_without_marked_primaries_every_hidden_cell_is_sensitive() -> None:
    assert build_system(reference(), Config()).sensitive == frozenset(REFERENCE_HIDDEN)
    marked = build_system(reference(), Config(primary=frozenset({(0, 2)})))
    assert marked.sensitive == frozenset({(0, 2)})


def test_attacker_assumptions_tighten_only_primary_cells() -> None:
    config = Config(primary=frozenset({(0, 2)}), threshold=4,
                    primary_at_most_threshold=True, primary_at_least_one=True)
    system = build_system(reference(), config)
    i = system.cells.index((0, 2))
    assert (system.lower[i], system.upper[i]) == (1, 4)
    assert (system.lower[0], system.upper[0]) == (0, 13)


def test_threshold_marks_small_known_counts() -> None:
    table = table_from([[0, 1, 4], [5, 2, 9]])
    assert apply_threshold(table, 4, include_zero=False) == {(0, 1), (0, 2), (1, 1)}
    assert (0, 0) in apply_threshold(table, 4, include_zero=True)
    assert apply_threshold(suppressed(table, [(0, 1)]), 4, include_zero=False) == {(0, 2), (1, 1)}


@pytest.mark.parametrize(
    "config",
    [
        Config(required_width=0),
        Config(threshold=0),
        Config(primary=frozenset({(9, 9)})),
        Config(primary=frozenset({(0, 0)}), complementary=frozenset({(0, 0)})),
        Config(primary=frozenset({(0, 3)}), primary_at_most_threshold=True),  # value 12
        Config(primary=frozenset({(1, 1)}), primary_at_least_one=True),  # value 0
    ],
)
def test_impossible_settings_are_rejected(config: Config) -> None:
    table = table_from([[8, 6, 3, 12], [5, 0, 11, 14]])
    assert validate_config(table, config)


def test_oracle_finds_the_168_tables_of_the_reference_publication() -> None:
    count, ranges = enumerate_tables(reference(), REFERENCE_HIDDEN)
    assert count == 168
    assert [ranges[c] for c in REFERENCE_HIDDEN] == REFERENCE_INTERVALS


@settings(max_examples=150, deadline=None)
@given(random_cases())
def test_the_true_table_always_satisfies_the_model(case) -> None:  # type: ignore[no-untyped-def]
    table, hidden = case
    system = build_system(table, replace(Config(), complementary=frozenset(hidden)))
    truth = [table.values[r][c] for r, c in system.cells]
    for line in system.lines:
        assert sum(truth[i] for i in line.members) == line.rhs
    for value, lo, hi in zip(truth, system.lower, system.upper, strict=True):
        assert lo <= value <= hi
