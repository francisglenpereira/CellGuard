# Implementation log

## F0 — Repository setup (2026-12-11)

**Objective:** A repository in which later features can be tested and published safely.

**Design decisions**
- src layout under backend/
- CI runs lint, mypy and pytest on Ubuntu and Windows
- Dependencies pinned to the versions listed in the specification

**Mathematics:** none

**Files created** (14): `.gitattributes`, `.github/workflows/ci.yml`, `.gitignore`, `README.md`, `backend/cellguard/__init__.py`, `backend/cellguard/py.typed`, `backend/pyproject.toml`, `backend/tests/unit/test_repo_hygiene.py`, `docs/DECISIONS.md`, `docs/IMPLEMENTATION_LOG.md`, `docs/KNOWN_LIMITATIONS.md`, `docs/PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md`, `docs/TEST_RESULTS.md`, `docs/features/F00_REPOSITORY_SETUP.md`

**Files modified** (0): none

**Unit tests added:** 8 repository hygiene tests (tests/unit/test_repo_hygiene.py), watched failing 7 of 8 before .gitignore existed

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 1 source file |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 8 passed in 1.62s |

**Issues and fixes**
- The committed copy of the specification had the owner's e-mail address removed from its text

**Remaining limitations**
- CI result on GitHub is checked after the push
- No LICENSE file until the owner chooses one

**Commit:** `99169441e6140e3a8c35f1feb43673de8976680a`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F1 — Table model and CSV parser (2026-12-11)

**Objective:** Turn CSV bytes into a typed table or a list of located errors.

**Design decisions**
- S marks a suppressed cell; 0 is an ordinary count; blank and NA are rejected
- All cell errors are collected before failing
- Messages cite positions only, so they are safe to log
- Digits are matched with [0-9], so signs, decimals, exponents and non-ASCII digits are rejected

**Mathematics:** none

**Files created** (8): `backend/cellguard/domain/__init__.py`, `backend/cellguard/domain/table.py`, `backend/cellguard/io/__init__.py`, `backend/cellguard/io/csv_parser.py`, `backend/tests/unit/test_csv_parser.py`, `docs/features/F01_TABLE_PARSER.md`, `samples/reference_4x4.csv`, `samples/template.csv`

**Files modified** (0): none

**Unit tests added:** parser tests in tests/unit/test_csv_parser.py (written and run before the parser existed: import error)

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 5 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 35 passed in 1.63s |

**Issues and fixes**
- none

**Remaining limitations**
- Semicolon-delimited files are not supported

**Commit:** `de4317f1dc0d19792242c64f3de44d23c22c6d7e`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F2 — Validation (2026-12-11)

**Objective:** Reject contradictory or malformed figures before computation.

**Design decisions**
- The same checks apply to CSV, manual entry and API input
- Joint infeasibility is left to the solver

**Mathematics:** Line residuals must be non-negative; both margins must sum to the grand total

**Files created** (4): `backend/cellguard/validation/__init__.py`, `backend/cellguard/validation/table_checks.py`, `backend/tests/unit/test_validation.py`, `docs/features/F02_VALIDATION.md`

**Files modified** (0): none

**Unit tests added:** validation tests in tests/unit/test_validation.py (watched failing on missing module)

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 7 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 51 passed in 1.58s |

**Issues and fixes**
- none

**Remaining limitations**
- Does not detect joint infeasibility

**Commit:** `1e7875fa3f5258497bb3108c5c94cfb13eda6179`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F3 — Constraint builder and brute-force oracle (2026-12-11)

**Objective:** Express an outsider's knowledge as Ax = b with bounds.

**Design decisions**
- Sparse form: each equation lists its member variables
- Sensitive = marked primary cells, or all hidden cells if none are marked
- The oracle lives in tests/ and imports nothing from the model

**Mathematics:** Bipartite incidence system; upper bound = min of the two line residuals, optionally the threshold

**Files created** (7): `backend/cellguard/domain/config.py`, `backend/cellguard/model/__init__.py`, `backend/cellguard/model/system.py`, `backend/tests/fixtures_tables.py`, `backend/tests/oracle.py`, `backend/tests/unit/test_model.py`, `docs/features/F03_CONSTRAINT_BUILDER.md`

**Files modified** (1): `ackend/pyproject.toml`

**Unit tests added:** tests/unit/test_model.py including a Hypothesis property (150 random tables) and the 168-table golden count (watched failing on missing module)

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 10 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 64 passed in 2.43s |

**Issues and fixes**
- none

**Remaining limitations**
- Assumptions are the two listed; arbitrary per-cell attacker bounds are version 2

**Commit:** `190a6d8cc6fa2738c29631968a522f836aaa5e46`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F4 — Exact checker (2026-12-11)

**Objective:** Verify bounds and example tables without trusting the solver.

**Design decisions**
- Duplicates the equation building on purpose so a model bug cannot certify itself
- A certificate claim must equal the bound its multipliers prove
- Import rule enforced by an AST test

**Mathematics:** General certificate x_i <= y.b + sum max(r_j l_j, r_j u_j), r = e_i - A'y; lower bound uses min

**Files created** (5): `backend/cellguard/domain/proof.py`, `backend/cellguard/verify/__init__.py`, `backend/cellguard/verify/checker.py`, `backend/tests/unit/test_checker.py`, `docs/features/F04_EXACT_CHECKER.md`

**Files modified** (0): none

**Unit tests added:** tests/unit/test_checker.py: hand certificates, six tampered certificates, witness rejections, import rule (watched failing on missing module)

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 13 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 76 passed in 2.36s |

**Issues and fixes**
- none

**Remaining limitations**
- none

**Commit:** `3076126d970d0a8f10805f07b33bf5fa65d7bcb2`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F5 — LP bounds, witnesses and certificates (2026-12-11)

**Objective:** Compute L and U for every hidden cell with a certificate and a witness each.

**Design decisions**
- One HiGHS model re-used across cells; only the objective changes
- The checker decides verification, not the solver status
- Optional monotonic deadline

**Mathematics:** Two LPs per hidden cell; total unimodularity gives integral optima; duals form the certificate

**Files created** (4): `backend/cellguard/solve/__init__.py`, `backend/cellguard/solve/bounds.py`, `backend/tests/properties/test_bounds.py`, `docs/features/F05_BOUNDS_CERTIFICATES.md`

**Files modified** (0): none

**Unit tests added:** golden intervals, 2x2 block [3,7], zero line, single cell, infeasible, expired budget, injected solver failure, useless duals

**Integration tests added:** Hypothesis: 250 random tables against brute force with caps and lower limits; monotonicity and transposition on 80 more

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 15 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 85 passed in 3.83s |

**Issues and fixes**
- First version of the wrong-duals test expected R1C1 to be unverified; for that cell y = 0 is a valid proof, so the test was corrected to target R1C3

**Remaining limitations**
- none

**Commit:** `0572a93e34d351fdf450b74fe5786563d160cc6a`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F6 — Classification and explanation (2026-12-11)

**Objective:** Turn proven bounds into statuses and readable arithmetic.

**Design decisions**
- Normalisation shifts multipliers within a connected block, which preserves A'y and y.b
- audit() is the single entry point used by API, repair and export

**Mathematics:** Exact / narrow / no disclosure / unverified classification

**Files created** (6): `backend/cellguard/audit.py`, `backend/cellguard/classify/__init__.py`, `backend/cellguard/classify/explain.py`, `backend/cellguard/classify/status.py`, `backend/tests/unit/test_classify.py`, `docs/features/F06_CLASSIFICATION_EXPLANATION.md`

**Files modified** (0): none

**Unit tests added:** status boundaries, hand certificate arithmetic, shift normalisation, 100-table property that every explanation comes from a valid certificate

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 19 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 96 passed in 4.39s |

**Issues and fixes**
- none

**Remaining limitations**
- none

**Commit:** `ad2b70bc38b9497fb20c108cf691ab0411ebc3f5`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F7 — Graph, bridges and cycles (2026-12-11)

**Objective:** Explain disclosures structurally and give the graph view its data.

**Design decisions**
- Iterative Tarjan, so large tables cannot overflow the stack
- Bridge cells use the cut certificate, verified by the checker before use

**Mathematics:** Bipartite hidden-cell graph; directed residual cycles for zeros and caps

**Files created** (4): `backend/cellguard/graph/__init__.py`, `backend/cellguard/graph/analysis.py`, `backend/tests/unit/test_graph.py`, `docs/features/F07_GRAPH.md`

**Files modified** (1): `ackend/cellguard/audit.py`

**Unit tests added:** bridge cases, 10,000-edge path, NetworkX agreement on 300 graphs, residual-cycle property on 200 tables, R1C3 arithmetic

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 21 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 102 passed in 6.29s |

**Issues and fixes**
- none

**Remaining limitations**
- none

**Commit:** `a680ea31ce76ab25203b066e0367da4c108b37e6`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F8 — Repair engine (2026-12-11)

**Objective:** Widen exposed intervals by hiding more cells, with verified results.

**Design decisions**
- Successive cheapest augmenting loops from the best witness, then pruning
- Unprotectable check first
- Sensitive set excludes added complementary cells (change to F3 behaviour, with its test updated)

**Mathematics:** A cell widens iff a residual loop exists; hiding more cells never narrows an interval

**Files created** (4): `backend/cellguard/repair/__init__.py`, `backend/cellguard/repair/search.py`, `backend/tests/unit/test_repair.py`, `docs/features/F08_REPAIR.md`

**Files modified** (3): `ackend/cellguard/model/system.py`, `backend/cellguard/solve/bounds.py`, `backend/tests/unit/test_model.py`

**Unit tests added:** tests/unit/test_repair.py: golden repair, rejection, three-cell loop, unprotectable, expired budget, 150-table property

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 23 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 111 passed in 8.26s |

**Issues and fixes**
- The F3 equivalence test compared the sensitive set too; it now compares the equations and bounds, because protective cells are no longer sensitive

**Remaining limitations**
- Heuristic; no optimality

**Commit:** `d558353d7a0b17156864c425ef657d07e12a7f5b`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F9 — Exports (2026-12-11)

**Objective:** Let the user take results away and re-check them offline.

**Design decisions**
- All exports start from the published view, which removes hidden values
- Identical example tables are stored once
- Equation building cached (immutable inputs) because verification calls it per cell

**Mathematics:** none

**Files created** (5): `backend/cellguard/io/exports.py`, `backend/cellguard/io/serial.py`, `backend/cellguard/verify/bundle.py`, `backend/tests/unit/test_exports.py`, `docs/features/F09_EXPORTS.md`

**Files modified** (2): `ackend/cellguard/model/system.py`, `backend/cellguard/verify/checker.py`

**Unit tests added:** tests/unit/test_exports.py: no hidden values, formula escaping, HTML escaping, bundle round-trip, eight rejected bundles

**Integration tests added:** none

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 26 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 117 passed in 7.40s |

**Issues and fixes**
- none

**Remaining limitations**
- No XLSX or PDF output; the HTML report prints to PDF from the browser

**Commit:** `b752b9307400f9bc72d96003c4436d94b20001ca`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F10 — REST API (2026-12-11)

**Objective:** Expose the engine to the web interface safely.

**Design decisions**
- spawn-based solver process, killed on timeout or disconnect
- Raw-body CSV upload; python-multipart removed
- NDJSON streaming
- Server recomputes the audit for every export

**Mathematics:** none

**Files created** (11): `backend/cellguard/__main__.py`, `backend/cellguard/api/__init__.py`, `backend/cellguard/api/app.py`, `backend/cellguard/api/jobs.py`, `backend/cellguard/api/schemas.py`, `backend/cellguard/api/worker.py`, `backend/tests/integration/test_api.py`, `docs/API.md`, `docs/features/F10_API.md`, `samples/clinic_visits.csv`, `samples/lone_cell.csv`

**Files modified** (2): `ackend/pyproject.toml`, `docs/DECISIONS.md`

**Unit tests added:** none

**Integration tests added:** tests/integration/test_api.py: full workflow with the real solver process, bad input, limits, timeout, cancellation, logging, headers

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 32 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 127 passed in 23.55s |

**Issues and fixes**
- On Windows, Connection.poll raises BrokenPipeError when the child exits; four tests failed until handled
- Silenced one Starlette test-client deprecation notice

**Remaining limitations**
- No rate limiting beyond the concurrent-job limit

**Commit:** `cffca9d78b90e422f5791ab2f91c8a36bb5791b1`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## F11 — Web interface (2026-12-11)

**Objective:** Make the whole audit workflow usable in a browser.

**Design decisions**
- Cells stay as text until checked so blanks cannot become zero
- A run is finished only when the server says so
- Hatched suppressed cells; text and icon for every status

**Mathematics:** none

**Files created** (36): `docs/features/F11_WEB_INTERFACE.md`, `e2e/package-lock.json`, `e2e/package.json`, `e2e/playwright.config.ts`, `e2e/workflow.spec.ts`, `frontend/eslint.config.js`, `frontend/index.html`, `frontend/package-lock.json`, `frontend/package.json`, `frontend/public/favicon.svg`, `frontend/src/App.test.tsx`, `frontend/src/App.tsx`, `frontend/src/components/AuditTable.tsx`, `frontend/src/components/CellDetail.tsx`, `frontend/src/components/DataGrid.tsx`, `frontend/src/components/ExportPanel.tsx`, `frontend/src/components/GraphView.tsx`, `frontend/src/components/RepairPanel.tsx`, `frontend/src/lib/api.ts`, `frontend/src/lib/draft.test.ts`, `frontend/src/lib/draft.ts`, `frontend/src/lib/names.ts`, `frontend/src/lib/storage.ts`, `frontend/src/lib/types.ts`, `frontend/src/lib/useAudit.ts`, `frontend/src/main.tsx`, `frontend/src/pages/Configure.tsx`, `frontend/src/pages/Create.tsx`, `frontend/src/pages/Home.tsx`, `frontend/src/pages/Prepare.tsx`, `frontend/src/pages/Results.tsx`, `frontend/src/styles.css`, `frontend/src/test/recorded.json`, `frontend/src/test/server.ts`, `frontend/tsconfig.json`, `frontend/vite.config.ts`

**Files modified** (2): `github/workflows/ci.yml`, `docs/DECISIONS.md`

**Unit tests added:** 23 Vitest tests (draft logic, screens), written and run red before the components existed

**Integration tests added:** 3 Playwright tests against the real server: full workflow, keyboard entry, bad upload

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 32 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 127 passed in 22.87s |
| `npm run -s lint` (frontend) | 0 | no output |
| `npm run -s typecheck` (frontend) | 0 | no output |
| `npm test` (frontend) | 0 | Tests  23 passed (23) |
| `npm run -s build` (frontend) | 0 | ✓ built in 214ms |
| `npx playwright test` (e2e) | 0 | 3 passed (16.9s) |

**Issues and fixes**
- Graph scrolled sideways in narrow windows; the SVG now scales
- One oversized shell command was refused by the tool and files were written individually

**Remaining limitations**
- Not tested with a screen reader, Firefox or Safari
- The grid is plain inputs without arrow-key navigation

**Commit:** `2659eaae755b93a303597fcd8a44181e5ff834ed`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## Hardening fixes after F11

Found in review, each reproduced by a test before the fix.

- A request without `Content-Length` skipped the upload cap. Now counted as it arrives.
- A bundle multiplier such as `1e1000000000` hung verification. Only small plain fractions are read.
- Verification ran inside the web process. It now uses the time-limited solver process.
- Leaving Results lost Undo and the "before" values after a repair. Both now live in the draft.
- Added a live-server test that disconnecting stops the solver process.

Verification: 134 backend tests, 24 frontend tests, 3 browser tests passed.

## F12 — Docker, deployment and documentation (2026-12-11)

**Objective:** Make the project installable, deployable and understandable.

**Design decisions**
- One container serving API and web app
- Demo limits set by environment variables

**Mathematics:** none

**Files created** (18): `.dockerignore`, `Dockerfile`, `THIRD_PARTY_LICENSES.md`, `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_ROADMAP.md`, `docs/INSTALLATION.md`, `docs/MATHEMATICAL_FOUNDATIONS.md`, `docs/PROJECT_SCOPE.md`, `docs/REFERENCES.md`, `docs/TESTING.md`, `docs/features/F12_RELEASE.md`, `docs/images/home.png`, `docs/images/results.png`, `render.yaml`, `scripts/benchmark.py`, `scripts/crosscheck.py`, `scripts/licences.py`, `scripts/smoke.sh`

**Files modified** (4): `github/workflows/ci.yml`, `README.md`, `docs/DECISIONS.md`, `docs/KNOWN_LIMITATIONS.md`

**Unit tests added:** existing suites

**Integration tests added:** scripts/smoke.sh passed against a local server; scripts/crosscheck.py 3000 tables (9,925 cells) matched enumeration; Docker build is verified by the CI docker job

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 32 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 134 passed in 26.15s |
| `npm run -s lint` (frontend) | 0 | no output |
| `npm run -s typecheck` (frontend) | 0 | no output |
| `npm test` (frontend) | 0 | Tests  24 passed (24) |
| `npm run -s build` (frontend) | 0 | ✓ built in 213ms |
| `npx playwright test` (e2e) | 0 | 3 passed (18.2s) |

**Issues and fixes**
- Docker Desktop was not running locally, so the image is built only in CI

**Remaining limitations**
- Public demo not deployed: needs a Render account
- No project licence chosen

**Commit:** `d0e9d8e6408a158569b534ec3fd5e28ee11a043a`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.

## Handover, 2026-12-11

- **Last completed feature:** F12 (container, deployment config, documentation). F0–F12 are done.
- **Current feature:** none.
- **Last verified suite:** 134 backend, 24 frontend and 3 browser tests locally; GitHub Actions run
  on commit `51a0a51` passed backend (Ubuntu, Windows), frontend, browser and docker jobs.
- **Current commit:** the one adding this entry, on top of `51a0a51`.
- **Unfinished:** public demo not deployed (needs a Render account); no project licence chosen; not
  tested with screen readers, Firefox or Safari.
- **Exact next action:** create a Render account, deploy from `render.yaml`, run
  `bash scripts/smoke.sh https://your-address`, then add the address to the README.

## Licence added, 2026-12-11

The owner chose MIT. This closes the "no project licence" item in the handover above.

## F13 — Visual design (2026-12-11)

**Objective:** A professional, legible look without changing any feature.

**Design decisions**
- White sheets on a tinted desk with a faint cell grid
- Petrol header and home band; one signature element, the leaked hatched table
- Self-hosted fonts

**Mathematics:** none

**Files created** (2): `docs/features/F13_VISUAL_DESIGN.md`, `e2e/design.spec.ts`

**Files modified** (11): `HIRD_PARTY_LICENSES.md`, `docs/DECISIONS.md`, `docs/KNOWN_LIMITATIONS.md`, `docs/images/home.png`, `docs/images/results.png`, `frontend/package-lock.json`, `frontend/package.json`, `frontend/src/App.tsx`, `frontend/src/components/AuditTable.tsx`, `frontend/src/main.tsx`, `frontend/src/styles.css`

**Unit tests added:** existing suites unchanged

**Integration tests added:** e2e/design.spec.ts: every screen and the error, expanded and repaired states at 1280 and 375 px; written first and seen to fail on the old design

**Verification**

| Command | Exit | Result |
|---|--:|---|
| `python -m ruff check .` (backend) | 0 | All checks passed! |
| `python -m mypy` (backend) | 0 | Success: no issues found in 32 source files |
| `python -m pytest -p no:cacheprovider` (backend) | 0 | 134 passed in 28.04s |
| `npm run -s lint` (frontend) | 0 | no output |
| `npm run -s typecheck` (frontend) | 0 | no output |
| `npm test` (frontend) | 0 | Tests  24 passed (24) |
| `npm run -s build` (frontend) | 0 | ✓ built in 334ms |
| `npx playwright test` (e2e) | 0 | 7 passed (35.7s) |

**Issues and fixes**
- The 4x4 result table did not fit a phone
- Result cells had noisy white chips on hatching
- The divider above the action buttons stopped short

**Remaining limitations**
- Not checked in Firefox, Safari or with a screen reader

**Commit:** `c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6`

**Push verified:** `git ls-remote origin refs/heads/main` returned the same hash.
