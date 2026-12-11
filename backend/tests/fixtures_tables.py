"""Shared golden tables and random-table strategy."""

from pathlib import Path

from hypothesis import strategies as st

from cellguard.domain.table import Table
from cellguard.io.csv_parser import parse_csv

REFERENCE_CSV = Path(__file__).resolve().parents[2] / "samples" / "reference_4x4.csv"
REFERENCE_TRUE = ((8, 6, 3, 12), (5, 9, 11, 14), (15, 13, 7, 4), (10, 16, 6, 8))
REFERENCE_HIDDEN = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (2, 2), (2, 3), (3, 2), (3, 3)]
REFERENCE_INTERVALS = [(0, 13), (1, 14), (3, 3), (0, 13), (1, 14),
                       (0, 11), (0, 11), (2, 13), (1, 12)]


def reference() -> Table:
    return parse_csv(REFERENCE_CSV.read_bytes())


def table_from(values: list[list[int]]) -> Table:
    rows, cols = len(values), len(values[0])
    return Table(tuple(f"R{r}" for r in range(rows)), tuple(f"C{c}" for c in range(cols)),
                 tuple(tuple(v) for v in values), tuple(sum(v) for v in values),
                 tuple(sum(v[c] for v in values) for c in range(cols)),
                 sum(sum(v) for v in values))


def suppressed(table: Table, hidden: list[tuple[int, int]]) -> Table:
    from dataclasses import replace

    return replace(table, values=tuple(
        tuple(None if (r, c) in hidden else v for c, v in enumerate(line))
        for r, line in enumerate(table.values)))


@st.composite
def random_cases(draw: st.DrawFn, max_side: int = 3, max_value: int = 5
                 ) -> tuple[Table, list[tuple[int, int]]]:
    """A fully known table and a non-empty set of cells to hide."""
    rows, cols = draw(st.integers(1, max_side)), draw(st.integers(1, max_side))
    values = [[draw(st.integers(0, max_value)) for _ in range(cols)] for _ in range(rows)]
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    hidden = draw(st.lists(st.sampled_from(cells), min_size=1, unique=True))
    return table_from(values), sorted(hidden)
