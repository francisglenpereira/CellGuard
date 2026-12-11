"""Strict CSV reader. Every problem is reported with a position; nothing is filled in."""

import csv
import io
import re

from cellguard.domain.table import MAX_COLS, MAX_LABEL, MAX_ROWS, MAX_VALUE, Issue, Table

MAX_BYTES = 256 * 1024
_COUNT = re.compile(r"[0-9]+")


class ParseError(ValueError):
    def __init__(self, issues: list[Issue]) -> None:
        super().__init__("; ".join(i.message for i in issues))
        self.issues = issues


def _fail(message: str) -> ParseError:
    return ParseError([Issue(None, None, message)])


def _read_rows(data: bytes) -> list[list[str]]:
    if len(data) > MAX_BYTES:
        raise _fail(f"The file is too large; the limit is {MAX_BYTES // 1024} KB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise _fail("The file is not valid UTF-8 text. Save it as 'CSV UTF-8'.") from None
    try:
        rows = [[c.strip() for c in row]
                for row in csv.reader(io.StringIO(text, newline=""), skipinitialspace=True)]
    except csv.Error:
        raise _fail("The file could not be read as CSV.") from None
    while rows and not any(rows[-1]):
        rows.pop()
    if not rows:
        raise _fail("The file is empty.")
    return rows


def _count(token: str, row: int | None, col: int | None, what: str,
           issues: list[Issue]) -> int:
    if not _COUNT.fullmatch(token):
        if not token:
            problem = "is empty; write 0 for zero or S for suppressed"
        elif token.upper() == "NA":
            problem = "is marked missing, which is not supported"
        else:
            problem = "must be a whole number of 0 or more, or S"
        issues.append(Issue(row, col, f"{what} {problem}."))
        return 0
    if len(token) > 12 or int(token) > MAX_VALUE:
        issues.append(Issue(row, col, f"{what} is larger than {MAX_VALUE:,}."))
        return 0
    return int(token)


def _check_labels(labels: list[str], kind: str, issues: list[Issue]) -> None:
    for i, label in enumerate(labels, 1):
        if not label:
            issues.append(Issue(None, None, f"{kind} {i} has no label."))
        elif len(label) > MAX_LABEL:
            issues.append(Issue(None, None, f"{kind} {i} has a label over {MAX_LABEL} characters."))
    if len(set(labels)) != len(labels):
        issues.append(Issue(None, None, f"A {kind.lower()} label is used twice."))


def parse_csv(data: bytes) -> Table:
    rows = _read_rows(data)
    header, body = rows[0], rows[1:]
    if len(header) < 2 or header[-1].lower() != "total":
        raise _fail("The last column of the header row must be 'Total'.")
    if not body or body[-1][0].lower() != "total":
        raise _fail("The last row must start with 'Total'.")
    col_labels, interior, footer = header[1:-1], body[:-1], body[-1]
    if not col_labels or not interior:
        raise _fail("The table needs at least one data row and one data column.")
    if len(col_labels) > MAX_COLS or len(interior) > MAX_ROWS:
        raise _fail(f"The table may have at most {MAX_ROWS} rows and {MAX_COLS} columns.")
    for number, row in enumerate(body, 1):
        if len(row) != len(header):
            raise _fail(f"Data line {number} has {len(row)} cells; expected {len(header)}.")

    issues: list[Issue] = []
    row_labels = [row[0] for row in interior]
    _check_labels(row_labels, "Row", issues)
    _check_labels(col_labels, "Column", issues)

    values: list[tuple[int | None, ...]] = []
    row_totals: list[int] = []
    for r, row in enumerate(interior, 1):
        values.append(tuple(
            None if token.upper() == "S" else _count(token, r, c, f"Row {r}, column {c}", issues)
            for c, token in enumerate(row[1:-1], 1)))
        row_totals.append(_count(row[-1], r, None, f"The total of row {r}", issues))
    col_totals = [_count(t, None, c, f"The total of column {c}", issues)
                  for c, t in enumerate(footer[1:-1], 1)]
    grand = _count(footer[-1], None, None, "The grand total", issues)
    if issues:
        raise ParseError(issues)
    return Table(tuple(row_labels), tuple(col_labels), tuple(values),
                 tuple(row_totals), tuple(col_totals), grand)
