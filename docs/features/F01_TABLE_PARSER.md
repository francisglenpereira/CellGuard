# F1 — Table model and CSV parser

**Purpose:** turn an uploaded CSV into a typed table without guessing anything.

**User workflow:** choose a file → see the table, or a list of errors that name the row and column.
(The file picker arrives with the interface; this feature provides the engine.)

**Format:** header `Row,<columns…>,Total`; data rows; last row `Total,…`.
Cells: a whole number (0 included) or `S`. Blank and `NA` are errors. Totals must be numbers.

**Limits:** 256 KB, 50×50 interior, labels ≤100 characters, counts ≤1,000,000,000.

**Errors:** all bad cells are collected; messages cite positions and never repeat cell contents.

**Acceptance:** the tests in `backend/tests/unit/test_csv_parser.py` pass, including both shipped samples.
