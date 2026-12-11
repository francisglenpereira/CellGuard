"""Brute-force enumerator used only by tests. Deliberately shares no code with the application."""

from collections.abc import Mapping

from cellguard.domain.table import Table

Cell = tuple[int, int]


def enumerate_tables(table: Table, hidden: list[Cell],
                     bounds: Mapping[Cell, tuple[int, int]] | None = None,
                     ) -> tuple[int, dict[Cell, tuple[int, int]]]:
    """Return (number of consistent integer fillings, {cell: (min, max)})."""
    rows, cols = table.shape
    row_left = [table.row_totals[r] - sum(table.values[r][c] or 0 for c in range(cols)
                if (r, c) not in hidden) for r in range(rows)]
    col_left = [table.col_totals[c] - sum(table.values[r][c] or 0 for r in range(rows)
                if (r, c) not in hidden) for c in range(cols)]
    order = sorted(hidden)
    seen: dict[Cell, tuple[int, int]] = {}
    current: dict[Cell, int] = {}
    count = 0

    def walk(i: int) -> None:
        nonlocal count
        if i == len(order):
            if any(row_left) or any(col_left):
                return
            count += 1
            for cell, v in current.items():
                lo, hi = seen.get(cell, (v, v))
                seen[cell] = (min(lo, v), max(hi, v))
            return
        r, c = order[i]
        lo, hi = (bounds or {}).get((r, c), (0, 10**9))
        hi = min(hi, row_left[r], col_left[c])
        if not any(x[0] == r for x in order[i + 1:]):
            lo = max(lo, row_left[r])
        if not any(x[1] == c for x in order[i + 1:]):
            lo = max(lo, col_left[c])
        for v in range(lo, hi + 1):
            current[(r, c)] = v
            row_left[r] -= v
            col_left[c] -= v
            walk(i + 1)
            row_left[r] += v
            col_left[c] += v

    walk(0)
    return count, seen
