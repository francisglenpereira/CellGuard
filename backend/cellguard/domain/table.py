"""Pure data types for a two-way count table. No I/O, no solver."""

from dataclasses import dataclass

Cell = tuple[int, int]  # (row index, column index), zero based

MAX_ROWS = 50
MAX_COLS = 50
MAX_VALUE = 1_000_000_000
MAX_LABEL = 100


@dataclass(frozen=True)
class Issue:
    """A problem with the input. row/col are 1-based positions in the interior, or None."""

    row: int | None
    col: int | None
    message: str


@dataclass(frozen=True)
class Table:
    row_labels: tuple[str, ...]
    col_labels: tuple[str, ...]
    values: tuple[tuple[int | None, ...], ...]  # None = suppressed, value not known
    row_totals: tuple[int, ...]
    col_totals: tuple[int, ...]
    grand_total: int

    @property
    def shape(self) -> tuple[int, int]:
        return len(self.row_labels), len(self.col_labels)
