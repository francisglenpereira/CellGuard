# API

All requests are stateless. Errors have the form `{"issues": [{"row", "col", "message"}]}`.
Rows and columns in `issues` are 1-based; cells elsewhere are 0-based `[row, column]`.

| Method and path | Body | Response |
|---|---|---|
| `GET /api/health` | | status, version, demo flag, limits |
| `GET /api/samples` | | CSV template and sample projects |
| `POST /api/parse` | raw CSV (≤256 KB) | `{table}` |
| `POST /api/validate` | `{table, config, include_zero}` | `{issues, hidden, sensitive, small_cells}` |
| `POST /api/audit` | `{table, config}` | NDJSON stream: `start`, `finding`…, `done` or `error` |
| `POST /api/repair` | `{table, config, rejected}` | `{added, steps, before, after, unresolved}` |
| `POST /api/verify` | proof bundle (≤20 MB) | `{valid, checked, problems}` |
| `POST /api/export/{protected,findings,report,bundle}` | `{table, config, name, description, accepted, rejected}` | file |

`table` = `{row_labels, col_labels, values (null = suppressed), row_totals, col_totals, grand_total}`.
`config` = `{required_width, threshold, primary, complementary, primary_at_most_threshold,
primary_at_least_one}`.

In a `finding`, `lower`/`upper` hold `{bound, multipliers, witness}`. `witness` is an index into the
list built by appending each finding's `new_witnesses`; each entry lists values in the order of
`start.cells`.

**Limits (environment variables):** `CELLGUARD_MAX_SIDE` (50), `CELLGUARD_TIME_BUDGET` (60 s),
`CELLGUARD_MAX_JOBS` (2), `CELLGUARD_DEMO` (`1` shows the public-demo warning).
