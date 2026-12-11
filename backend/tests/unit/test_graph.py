"""F7: bridges, shift cycles and the bridge form of a proof."""

import networkx as nx
from fixtures_tables import REFERENCE_HIDDEN, random_cases, reference, suppressed
from hypothesis import given, settings
from hypothesis import strategies as st

from cellguard.audit import audit
from cellguard.domain.config import Config
from cellguard.graph.analysis import find_bridges, shift_cycle
from cellguard.model.system import build_system
from cellguard.solve.bounds import solve_bounds
from cellguard.verify.checker import check_witness

CELLS = st.sets(st.tuples(st.integers(0, 6), st.integers(0, 6)), max_size=25)


def test_reference_table_has_one_bridge() -> None:
    assert find_bridges(REFERENCE_HIDDEN) == {(0, 2)}


def test_trees_cycles_and_separate_pieces() -> None:
    assert find_bridges([]) == set()
    assert find_bridges([(0, 0)]) == {(0, 0)}
    assert find_bridges([(0, 0), (0, 1), (1, 1)]) == {(0, 0), (0, 1), (1, 1)}
    assert find_bridges([(0, 0), (0, 1), (1, 0), (1, 1)]) == set()
    assert find_bridges([(0, 0), (0, 1), (1, 0), (1, 1), (2, 2)]) == {(2, 2)}


def test_long_path_does_not_overflow_the_stack() -> None:
    path = [(i, i) for i in range(5000)] + [(i + 1, i) for i in range(4999)]
    assert len(find_bridges(path)) == len(path)


@settings(max_examples=300, deadline=None)
@given(CELLS)
def test_bridges_agree_with_networkx(cells) -> None:  # type: ignore[no-untyped-def]
    graph = nx.Graph((("row", r), ("col", c)) for r, c in cells)
    expected = {tuple(i for _, i in sorted(edge, key=lambda n: n[0] != "row"))
                for edge in nx.bridges(graph)}
    assert find_bridges(sorted(cells)) == expected


@settings(max_examples=200, deadline=None)
@given(random_cases(), st.booleans())
def test_a_cell_can_move_exactly_when_it_lies_on_a_residual_cycle(case, positive) -> None:  # type: ignore[no-untyped-def]
    full, hidden = case
    primary = frozenset(c for c in hidden if positive and full.values[c[0]][c[1]] >= 1)
    config = Config(primary=primary, primary_at_least_one=positive)
    table = suppressed(full, hidden)
    system = build_system(table, config)
    results = list(solve_bounds(table, config))
    witness = results[0].lower.witness if results[0].lower else {}
    for i, result in enumerate(results):
        cycle = shift_cycle(system, witness, i)
        assert (cycle is None) == (result.lower_bound == result.upper_bound)
        if cycle:
            moved = dict(witness)
            for cell, delta in cycle:
                moved[cell] += delta
            assert moved[result.cell] != witness[result.cell]
            assert check_witness(table, config, result.cell, moved[result.cell], moved) == []


def test_audit_reports_bridges_cycles_and_the_clean_bridge_proof() -> None:
    reports = {r.cell: r for r in audit(reference(), Config())}
    leak = reports[(0, 2)]
    assert leak.bridge and leak.cycle is None
    assert leak.upper_explanation and leak.lower_explanation
    assert leak.upper_explanation.arithmetic == "(17 + 14) − (13 + 15) = 3"
    assert leak.lower_explanation.arithmetic == "(17 + 14) − (13 + 15) = 3"
    open_cell = reports[(0, 0)]
    assert not open_cell.bridge and open_cell.cycle and len(open_cell.cycle) >= 4
