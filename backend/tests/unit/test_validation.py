"""F2: a table whose published figures contradict each other must be rejected."""

from dataclasses import replace

import pytest

from cellguard.domain.table import Table
from cellguard.validation.table_checks import validate_table

# rows (3, 4) / cols (5, 2); one suppressed cell
GOOD = Table(("a", "b"), ("x", "y"), ((None, 1), (3, 1)), (3, 4), (5, 2), 7)


def messages(table: Table) -> list[tuple[int | None, int | None, str]]:
    return [(i.row, i.col, i.message) for i in validate_table(table)]


def test_consistent_table_has_no_issues() -> None:
    assert messages(GOOD) == []


def test_published_cells_may_not_exceed_a_total() -> None:
    found = messages(replace(GOOD, values=((None, 9), (3, 1))))
    assert (1, None) in [(r, c) for r, c, _ in found]
    assert "exceed" in found[0][2] and "6" in found[0][2]  # 9 - 3


def test_fully_published_line_must_add_up_exactly() -> None:
    found = messages(replace(GOOD, values=((None, 1), (3, 0))))
    assert (2, None) in [(r, c) for r, c, _ in found]


def test_column_contradiction_is_located() -> None:
    found = messages(replace(GOOD, values=((None, 3), (3, 1))))
    assert (None, 2) in [(r, c) for r, c, _ in found]


@pytest.mark.parametrize("grand", [6, 8])
def test_grand_total_must_match_both_margins(grand: int) -> None:
    assert any("grand total" in m.lower() for *_, m in messages(replace(GOOD, grand_total=grand)))


@pytest.mark.parametrize(
    "table",
    [
        replace(GOOD, values=((None, 1),)),
        replace(GOOD, values=((None,), (3,))),
        replace(GOOD, row_totals=(3,)),
        replace(GOOD, col_totals=(5, 2, 0)),
        replace(GOOD, row_labels=("a", "a")),
        replace(GOOD, row_labels=("", "b")),
        replace(GOOD, values=((None, -1), (3, 1))),
        replace(GOOD, row_totals=(3, 2_000_000_000)),
        Table((), (), (), (), (), 0),
        Table(tuple(map(str, range(51))), ("x",), ((0,),) * 51, (0,) * 51, (0,), 0),
    ],
)
def test_malformed_structure_from_any_source_is_rejected(table: Table) -> None:
    assert validate_table(table)
