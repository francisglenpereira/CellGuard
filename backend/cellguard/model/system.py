"""Turn published figures and attacker assumptions into Ax = b, lower <= x <= upper."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from cellguard.domain.config import Config
from cellguard.domain.table import Cell, Issue, Table


@dataclass(frozen=True)
class Line:
    """One equation: the sum of the member variables equals rhs. A sparse row of A."""

    kind: Literal["row", "col"]
    index: int
    rhs: int
    members: tuple[int, ...]


@dataclass(frozen=True)
class System:
    cells: tuple[Cell, ...]  # variable i is the hidden cell cells[i]
    lines: tuple[Line, ...]
    lower: tuple[int, ...]
    upper: tuple[int, ...]
    sensitive: frozenset[Cell]


def hidden_cells(table: Table, config: Config) -> tuple[Cell, ...]:
    unknown = {(r, c) for r, line in enumerate(table.values)
               for c, v in enumerate(line) if v is None}
    return tuple(sorted(unknown | config.primary | config.complementary))


@lru_cache(maxsize=4)
def build_system(table: Table, config: Config) -> System:
    cells = hidden_cells(table, config)
    position = {cell: i for i, cell in enumerate(cells)}
    rows, cols = table.shape
    lines: list[Line] = []
    residual: dict[tuple[str, int], int] = {}
    kinds: tuple[tuple[Literal["row", "col"], int, int], ...] = (("row", rows, cols),
                                                                ("col", cols, rows))
    for kind, count, length in kinds:
        totals = table.row_totals if kind == "row" else table.col_totals
        for index in range(count):
            line = [(index, k) if kind == "row" else (k, index) for k in range(length)]
            members = tuple(position[x] for x in line if x in position)
            if not members:
                continue
            published = sum(table.values[r][c] or 0 for r, c in line if (r, c) not in position)
            residual[kind, index] = totals[index] - published
            lines.append(Line(kind, index, totals[index] - published, members))
    lower, upper = [], []
    for r, c in cells:
        lo, hi = 0, min(residual["row", r], residual["col", c])
        if (r, c) in config.primary:
            if config.primary_at_least_one:
                lo = 1
            if config.primary_at_most_threshold:
                hi = min(hi, config.threshold)
        lower.append(lo)
        upper.append(hi)
    # without marked primaries, every hidden cell except the added protective ones matters
    sensitive = frozenset(config.primary) or frozenset(cells) - config.complementary
    return System(cells, tuple(lines), tuple(lower), tuple(upper), sensitive)


def apply_threshold(table: Table, threshold: int, include_zero: bool) -> set[Cell]:
    smallest = 0 if include_zero else 1
    return {(r, c) for r, line in enumerate(table.values) for c, v in enumerate(line)
            if v is not None and smallest <= v <= threshold}


def validate_config(table: Table, config: Config) -> list[Issue]:
    rows, cols = table.shape
    problems: list[str] = []
    if config.required_width < 1:
        problems.append("The required uncertainty width must be at least 1.")
    if config.threshold < 1:
        problems.append("The suppression threshold must be at least 1.")
    if config.primary & config.complementary:
        problems.append("A cell cannot be both primary and complementary.")
    marked = config.primary | config.complementary
    if any(not (0 <= r < rows and 0 <= c < cols) for r, c in marked):
        return [Issue(None, None, "A marked cell is outside the table.")]
    issues = [Issue(None, None, p) for p in problems]
    for r, c in sorted(config.primary):
        value = table.values[r][c]
        if value is None:
            continue
        if config.primary_at_most_threshold and value > config.threshold:
            issues.append(Issue(r + 1, c + 1, f"Row {r + 1}, column {c + 1} is above the "
                                "threshold, so 'primary cells are small' would be false."))
        if config.primary_at_least_one and value == 0:
            issues.append(Issue(r + 1, c + 1, f"Row {r + 1}, column {c + 1} is zero, so "
                                "'primary cells are at least 1' would be false."))
    return issues
