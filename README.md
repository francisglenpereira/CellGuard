# CellGuard

**Proof-producing disclosure auditor for published count tables.**

[![CI](https://github.com/francisglenpereira/CellGuard/actions/workflows/ci.yml/badge.svg)](https://github.com/francisglenpereira/CellGuard/actions/workflows/ci.yml)

A report hides a small count with "S" but still prints the row and column totals. Often the hidden
number can be calculated back. CellGuard finds every such cell, proves the answer with exact
arithmetic, and suggests what else to hide.

![Results for the sample table: one suppressed cell is exactly disclosed, with its proof](docs/images/results.png)

## What it does

- Takes a two-way count table from a CSV file, manual entry or a built-in sample.
- Two uses: prepare a table before publishing, or check one already published.
- Computes the exact range of every hidden cell, with a certificate and example tables for each.
- Shows why in plain arithmetic, for example `(17 + 14) − (13 + 15) = 3`.
- Draws the hidden cells as a row/column graph with bridges and loops.
- Suggests extra cells to hide. You accept or reject, undo, and re-audit.
- Exports a protected CSV (no hidden values), findings CSV, HTML report and a re-checkable proof
  bundle.

## Learn it

- [User manual](docs/USER_MANUAL.md) ([HTML](docs/USER_MANUAL.html)): every screen and button, step-by-step
  workflows and troubleshooting, with screenshots.
- [Interview preparation guide](docs/INTERVIEW_PREPARATION_GUIDE.md)
  ([HTML](docs/INTERVIEW_PREPARATION_GUIDE.html)): architecture, code, mathematics and a question bank.
- [Practice website](docs/interview-prep/index.html): searchable questions with hidden answers,
  bookmarks and progress. No server needed.

GitHub shows HTML files as source. Clone or download the repository and open them in a browser.

## Run it

With Docker:

```
docker build -t cellguard .
docker run --rm -p 8000:8000 cellguard
```

Without Docker (Python 3.12, Node 24), see [docs/INSTALLATION.md](docs/INSTALLATION.md).
Then open <http://localhost:8000> and load the 4×4 sample.

## How it works

Hidden cells are unknowns and totals are equations. The system matrix of a two-way table is totally
unimodular, so a linear program gives true integer bounds. The floating-point solver (HiGHS) is not
trusted: its duals are turned into exact rational certificates and its solutions into integer
tables, and a separate checker verifies both. See
[docs/MATHEMATICAL_FOUNDATIONS.md](docs/MATHEMATICAL_FOUNDATIONS.md) and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Evidence

- 3,000 random small tables (9,925 hidden cells): every interval equals exhaustive enumeration
  (`python scripts/crosscheck.py 3000`).
- Backend, frontend and real-browser tests run in CI. See [docs/TESTING.md](docs/TESTING.md).

Full audit time on one laptop (AMD Ryzen 7 7840HS, Python 3.12.4, `python scripts/benchmark.py`):

| Table | Hidden cells | Seconds (best of 3) |
|---|--:|--:|
| 10×10 | 32 | 0.04 |
| 20×20 | 111 | 0.28 |
| 50×50 | 528 | 5.07 |

## Limits

- Two-way count tables with all totals published. No higher dimensions, hierarchies, linked tables,
  rounded values or averages.
- "No disclosure detected" assumes the reader has only these figures. It is not differential privacy
  and not a guarantee of anonymity.
- Repair is a heuristic, not the smallest possible set.

More in [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Documentation

[Scope](docs/PROJECT_SCOPE.md) ·
[Architecture](docs/ARCHITECTURE.md) ·
[Mathematics](docs/MATHEMATICAL_FOUNDATIONS.md) ·
[API](docs/API.md) ·
[Installation](docs/INSTALLATION.md) ·
[Testing](docs/TESTING.md) ·
[Decisions](docs/DECISIONS.md) ·
[Roadmap](docs/DEVELOPMENT_ROADMAP.md) ·
[References](docs/REFERENCES.md) ·
[Third-party licences](THIRD_PARTY_LICENSES.md)

CellGuard is released under the [MIT licence](LICENSE).
