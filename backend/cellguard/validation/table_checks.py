"""Structural and arithmetic checks. Applies to tables from CSV, the grid editor or the API."""

from cellguard.domain.table import MAX_COLS, MAX_LABEL, MAX_ROWS, MAX_VALUE, Issue, Table


def _structure(table: Table) -> list[Issue]:
    rows, cols = table.shape
    problems: list[str] = []
    if not 1 <= rows <= MAX_ROWS or not 1 <= cols <= MAX_COLS:
        problems.append(f"The table needs 1 to {MAX_ROWS} rows and 1 to {MAX_COLS} columns.")
    if len(table.values) != rows or any(len(line) != cols for line in table.values):
        problems.append("The cells do not match the number of row and column labels.")
    if len(table.row_totals) != rows or len(table.col_totals) != cols:
        problems.append("There must be one total for every row and column.")
    for labels in (table.row_labels, table.col_labels):
        if len(set(labels)) != len(labels) or any(not x or len(x) > MAX_LABEL for x in labels):
            problems.append(f"Labels must be unique, not empty and at most {MAX_LABEL} characters.")
    numbers = [v for line in table.values for v in line if v is not None]
    numbers += [*table.row_totals, *table.col_totals, table.grand_total]
    if any(not 0 <= n <= MAX_VALUE for n in numbers):
        problems.append(f"Every count must be between 0 and {MAX_VALUE:,}.")
    return [Issue(None, None, p) for p in problems]


def _line(cells: tuple[int | None, ...], total: int, name: str,
          row: int | None, col: int | None) -> list[Issue]:
    published = sum(v for v in cells if v is not None)
    if published > total:
        message = f"{name}: published cells exceed the total by {published - total}."
    elif None not in cells and published != total:
        message = f"{name}: cells add to {published}, but the total says {total}."
    else:
        return []
    return [Issue(row, col, message)]


def validate_table(table: Table) -> list[Issue]:
    issues = _structure(table)
    if issues:
        return issues
    for r, cells in enumerate(table.values):
        issues += _line(cells, table.row_totals[r], f"Row {r + 1}", r + 1, None)
    for c, column in enumerate(zip(*table.values, strict=True)):
        issues += _line(column, table.col_totals[c], f"Column {c + 1}", None, c + 1)
    for totals, what in ((table.row_totals, "row"), (table.col_totals, "column")):
        if sum(totals) != table.grand_total:
            issues.append(Issue(None, None, f"The {what} totals add to {sum(totals)}, "
                                f"but the grand total says {table.grand_total}."))
    return issues
