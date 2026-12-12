# CellGuard Interview Preparation Guide

Prepare to explain, question and defend CellGuard. Every claim about the code links to the file it
comes from.

Related: [User manual](USER_MANUAL.md) · [Practice website](interview-prep/index.html) ·
[Known limitations](KNOWN_LIMITATIONS.md)

**How to use this guide.** Learn sections 1 and 2 until you can say them without reading. Work
through the mathematics in section 10 with a pen. Then practise the question bank in section 11 on
the practice website, where answers stay hidden until you ask.

**Status words used here.**

| Word | Meaning |
|---|---|
| Verified | Implemented, and checked by a test or a run recorded in this repository. |
| Not independently verified | Implemented, but no test or measurement backs the specific claim. |
| Proposed | Not built. An idea you may discuss as future work, never as done. |

> **Honesty first.** Expect to be asked how you built it. Say plainly what tools and assistants you
> used, claim only what you can explain, and learn the code paths before the interview.

## 1. The 60-second introduction

> "CellGuard checks published tables of counts for disclosure. Organisations hide small counts, but
> they still print row and column totals, so a hidden number can often be calculated back. CellGuard
> treats every hidden cell as an unknown and every total as an equation. It finds the smallest and
> largest value each unknown can take, using linear programming, and then proves each answer with
> exact arithmetic, so it does not have to trust the solver. It shows which cells are exposed,
> explains why in simple arithmetic, and suggests what else to hide. The backend is Python with
> FastAPI and the HiGHS solver, and the front end is React with TypeScript. I chose it because the
> mathematics does the real work and the results can be checked."

For "my contribution", add one truthful sentence about what you did: the problem and scope you set,
the decisions you made, what you verified, and the tools you used.

## 2. The two-minute explanation

> "Take a table where a count of 3 is replaced by S. The publisher thinks it is safe because its row
> and column have other blanks. In our sample table it is not: adding two rows and subtracting two
> columns leaves only that cell, and it equals (17 + 14) − (13 + 15) = 3.
>
> CellGuard models this as a linear system, Ax = b, with limits on each unknown. For every hidden
> cell it minimises and maximises that unknown. Normally counts would need integer programming, but
> a two-way table gives a totally unimodular matrix, so the linear program already returns integer
> answers.
>
> The solver works in floating point, so I treat it only as a proposer. Its dual values become
> rational multipliers for the equations, which prove the value cannot go further. Its solution
> becomes an integer example table, which shows the value can go that far. A separate checker
> verifies both with exact fractions. If either fails, the cell is reported as unverified.
>
> Hidden cells also form a graph between rows and columns. I use Tarjan's algorithm to find bridges
> and a shortest-path search to suggest extra cells to hide, then re-run the audit to confirm the
> effect. The repair is a heuristic, and I say so.
>
> It is tested against brute-force enumeration on thousands of small tables. Its main limits are
> that it handles only two-way tables and cannot account for outside knowledge."

## 3. Architecture

```mermaid
flowchart TB
  U[User's browser<br/>React + TypeScript] -->|JSON / CSV over HTTP| A[FastAPI app<br/>limits, validation, headers]
  A -->|spawn + pipe| W[Solver process]
  W --> M[Model<br/>Ax = b, limits]
  M --> S[HiGHS solver]
  S -->|primal + dual| C[Exact checker]
  C --> R[Classify, explain,<br/>graph, repair, export]
  R -->|events| A
  A -->|NDJSON stream / file| U
  U -.opt-in history.-> L[(Browser local storage)]
  A --- F[(samples/ and built front end<br/>read only)]
```

### 3.1 Every box

| Box | What it is | Responsibility | Source |
|---|---|---|---|
| Browser | React single-page app | Holds the draft, edits tables, shows results. No server session. | [`App`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/App.tsx#L14) |
| FastAPI app | HTTP layer | Body-size cap, strict validation, security headers, static files, job limit. | [`create_app`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84) |
| Solver process | One process per job | Isolates CPU work so it can be killed. | [`stream`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py#L30) |
| Model | Pure function | Table + assumptions → variables, equations, limits. | [`build_system`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L37) |
| HiGHS | Third-party LP solver | Proposes each minimum and maximum. | [`_Model`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L50) |
| Checker | Exact arithmetic only | Accepts or rejects every certificate and witness. | [`check_certificate`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L81) |
| Classify, explain, graph, repair, export | Domain logic | Status, readable arithmetic, bridges and loops, suggestions, files. | [`audit`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/audit.py#L42) |
| Local storage | Browser only | Optional list of recent audits, off by default. | [`remember`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/storage.ts#L28) |

### 3.2 Every arrow

1. **Browser → app:** CSV as a raw body, or JSON holding the whole table and settings.
2. **App → process:** the validated payload is passed to a newly spawned process.
3. **Model → HiGHS:** one column per hidden cell, one equality row per line.
4. **HiGHS → checker:** floating-point solution and duals, converted to integers and fractions.
5. **Checker → logic:** only accepted bounds; a rejected side becomes "missing".
6. **Process → app → browser:** events through a pipe, written out as one JSON object per line.
7. **Browser → local storage:** only after the user opts in.

### 3.3 One audit, step by step

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as FastAPI
  participant W as Solver process
  B->>A: POST /api/validate
  A-->>B: issues (or none)
  B->>A: POST /api/audit
  A->>W: spawn(job, payload, budget)
  W-->>A: start (hidden cells)
  loop each hidden cell
    W->>W: min and max, certificate, witness, check
    W-->>A: finding
    A-->>B: one NDJSON line
  end
  W-->>A: done (complete?)
  A-->>B: done
  Note over B,A: Cancel aborts the request and the process is killed
```

### 3.4 APIs, storage, dependencies, deployment, security

| Area | Summary |
|---|---|
| API | Nine routes under `/api`, listed in [API.md](API.md). Errors are `{"issues": [{row, col, message}]}`. |
| Storage | None on the server. Optional browser local storage. |
| Runtime dependencies | highspy, numpy (needed by highspy), FastAPI, Uvicorn, Pydantic; React and two bundled fonts. |
| Deployment | Docker image built and smoke-tested in CI. Render blueprint written, **not deployed**. |
| Security | Size caps on received bytes, strict types, CSP and related headers, no table logging, formula and HTML escaping. No authentication or rate limiting. |

## 4. Folder and file structure

| Folder | Contents |
|---|---|
| `backend/cellguard/` | The application package, layered from data types to API. |
| `backend/tests/` | Unit, property and integration tests, plus the brute-force oracle. |
| `frontend/src/` | React pages, components and browser-side helpers. |
| `e2e/` | Playwright tests against the real running server. |
| `samples/` | CSV template and three sample tables. |
| `scripts/` | Cross-check, benchmark, smoke test, licence listing. |
| `docs/` | Specification, decisions, logs, manual and this guide. |

### 4.1 Backend files

| File | What it does and why it exists | Called by | Calls |
|---|---|---|---|
| [`table.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/domain/table.py) | `Table`, `Issue` and size limits: shared types with no I/O. | Everything | Nothing |
| [`config.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/domain/config.py) | `Config`: the attacker model and protection requirement. | API, model, checker | Nothing |
| [`proof.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/domain/proof.py) | `Certificate`: the proof object. | Solver, checker | Nothing |
| [`csv_parser.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/csv_parser.py) | Strict CSV to `Table`. | `/api/parse` | domain |
| [`table_checks.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/validation/table_checks.py) | Structure and totals checks for any input path. | API, jobs | domain |
| [`system.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py) | Builds `Ax = b` and limits; small-count rule; config checks. | Solver, graph, repair, explain | domain |
| [`bounds.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py) | HiGHS calls; turns results into verified bounds. | `audit`, repair, validate | model, checker |
| [`checker.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py) | Exact verification, independent of the model code. | Solver, audit, bundle | domain only |
| [`bundle.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/bundle.py) | Re-checks a downloaded proof bundle. | `/api/verify` | checker |
| [`status.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/status.py) | The four statuses. | `audit` | Nothing |
| [`explain.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/explain.py) | Simplifies multipliers and writes the arithmetic. | `audit` | model |
| [`analysis.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py) | Bridges, movement loops, cut certificates. | `audit`, repair | domain |
| [`audit.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/audit.py) | Joins bounds, proofs, status, explanation and graph into one report per cell. | Jobs | all of the above |
| [`search.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py) | Heuristic complementary suppression. | Jobs | solver, model |
| [`exports.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/exports.py) | Protected CSV, findings CSV, HTML report, proof bundle. | Jobs | serial |
| [`serial.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/serial.py) | Dictionary forms shared by API and exports; witness deduplication. | Jobs, exports | domain |
| [`app.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py) | Routes, limits, headers, static files. | Uvicorn | worker, parser, validation |
| [`schemas.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/schemas.py) | Strict request models. | app, jobs | domain |
| [`jobs.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/jobs.py) | What runs inside the solver process. | worker | audit, repair, exports |
| [`worker.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py) | Spawns, streams, times out and kills that process. | app | jobs |

### 4.2 Front-end files

| File | Role |
|---|---|
| [`App.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/App.tsx) | Holds the draft and switches between the five views. |
| [`Home.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Home.tsx) | New audit, samples, recent audits. |
| [`Create.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Create.tsx) | Name, description, mode. |
| [`Prepare.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Prepare.tsx) | Table editor, CSV upload, validation. |
| [`Configure.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Configure.tsx) | Sensitive cells and attacker assumptions. |
| [`Results.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Results.tsx) | Runs the audit; tabs; repair state. |
| [`DataGrid.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/DataGrid.tsx) | Editable grid. |
| [`AuditTable.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/AuditTable.tsx) | Result grid with statuses. |
| [`CellDetail.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/CellDetail.tsx) | Proof, equations, example tables. |
| [`GraphView.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/GraphView.tsx) | SVG bipartite graph. |
| [`RepairPanel.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/RepairPanel.tsx) | Suggest, accept, reject, undo. |
| [`ExportPanel.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/ExportPanel.tsx) | Downloads and bundle verification. |
| [`draft.ts`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/draft.ts) | The draft type and its conversion to a request. |
| [`api.ts`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/api.ts) | All HTTP calls, including the stream reader. |
| [`useAudit.ts`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/useAudit.ts) | Audit run state: running, done, incomplete, cancelled, error. |
| [`storage.ts`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/storage.ts) | Opt-in history. |

## 5. Code walkthrough

Read these six pieces closely. Most code questions come back to them.

### 5.1 Building the system

[`build_system`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L37)

- **Input:** a `Table` and a `Config`. **Output:** a `System` of cells, lines, limits and the
  sensitive set.
- **Processing:** hidden cells are blanks plus marked cells. Each line with hidden cells gets
  `total − published` as its right-hand side.
- **Design decision:** equations are stored as lists of member indices, a sparse form of `A`.

```python
for r, c in cells:
    lo, hi = 0, min(residual["row", r], residual["col", c])
    if (r, c) in config.primary:
        if config.primary_at_least_one:
            lo = 1
        if config.primary_at_most_threshold:
            hi = min(hi, config.threshold)
```

### 5.2 Accepting a bound

[`_side`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L91)

- **Input:** the HiGHS model, a cell index and a direction. **Output:** a `Side` (certificate and
  witness) or `None`.
- **Error handling:** not optimal, out of time, or failing either check all give `None`, which ends
  as "unverified".

```python
certificate = Certificate(cell, sense, witness[cell], multipliers)
if (check_certificate(table, config, certificate)
        or check_witness(table, config, cell, certificate.bound, witness)):
    return None
return Side(certificate, witness)
```

### 5.3 The checker

[`certified_bound`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L57)

- Rebuilds the equations from the published figures, computes `y·b`, the residual
  `r = e_i − Aᵀy`, adds the worst case of `r·x` over the limits, and rounds inwards.
- Depends only on the standard library and the domain types, which a test enforces.

```python
pick = max if sense == "upper" else min
for member, r in residual.items():
    low, high = bounds[member]
    value += pick(r * low, r * high)
return math.floor(value) if sense == "upper" else math.ceil(value)
```

### 5.4 Bridges

[`find_bridges`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L22) is Tarjan's algorithm with an explicit stack.
[`bridge_multipliers`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L94) turns a bridge into a ±1 certificate.

### 5.5 Repair

[`suggest`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L113)

1. Find exposed sensitive cells.
2. Hide everything still allowed; cells that are still narrow are **unprotectable**.
3. For each remaining cell, find the cheapest loop and hide its published cells; repeat until wide
   enough.
4. Remove additions that are not needed, then solve once more to report the "after" ranges.

### 5.6 Running and cancelling work

[`stream`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py#L30) spawns a process, polls a pipe without blocking the
event loop, enforces the deadline, and in `finally` kills the process. The browser side is
[`useAudit`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/useAudit.ts#L11).

## 6. Technology choices

| Technology | What and where | Why here | Alternatives | Trade-off |
|---|---|---|---|---|
| Python 3.12 | Backend language | Good solver bindings, `Fraction` in the standard library | Java, C++, Rust | Slower loops; fine at these sizes |
| HiGHS (highspy) | LP solver | Open source, fast, exposes duals | OR-Tools, GLPK, CBC, SciPy | Floating point, hence the checker |
| `fractions.Fraction` | Checker | Exact rationals without dependencies | decimal, integers with a common scale, gmpy2 | Slower than floats |
| FastAPI + Pydantic | HTTP and validation | Typed models, streaming | Flask, Django, Express | A framework to learn; async pitfalls |
| Uvicorn | ASGI server | Standard for FastAPI | Gunicorn with workers, Hypercorn | Single process by default |
| `multiprocessing` (spawn) | Job isolation | Killable, same on Windows and Linux | Threads, task queue such as Celery | Start-up cost per job |
| NDJSON streaming | Progress | Plain HTTP, simple parsing | WebSocket, Server-Sent Events, polling | One-way only |
| React 19 + TypeScript | UI | Component model, types catch mistakes | Vue, Svelte, plain JS | Build step, bundle size |
| Vite | Build and dev server | Fast, small configuration | Webpack, Parcel | Another tool to maintain |
| pytest + Hypothesis | Backend tests | Generated cases find what examples miss | unittest | Failures need shrinking to read |
| Vitest, Testing Library | UI tests | Tests behaviour through the DOM | Jest | Simulated DOM is not a browser |
| Playwright | Browser tests | Real browser, real server | Selenium, Cypress | Slower; only Chromium is run here |
| Docker | Packaging | Same environment everywhere | Buildpacks, virtual machine | Image size; not run on the author's machine |
| GitHub Actions | CI | Built into the repository host | GitLab CI, Jenkins | Tied to GitHub |

## 7. Testing and debugging

```mermaid
flowchart TB
  E[7 browser tests<br/>real server and solver] --> I[API integration tests]
  I --> P[Property tests vs brute force]
  P --> N[Unit tests]
```

| Level | Where | What it proves |
|---|---|---|
| Unit | [`test_checker.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/unit/test_checker.py) and siblings | Each module's rules, including rejection of altered certificates |
| Property | [`test_bounds.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py) | Bounds equal enumeration and are proven; monotonicity; symmetry |
| Integration | [`test_api.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/integration/test_api.py) | Real app: upload to re-verify, limits, cancel, no logging |
| UI | [`App.test.tsx`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/App.test.tsx) | Screens, with recorded real responses replacing the network |
| End to end | [`workflow.spec.ts`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/e2e/workflow.spec.ts), [`design.spec.ts`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/e2e/design.spec.ts) | Full journeys; legibility, contrast and no outside requests |
| Cross-check | [`crosscheck.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/scripts/crosscheck.py) | 3,000 random tables against the oracle |

**Results of the last run (2026-12-12, one Windows laptop):**

| Check | Result |
|---|---|
| Backend tests | 134 passed |
| Backend coverage (line and branch) | 90% |
| ruff and mypy (strict) | No issues |
| Front-end tests | 24 passed |
| Lint, type check, production build | Passed |
| Browser tests | 7 passed |
| Documentation and practice-site tests | 16 passed |
| Cross-check | 3,000 tables, 9,925 hidden cells, no mismatch |

**Fixtures:** the 4×4 golden intervals and random-table generators are in
[`fixtures_tables.py`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/fixtures_tables.py). **Mocking:** only to create failures (a solver that returns
nothing or useless duals) and to replace the network in UI tests.

**Debugging method used here:** reproduce as a failing test, find the cause, fix, keep the test.

### 7.1 Real defects and fixes

These are recorded in [IMPLEMENTATION_LOG.md](IMPLEMENTATION_LOG.md). Study them; they make good
answers to "tell me about a bug".

| Symptom | Cause | Fix |
|---|---|---|
| Uploads without a `Content-Length` header passed the size cap | The check trusted the header | Count received bytes in ASGI middleware |
| A crafted bundle multiplier `1e1000000000` hung verification | `Fraction` accepts exponents | Strict pattern first; verify in the killable process |
| Verification ran inside the web process | Missed job isolation | Moved to the solver process |
| Undo history vanished after leaving Results | State lived in an unmounted component | Moved history into the draft |
| Tests failed only on Windows when a job ended | `Connection.poll` raises `BrokenPipeError` | Treat it as end of stream |
| The graph scrolled sideways | Fixed-size SVG | Scale with a `viewBox` |

## 8. Deployment and Git

### 8.1 Repository and history

One `main` branch, linear history, one commit per feature (F0 to F13) with `feat`, `fix`, `build`,
`docs`, `style` or `chore` prefixes, each followed by a commit recording verification. See
[FEATURE_STATUS.md](FEATURE_STATUS.md) for the commit of each feature. No force-push, no branches
besides `main`.

### 8.2 CI

[`ci.yml`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/.github/workflows/ci.yml)

```mermaid
flowchart LR
  P[push / pull request] --> B[backend<br/>ubuntu + windows]
  P --> F[frontend]
  B --> R[browser tests]
  F --> R
  B --> D[docker build + smoke test]
  F --> D
```

There is continuous integration but **no continuous deployment**.

### 8.3 Build and hosting

| Item | Detail |
|---|---|
| Front-end build | `npm ci && npm run build` produces `frontend/dist` |
| Container | [`Dockerfile`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/Dockerfile), two stages, non-root user, health check |
| Hosting | [`render.yaml`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/render.yaml) prepared, not applied |
| Health check | `GET /api/health` returns status, version and limits |
| Environment | `PORT`, `CELLGUARD_HOST`, `_MAX_SIDE`, `_TIME_BUDGET`, `_MAX_JOBS`, `_DEMO`, `_SAMPLES`, `_STATIC`; no secrets |

### 8.4 Common deployment failures

| Failure | Sign | Fix |
|---|---|---|
| Bound to 127.0.0.1 in a container | Health check times out | `CELLGUARD_HOST=0.0.0.0` |
| Platform assigns another port | Connection refused | Respect `PORT` |
| Front end not built | `/` returns not found while `/api/health` works | Build before start |
| Too little memory | Jobs fail or restarts | Lower `MAX_JOBS` and `MAX_SIDE` |
| Free-tier sleep | Slow first request | Accept it, or use a paid plan |

## 9. Limitations, trade-offs and future work

### 9.1 Actual limitations

- Two-way count tables with all totals only.
- No allowance for other releases or outside knowledge; not differential privacy.
- Repair is heuristic; for published tables it cannot withdraw figures.
- No authentication or rate limiting; not deployed.
- No URL routing: refresh or Back loses work.
- Chromium only in automated tests; no screen-reader test.

### 9.2 Prepared answers

**What would you improve?** "Linked and overlapping releases, because that is where the current
answer can mislead. Then rounded totals, which real publications often have." *(Proposed.)*

**What was the hardest problem?** "Making a floating-point solver's answer trustworthy: exact
certificates and witnesses, checked by separate code, and getting dual signs right for upper bounds."

**What trade-offs did you make?** "Two-way tables only, which buys exact integer results from an LP.
A process per job, which buys safe cancellation at some start-up cost. A greedy repair, which buys
speed and simplicity and gives up optimality."

**What happens with 10× more users?** "With two concurrent jobs, most would be told the server is
busy. I would add a job queue and more stateless instances, and measure memory per job first."

**What if a dependency fails?** "If HiGHS returns nothing, cells become unverified. If a job
crashes, the user sees that the calculation failed and the web server stays up. If the server is
down, the page says it cannot be reached."

**What would you change if rebuilding?** "Consider a network-flow method instead of an LP, so
everything is integer from the start. Add URL routes. Design the job queue from the beginning."
*(Proposed.)*

## 10. The mathematics

One table is used throughout, the reference sample:

| | C1 | C2 | C3 | C4 | Total |
|---|--:|--:|--:|--:|--:|
| R1 | $a$ | $b$ | $c$ | 12 | 29 |
| R2 | $d$ | $e$ | 11 | 14 | 39 |
| R3 | 15 | 13 | $f$ | $g$ | 39 |
| R4 | 10 | 16 | $h$ | $k$ | 40 |
| Total | 38 | 44 | 27 | 38 | 147 |

The nine unknowns satisfy:

$$\begin{aligned}
R1&: a+b+c = 17 & C1&: a+d = 13\\
R2&: d+e = 14 & C2&: b+e = 15\\
R3&: f+g = 11 & C3&: c+f+h = 16\\
R4&: h+k = 14 & C4&: g+k = 12
\end{aligned}$$

### 10.1 Linear systems and matrix form

**Simple explanation.** Every published total tells you what the blanks in that line add up to.

**Formal definition.** A system $Ax=b$ with $A \in \{0,1\}^{m\times n}$: $n$ hidden cells, $m$
lines that contain at least one of them. $A_{ij}=1$ if cell $j$ lies on line $i$.

**Formula.** $Ax=b,\qquad l \le x \le u,\qquad x \in \mathbb{Z}^n$

**Worked example.** Here $n=9$, $m=8$. The column of $A$ for $c$ has ones in rows $R1$ and $C3$ and
zeros elsewhere. Every column has exactly two ones.

**In CellGuard.** Margins become constraints in `build_system`, stored sparsely: each `Line` keeps
its right-hand side and the indices of its members.

**Code.** [`build_system`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L37)

**Likely questions.** Why is the matrix sparse? Why do margins create constraints?

**Spoken answer.** "Each cell sits in one row and one column, so each column of A has exactly two
ones. For a 50 by 50 table that is at most 5,000 non-zeros in a 100 by 2,500 matrix, so I store only
the member lists."

**Common mistakes.** Writing equations for lines with no hidden cells; forgetting to subtract the
published cells from the total; thinking the grand total adds a new independent equation.

### 10.2 Rank, dependence and the null space

**Simple explanation.** Some equations repeat information, and some changes to the blanks are
invisible in the totals.

**Formal definition.** The rank of $A$ is the number of linearly independent rows. The null space is
$\lbrace d : Ad = 0\rbrace $. If $x$ solves $Ax=b$, so does $x+d$.

**Formula.** For the incidence matrix of a bipartite graph with $V$ used lines and $\kappa$
connected blocks, $\operatorname{rank}A = V-\kappa$, so $\dim \operatorname{null}(A) = n - V + \kappa$.

**Worked example.** Row equations add to $17+14+11+14=56$, and so do the column equations
$13+15+16+12=56$: one dependency. $\operatorname{rank}=8-1=7$, null dimension $9-7=2$. The two
directions are:

$$d_1:\ a{+}1,\ b{-}1,\ d{-}1,\ e{+}1 \qquad d_2:\ f{+}1,\ g{-}1,\ h{-}1,\ k{+}1$$

Neither touches $c$. So $c$ is the same in every solution: it is determined.

**In CellGuard.** The code does not compute a rank or a basis. The same fact appears as graph
structure: null-space directions are loops, and $c$ is a bridge.

**Code.** [`find_bridges`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L22)

**Likely questions.** How many solutions are there? What does a free variable mean here?

**Spoken answer.** "There are two degrees of freedom, one for each loop. The disclosed cell is in
neither, so every possible table gives it the same value."

**Common mistakes.** Saying "nine unknowns, eight equations, so one free variable": the equations
are not independent, so there are two. Forgetting that limits can remove freedom the null space
suggests.

### 10.3 Feasible solutions

**Simple explanation.** A feasible solution is one filling of the blanks that breaks no rule.

**Formal definition.** $P=\lbrace x : Ax=b,\ l\le x\le u\rbrace $; the integer points of $P$ are the possible
true tables.

**Formula.** A cell's interval is $\left[\min_{x\in P} x_i,\ \max_{x\in P} x_i\right]$.

**Worked example.** With $d_1$ moved by $s$ and $d_2$ by $t$ from the true table
$(a,b,c,d,e,f,g,h,k)=(8,6,3,5,9,7,4,6,8)$, every table is
$(8{+}s,\,6{-}s,\,3,\,5{-}s,\,9{+}s,\,7{+}t,\,4{-}t,\,6{-}t,\,8{+}t)$ with all entries non-negative:
$-8\le s\le 5$, $-7\le t\le 4$. So there are $14 \times 12 = 168$ possible tables, and $a$ ranges
over $0$ to $13$.

**In CellGuard.** The interval ends are proven; the tables that reach them are the witnesses. A
test checks the count of 168 by enumeration.

**Code.** [`enumerate_tables`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/oracle.py#L10)

**Likely questions.** Why not just list all solutions?

**Spoken answer.** "The number grows exponentially with the number of blanks. I only need the two
extremes of each cell, which optimisation gives directly. Listing everything is kept for tests."

**Common mistakes.** Presenting all 168 tables as equally likely: nothing says they are.

### 10.4 Linear programming

**Simple explanation.** Find the biggest or smallest value of one quantity while obeying all the
rules.

**Formal definition.** Optimise a linear objective over a region defined by linear equalities and
inequalities.

**Formula.** $\max\ \text{or}\ \min\ \ e_i^{\top}x \quad \text{subject to}\ Ax=b,\ \ l\le x\le u$

**Worked example.** $\max c$: from row R1, $c = 17-a-b$; from columns, $a = 13-d$ and $b = 15-e$; so
$c = 17-13-15+d+e = 3$ using $d+e=14$. Maximum and minimum are both 3.

**In CellGuard.** One HiGHS model. Columns have the limits, rows are equalities, the objective is
zero except $\pm1$ on the current cell. HiGHS minimises; for a maximum the cost is $-1$.

**Code.** [`_Model`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L50)

```python
self.highs.addCol(0.0, low, high, 0, [], [])          # one variable per hidden cell
self.highs.addRow(line.rhs, line.rhs, k, members, ones)  # equality: lower = upper
```

**Likely questions.** What is the objective? Where are the inequality constraints? How does the
solver behave?

**Spoken answer.** "The objective is just the one cell. The equalities are the totals and the only
inequalities are the limits on each cell. I use the simplex method, check the model status, and
treat anything other than optimal as no answer."

**Common mistakes.** Saying LP "finds the hidden values". It finds extremes. Also confusing
infeasible (no table fits) with unbounded (impossible here, since every cell has finite limits).

### 10.5 LP relaxation and integer programming

**Simple explanation.** Solving with fractions allowed is easier. Here it happens to give whole
numbers anyway.

**Formal definition.** The relaxation of an integer program drops $x\in\mathbb{Z}^n$. A matrix is
totally unimodular (TU) if every square submatrix has determinant $-1$, $0$ or $1$.

**Formula.** $A$ TU and $b,l,u$ integer $\Rightarrow$ every vertex of $P$ is integer $\Rightarrow
\min_{P}x_i = \min_{P\cap\mathbb{Z}^n}x_i$.

**Worked example.** The $2\times2$ loop block has $A$ with columns $(1,0,1,0)$, $(1,0,0,1)$,
$(0,1,1,0)$, $(0,1,0,1)$; rows 1 and 2 sum to rows 3 and 4, so the full determinant is $0$, and
every smaller square minor is $0$ or $\pm1$.

**In CellGuard.** No integer programming is used. Witnesses are still checked to be whole numbers.

**Code.** [MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md)

**Likely questions.** Why not ILP? When would this fail?

**Spoken answer.** "A two-way table is the incidence matrix of a bipartite graph, which is totally
unimodular, so the LP optimum is already integral. With three-way or linked tables that can fail and
I would need integer programming, which is NP-hard in general."

**Common mistakes.** Claiming LP always gives integer answers. It does here because of the
structure.

### 10.6 LP duality and certificates

**Simple explanation.** Instead of searching all tables, add up the equations cleverly to show that
a value cannot go past a limit.

**Formal definition.** Each equation gets a multiplier $y_j$ (a dual variable). Any choice gives a
valid bound.

**Formula.** With $r = e_i - A^{\top}y$:

$$x_i = y^{\top}b + r^{\top}x \ \le\ y^{\top}b + \sum_j \max(r_j l_j,\ r_j u_j)$$

The **primal** problem maximises $x_i$ over tables. The **dual** problem minimises the right-hand
side over $y$. **Weak duality:** every dual value is at least every primal value. **Strong duality:**
at the optimum they are equal.

**Worked example, a bound with a leftover.** Upper bound for $a$: take $y=1$ on column C1. Then
$y^{\top}b = 13$ and $r$ is $-1$ on $d$ only. So $a \le 13 + \max(-1\cdot0,\ -1\cdot13) = 13$.
Lower bound, same $y$: $a \ge 13 + \min(0,-13) = 0$.

**Worked example, the disclosure.** $y=+1$ on R1 and R2, $-1$ on C1 and C2. Then $r=0$ and
$y^{\top}b = 17+14-13-15 = 3$, so $3\le c\le 3$.

**A weak certificate.** $y=0$ gives $c \le \min(17,16) = 16$: true, but not sharp.

**In CellGuard.** HiGHS row duals become fractions; the certificate claims the witness value; the
checker recomputes the bound. Upper bound plus a witness reaching it is strong duality observed
for this instance.

**Code.** [`certified_bound`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L57),
[`_side`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L91)

**Likely questions.** What are dual variables? Why is the solver's answer not enough? What if the
duals are wrong?

**Spoken answer.** "A dual value says how much of each equation to add. For any such combination I
can bound the cell with plain arithmetic, so a wrong dual can only give a weaker bound, never a
false one. I then require it to match an actual table."

**Common mistakes.** Saying the certificate proves the value is *reached*: that is the witness's
job. Forgetting the leftover term $r$.

### 10.7 Exact rational arithmetic

**Simple explanation.** Computers usually round. A proof must not.

**Formal definition.** A rational number is $p/q$ with integers $p$, $q\ne0$. Rational arithmetic on
arbitrary-size integers is exact.

**Formula.** $\frac{p}{q}+\frac{r}{s} = \frac{ps+rq}{qs}$, reduced by the greatest common divisor.

**Worked example.** In floating point $0.1+0.2 = 0.30000000000000004$. With fractions,
$\frac1{10}+\frac2{10}=\frac{3}{10}$. A solver might return a dual of $0.9999999999998$;
`Fraction(d).limit_denominator(1000)` gives exactly $1$.

**In CellGuard.** Multipliers, residuals and $y^{\top}b$ are `Fraction`; the final bound is floored
(upper) or ceiled (lower) because cells are integers. Bundle multipliers are strings such as `"-1"`.

**Code.** [`certified_bound`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L57),
[`_fraction`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/bundle.py#L15)

**Likely questions.** How do you reconstruct the proof? Why independent verification?

**Spoken answer.** "I reconstruct nothing from trust: the checker rebuilds the equations from the
published figures, applies the multipliers in exact fractions and compares with the claim. Because
it shares no solver or model code, one bug is unlikely to fool both."

**Common mistakes.** `Fraction(0.1)` is the exact binary value, not one tenth. Parsing untrusted
text straight into `Fraction`.

### 10.8 Bipartite graphs

**Simple explanation.** Draw rows as dots on the left, columns on the right, and a line for every
blank.

**Formal definition.** $G=(U\cup W, E)$ with every edge between $U$ (rows) and $W$ (columns).
$A$ is its vertex-edge incidence matrix.

**Formula.** $|U|+|W| \le 100$, $|E| = n \le 2500$.

**Worked example.** The sample has edges $R1{-}C1$, $R1{-}C2$, $R2{-}C1$, $R2{-}C2$, $R1{-}C3$,
$R3{-}C3$, $R3{-}C4$, $R4{-}C3$, $R4{-}C4$.

```mermaid
flowchart LR
  R1 ---|a| C1
  R1 ---|b| C2
  R2 ---|d| C1
  R2 ---|e| C2
  R1 ===|c bridge| C3
  R3 ---|f| C3
  R3 ---|g| C4
  R4 ---|h| C3
  R4 ---|k| C4
```

**In CellGuard.** Used for bridges, movement loops, repair and the on-screen graph.

**Code.** [`_adjacency`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L14)

**Likely questions.** Why is it bipartite? What does a path mean?

**Spoken answer.** "A cell joins exactly one row and one column, so edges only cross between the two
sides. Changing values while keeping totals means alternating plus and minus around a cycle."

**Common mistakes.** Making cells the vertices. Here cells are the edges.

### 10.9 Bridges, DFS and Tarjan's algorithm

**Simple explanation.** A bridge is a line whose removal splits the picture. A value on it cannot
change.

**Formal definition.** An edge is a bridge if it lies on no cycle.

**Formula.** In a depth-first tree, edge $(p,v)$ is a bridge iff $\text{low}(v) > \text{disc}(p)$.
Time $O(V+E)$.

**Worked example.** Start at $R1$. The search reaching $C3$ can get to $R3$, $C4$, $R4$, all of
which only return to $C3$, never to $R1$. So $\text{low}(C3) > \text{disc}(R1)$: $R1{-}C3$ is a
bridge. Every other edge is on a 4-cycle.

**In CellGuard.** Iterative version with a stack of (vertex, incoming edge, position). Bridge cells
get a ±1 certificate built from the two sides of the cut.

**Code.** [`find_bridges`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L22),
[`bridge_multipliers`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L94)

**Likely questions.** Recursive or iterative? Why? Complexity?

**Spoken answer.** "It is one depth-first search, linear in vertices plus edges. I wrote it with my
own stack so depth is not limited by Python's recursion limit, and I test it against NetworkX."

**Common mistakes.** Using $\ge$ instead of $>$ (that test is for articulation points). Assuming
"not a bridge" means "safe".

### 10.10 Cycles and residual movement

**Simple explanation.** A value can change only if there is a round trip where every step is still
allowed to go up or down.

**Formal definition.** In the residual graph, arc row→column exists if $x_j<u_j$ and column→row if
$x_j>l_j$. Cell $i$ can move iff a directed cycle uses it.

**Formula.** Shift by $\pm1$ alternately around the cycle: $Ad=0$.

**Worked example.** After also hiding $R4,C1$, a loop $R1{-}C3{-}R4{-}C1{-}R1$ exists:
$c{-}1,\ a{+}1,\ x_{R4C1}{-}1,\ h{+}1$. All four lines keep their totals, so $c$ is no longer fixed.

**In CellGuard.** Breadth-first search from the solver's witness. It supplies the highlighted loop.

**Code.** [`shift_cycle`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L53)

**Likely questions.** Can a cell on a cycle be fixed?

**Spoken answer.** "Yes. If each direction round the loop is blocked by a value at zero or at its
maximum, it cannot move. That is why I use a directed residual graph."

**Common mistakes.** Ignoring directions and limits.

### 10.11 Complementary suppression and repair

**Simple explanation.** To protect a secret blank, blank out a few more cells so it can no longer be
worked out.

**Formal definition.** Choose extra cells $S$ so that every sensitive cell $i$ has
$U_i(S)-L_i(S)\ge w$, ideally with small total cost.

**Formula.** Cost used: $\sum_{j\in S}(v_j+1)$.

**Worked example.** $c$ is exposed. Candidate loops through it need published cells. Hiding $R4,C1$
(value 10, cost 11) closes a loop with three already-hidden cells, and $c$ then ranges over $0$ to
$16$.

**In CellGuard.** Dijkstra for the cheapest loop per exposed cell, greedy over cells, then pruning,
then a fresh solve. Primary suppression is your marking; secondary suppression is what repair adds.

**Code.** [`_cheapest_loop`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L54),
[`suggest`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L113)

**Likely questions.** Is it optimal? How do you know it worked?

**Spoken answer.** "Not optimal: it is greedy, one cell at a time. I know it worked because the
result is solved and verified again; anything still narrow is reported as unresolved."

**Common mistakes.** Claiming minimality. Forgetting that repair cannot withdraw published figures.

### 10.12 Correctness: oracles, properties, invariants and golden tests

**Simple explanation.** Check the clever method against a slow, obvious one, and state things that
must always be true.

**Formal definitions.**
- **Oracle:** an independent source of the right answer.
- **Invariant:** a statement true for every input.
- **Golden test:** a fixed input with a recorded correct output.
- **Primal witness:** a feasible table reaching a value.
- **Dual certificate:** multipliers proving no table goes further.

**Formula.** Verified bound $\iff$ certificate$(y) = v$ **and** some feasible $x$ has $x_i=v$.

**Worked example.** Invariants asserted: the true value lies in $[L,U]$; hiding more never narrows;
swapping rows and columns only permutes results.

**In CellGuard.** Oracle enumeration, Hypothesis properties, golden 4×4 intervals
$(0,13)$, $(1,14)$, $(3,3)$, $(0,13)$, $(1,14)$, $(0,11)$, $(0,11)$, $(2,13)$, $(1,12)$, and a checker at run time.

**Code.** [`enumerate_tables`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/oracle.py#L10),
[`test_bounds_match_enumeration_and_are_proven`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py#L97),
[`reference`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/fixtures_tables.py#L17)

**Likely questions.** How do you test something with no known answer?

**Spoken answer.** "For small tables brute force is the known answer. For large ones every result
carries its own proof, so correctness is checked per run, not assumed from tests."

**Common mistakes.** Calling testing a proof. Tests sample inputs; the certificate proves one
particular result.

## 11. Question bank

94 questions in 18 categories. To practise with hidden answers, use the [practice website](interview-prep/index.html).

| Category | Questions |
|---|--:|
| [Basics](#basics-questions) | 4 |
| [Problem statement](#problem-statement-questions) | 2 |
| [Motivation](#motivation-questions) | 3 |
| [Architecture](#architecture-questions) | 4 |
| [Design decisions](#design-decisions-questions) | 7 |
| [Code](#code-questions) | 11 |
| [DSA](#dsa-questions) | 6 |
| [Mathematics](#mathematics-questions) | 14 |
| [API and data](#api-and-data-questions) | 3 |
| [Security](#security-questions) | 6 |
| [Testing](#testing-questions) | 7 |
| [Deployment](#deployment-questions) | 4 |
| [Git and CI](#git-and-ci-questions) | 3 |
| [Performance](#performance-questions) | 3 |
| [Scalability](#scalability-questions) | 3 |
| [Limitations](#limitations-questions) | 3 |
| [Scenarios](#scenarios-questions) | 4 |
| [Hard follow-ups](#hard-follow-ups-questions) | 7 |

### Basics questions

#### Q1. What is CellGuard, in one sentence?

*Level: easy*

**Question:** What is CellGuard, in one sentence?

**Short spoken answer:** A web tool that checks a published two-way count table, calculates what a reader can still work out about each hidden cell, proves it, and suggests what else to hide.

**Deep explanation:** The input is a table of counts with row totals, column totals and a grand total, where some cells are `S`. The output is, per hidden cell, the smallest and largest value consistent with the published figures, a status, and a proof that is checked in exact arithmetic.

**Likely follow-up:** So it is a data-anonymisation tool?

**Follow-up answer:** Not exactly. It does not change or anonymise data. It audits one kind of release, a two-way count table with suppressed cells, and reports what can be inferred from it.

**Code reference:** [audit (audit.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/audit.py#L42)

#### Q2. What are primary and complementary suppression?

*Level: easy*

**Question:** What are primary and complementary suppression?

**Short spoken answer:** Primary suppression hides a cell because its own value is sensitive. Complementary suppression hides other cells so the sensitive one cannot be calculated.

**Deep explanation:** In code, a `Config` has two sets: `primary` and `complementary`. Cells typed as `S` in the input are hidden too. Marked primary cells are the sensitive ones; if none are marked, every hidden cell except the added protective ones counts as sensitive.

**Likely follow-up:** Why does the difference matter in the audit?

**Follow-up answer:** Only sensitive cells need to be uncertain. A complementary cell being recoverable is acceptable, so repair targets sensitive cells only, and the attacker assumptions apply only to primary cells.

**Code reference:** [Config (config.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/domain/config.py#L9), [build_system (system.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L37)

#### Q3. What do the four statuses mean?

*Level: easy*

**Question:** What do the four statuses mean?

**Short spoken answer:** Exact means the value is known. Narrow means the range is thinner than you require. No disclosure detected means it is wide enough under this model. Unverified means a proof is missing.

**Deep explanation:** With verified bounds $[L,U]$ and required width $w$: exact if $L=U$, narrow if $U-L<w$, otherwise no disclosure detected. If either bound lacks a certificate or witness the status is unverified.

**Likely follow-up:** Why not call it "safe"?

**Follow-up answer:** Because the claim is only true under the stated model. A reader with another release or outside knowledge might still learn the value.

**Code reference:** [classify (status.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/status.py#L13)

#### Q4. What is the difference between the two modes?

*Level: medium*

**Question:** What is the difference between the two modes?

**Short spoken answer:** In Prepare mode you have the true counts and choose what to hide. In Check mode the table is already published and the hidden values are unknown.

**Deep explanation:** The mode changes the interface only: which cells can be marked, the suppression rule panel, and the fill-totals button. The audit mathematics is identical.

**Likely follow-up:** Does the audit use the true values in Prepare mode?

**Follow-up answer:** No. Cells that are hidden are removed from the equations except through the totals, so the result is what an outsider can infer.

**Code reference:** [Configure (Configure.tsx)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Configure.tsx#L7)

### Problem statement questions

#### Q5. What problem does it solve?

*Level: easy*

**Question:** What problem does it solve?

**Short spoken answer:** Hiding a small count is not enough when totals are printed, because subtraction can bring the hidden value back. CellGuard finds those cases before a reader does.

**Deep explanation:** With one blank in a row the value is `total − published`. With many blanks the leak can come from combining several rows and columns. In the sample table every affected line has at least two blanks, yet one cell equals $(17+14)-(13+15)=3$.

**Likely follow-up:** Why can't a person just check by eye?

**Follow-up answer:** They can spot a single blank, but not a combination of four equations. The number of combinations grows quickly, and a check by eye gives no proof that nothing was missed.

**Code reference:** [reference_4x4.csv](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/samples/reference_4x4.csv)

#### Q6. What input does CellGuard refuse, and why is refusal a feature?

*Level: medium*

**Question:** What input does CellGuard refuse, and why is refusal a feature?

**Short spoken answer:** Missing values, rounded or inconsistent totals, non-integers, negatives and tables over the size limit. Guessing would produce a confident but wrong audit.

**Deep explanation:** The mathematics assumes exact integer equations. Silent repair of input would change the question being answered.

**Likely follow-up:** Real publications often round. What then?

**Follow-up answer:** Rounded totals become inequalities, which the model does not currently express. It is a reasonable extension using ranged constraints.

**Code reference:** [validate_table (table_checks.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/validation/table_checks.py#L37)

### Motivation questions

#### Q7. Why did you choose this project?

*Level: easy*

**Question:** Why did you choose this project?

**Short spoken answer:** I wanted a project where mathematics does real work rather than decorate a CRUD app: the answer comes from linear algebra, optimisation and graph theory, and it can be verified.

**Deep explanation:** Each idea has a job. Linear equations model the totals, linear programming finds the ranges, duality turns a solver answer into a proof, and graph theory explains the result and drives the repair.

**Likely follow-up:** Is this problem used in the real world?

**Follow-up answer:** Yes. Statistical disclosure control is a standard concern for official statistics, and cell suppression is one of its established methods. CellGuard is a small, focused auditor for one table shape, not a replacement for full tools.

**Code reference:** [PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md)

#### Q8. How is this different from a normal CRUD web project?

*Level: medium*

**Question:** How is this different from a normal CRUD web project?

**Short spoken answer:** There are no records to create or edit on a server. The value is in the computation: modelling, optimisation, proof checking and graph algorithms.

**Deep explanation:** The web layer is deliberately thin. Most engineering effort is in correctness: validation, verification, tests against brute force and honest failure states.

**Likely follow-up:** What web-engineering skills does it still show?

**Follow-up answer:** A typed REST API, streaming, cancellation, process isolation, input limits, a responsive accessible UI, CI and containerisation.

**Code reference:** [audit (audit.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/audit.py#L42)

#### Q9. Who would use this, and have you had real users?

*Level: medium*

**Question:** Who would use this, and have you had real users?

**Short spoken answer:** The intended users are people publishing small count tables, such as in health or education. It has not been used by real users; it was tested with sample and generated data.

**Deep explanation:** I would validate it by asking a data publisher to try a table of their usual shape and see which restrictions block them first.

**Likely follow-up:** What feedback would change your priorities?

**Follow-up answer:** If most real tables have rounded totals or linked releases, those matter more than any interface improvement.

**Code reference:** [PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md)

### Architecture questions

#### Q10. Walk me through the architecture.

*Level: medium*

**Question:** Walk me through the architecture.

**Short spoken answer:** A React front end talks to a FastAPI server. The server runs each calculation in a separate process: it builds equations, asks HiGHS for bounds, verifies them in exact arithmetic and streams results back.

**Deep explanation:** Layers are one-directional: `domain` (data types) → `validation` and `model` → `solve` → `verify` → `classify`, `graph`, `repair` → `io` → `api`. The server is stateless: the browser holds the draft and sends the whole table with each request.

**Likely follow-up:** Why is there no database?

**Follow-up answer:** Nothing needs to be shared or kept. Storing tables would add sensitive data to protect. Opt-in history lives in the browser's local storage.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84), [App (App.tsx)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/App.tsx#L14)

#### Q11. What happens between clicking "Run audit" and seeing results?

*Level: medium*

**Question:** What happens between clicking "Run audit" and seeing results?

**Short spoken answer:** The browser validates the assumptions, then posts to `/api/audit`. The server starts a child process that yields one finding per hidden cell, and the browser reads them line by line.

**Deep explanation:** `Configure.run` calls `/api/validate`. `Results` calls `useAudit.start`, which calls `api.audit`. `app.run_audit` returns a `StreamingResponse` of NDJSON. `worker.stream` spawns a process running `jobs.run`, which calls `audit`, and pipes events back: `start`, `finding`…, `done` or `error`.

**Likely follow-up:** How do you know the stream finished properly?

**Follow-up answer:** The UI treats a run as complete only when it receives `done` with `complete: true`. If the stream ends early the phase becomes `incomplete`, so a partial run is never shown as a pass.

**Code reference:** [useAudit (useAudit.ts)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/useAudit.ts#L11), [stream (worker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py#L30)

#### Q12. Why run the solver in a separate process instead of a thread?

*Level: medium*

**Question:** Why run the solver in a separate process instead of a thread?

**Short spoken answer:** A process can be killed. If a solve hangs or the user cancels, the server kills that process and stays responsive; a thread cannot be forcibly stopped in Python.

**Deep explanation:** `stream` uses `multiprocessing.get_context("spawn")`, a one-way pipe and a deadline of budget plus a 15 s grace. The `finally` block calls `kill()` and `join`, which also runs when the client disconnects.

**Likely follow-up:** What is the cost?

**Follow-up answer:** Process start-up on every request, because spawn starts a fresh interpreter and imports the solver. I have not measured that overhead separately. A process pool would reduce it but makes killing a single job harder.

**Code reference:** [stream (worker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py#L30)

#### Q13. Where is the application state?

*Level: medium*

**Question:** Where is the application state?

**Short spoken answer:** In the browser. A `Draft` object holds the table as typed text, the marks, repair decisions and settings. The server receives a complete payload each time and remembers nothing.

**Deep explanation:** `App` owns the draft and passes it to the pages. `toPayload` converts text to numbers and returns errors instead of guessing. `NO_REPAIRS` is spread into the draft whenever figures or protection settings change.

**Likely follow-up:** Why keep cells as strings?

**Follow-up answer:** So a blank can never silently become zero. `Number("")` is 0 in JavaScript, which would invent data. The text is checked against a digits-only pattern first.

**Code reference:** [toPayload (draft.ts)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/draft.ts#L75)

### Design decisions questions

#### Q14. Why stream NDJSON instead of returning one JSON response or using WebSockets?

*Level: medium*

**Question:** Why stream NDJSON instead of returning one JSON response or using WebSockets?

**Short spoken answer:** Results appear cell by cell, progress is visible and cancelling is just aborting the request. It needs only HTTP, with no extra protocol.

**Deep explanation:** Each line is one JSON event. The client splits the byte stream on newlines and keeps the incomplete tail in a buffer. WebSockets give two-way messaging, which is not needed here; Server-Sent Events would be a fair alternative but `EventSource` cannot send a POST body.

**Likely follow-up:** What if a chunk splits a line in the middle?

**Follow-up answer:** `api.audit` keeps the last partial piece in `buffer` and parses only complete lines, and the decoder is used in streaming mode so multi-byte characters are not broken.

**Code reference:** [audit (api.ts)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/api.ts#L53)

#### Q15. Why not just use the graph and skip the LP?

*Level: medium*

**Question:** Why not just use the graph and skip the LP?

**Short spoken answer:** The graph tells whether a value can move, not how far. The LP gives the actual lowest and highest values and the dual numbers for the proof.

**Deep explanation:** Bounds on a two-way table can also be computed with network-flow algorithms, which would be a valid alternative. I used a mature LP solver and kept the graph for explanation and repair.

**Likely follow-up:** Would a flow algorithm be better?

**Follow-up answer:** It could be faster and purely integer, so no floating point at all. It would mean writing or adopting a min-cost flow routine and extracting a certificate from the minimum cut.

**Code reference:** [solve_bounds (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L111), [find_bridges (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L22)

#### Q16. Why are certificates for bridge cells replaced with another one?

*Level: medium*

**Question:** Why are certificates for bridge cells replaced with another one?

**Short spoken answer:** For a bridge there is a certificate made only of +1 and −1 on one side of the cut. It reads as simple addition and subtraction, so I prefer it when it proves the same bound.

**Deep explanation:** `_tidy` builds it with `bridge_multipliers`, verifies it with `check_certificate`, and keeps it only if it passes; otherwise it keeps the solver's certificate, simplified by `normalise`.

**Likely follow-up:** Is it safe to swap proofs?

**Follow-up answer:** Yes, because every certificate is checked. A certificate that does not prove the claimed bound is simply not used.

**Code reference:** [_tidy (audit.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/audit.py#L29)

#### Q17. Why FastAPI?

*Level: medium*

**Question:** Why FastAPI?

**Short spoken answer:** Type-based request validation with Pydantic, async streaming responses and a small amount of code, in the same language as the solver.

**Deep explanation:** Flask would work but needs validation and streaming patterns added; Django brings an ORM and admin that this stateless service would not use; a Node server would need to call Python for the solver.

**Likely follow-up:** Is the audit async?

**Follow-up answer:** The HTTP layer is. The CPU work is not: it runs in a child process so the event loop is never blocked.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84)

#### Q18. Why HiGHS?

*Level: medium*

**Question:** Why HiGHS?

**Short spoken answer:** It is a fast open-source LP solver with a Python package and access to dual values, under the MIT licence.

**Deep explanation:** Alternatives: GLPK (GPL), CBC or CLP, OR-Tools, SciPy's `linprog` (which itself uses HiGHS but rebuilds the model per call), or commercial solvers.

**Likely follow-up:** What if HiGHS were replaced?

**Follow-up answer:** Only `solve/bounds.py` changes. The checker would still verify whatever the new solver proposes.

**Code reference:** [_Model (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L50), [pyproject.toml](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/pyproject.toml)

#### Q19. Why React without a router or state library?

*Level: medium*

**Question:** Why React without a router or state library?

**Short spoken answer:** One short, linear flow: the app has five views and one draft object. `useState` is enough, so extra libraries would add code without value.

**Deep explanation:** The cost is real: no shareable or bookmarkable views, and Back or refresh loses work.

**Likely follow-up:** When would you add them?

**Follow-up answer:** Saved audits or deep links would justify a router; shared state across many distant components would justify a store.

**Code reference:** [App (App.tsx)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/App.tsx#L14)

#### Q20. Why is the graph hand-drawn SVG instead of a library?

*Level: medium*

**Question:** Why is the graph hand-drawn SVG instead of a library?

**Short spoken answer:** The layout is fixed, two columns of vertices, so it needs only lines and labels. A graph library would add size for layout features I do not use.

**Deep explanation:** Each edge is a focusable element with a label and keyboard handling, and a wide invisible line makes it easier to click.

**Likely follow-up:** When does it stop being useful?

**Follow-up answer:** With large dense tables the lines overlap and become unreadable. It would need filtering to one connected block or the selected loop.

**Code reference:** [GraphView (GraphView.tsx)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/GraphView.tsx#L11)

### Code questions

#### Q21. How is a table represented?

*Level: medium*

**Question:** How is a table represented?

**Short spoken answer:** An immutable `Table` dataclass: labels, a tuple of tuples of values where `None` means hidden, the row and column totals, and the grand total.

**Deep explanation:** `frozen=True` with tuples makes it hashable, so `build_system` and the checker's `_equations` can use `lru_cache`. Cells are `(row, column)` pairs, zero-based internally and one-based in error messages.

**Likely follow-up:** Why `None` instead of a sentinel such as −1?

**Follow-up answer:** A sentinel can leak into arithmetic unnoticed. Adding `None` raises an error, and the type checker forces every use to handle it.

**Code reference:** [Table (table.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/domain/table.py#L23)

#### Q22. Explain `build_system`.

*Level: medium*

**Question:** Explain `build_system`.

**Short spoken answer:** It turns the table and the assumptions into the linear system: one variable per hidden cell, one equation per row or column that contains a hidden cell, and lower and upper limits.

**Deep explanation:** For each line, the right-hand side is the total minus the published cells. The upper limit of a cell is the smaller of its two right-hand sides. For primary cells, `at_least_one` raises the lower limit to 1 and `at_most_threshold` caps the upper limit. Each `Line` is a sparse row of $A$.

**Likely follow-up:** What is its complexity?

**Follow-up answer:** It visits each row and each column once, so $O(rc)$ for an $r \times c$ table.

**Code reference:** [build_system (system.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L37)

#### Q23. Explain `_side`, the function where a bound is accepted.

*Level: hard*

**Question:** Explain `_side`, the function where a bound is accepted.

**Short spoken answer:** It asks HiGHS to minimise or maximise one cell, turns the answer into an exact certificate and an integer example table, and returns it only if both pass the independent checker.

**Deep explanation:** Steps: optimise; round the primal values to get the witness; convert each non-zero dual to `Fraction(d).limit_denominator(1000)`; build a `Certificate` claiming the witness value; run `check_certificate` and `check_witness`. Any failure returns `None`.

**Likely follow-up:** What does `None` turn into for the user?

**Follow-up answer:** `CellBounds.verified` is false, so the status is unverified. A solver problem can reduce what CellGuard can say, but it cannot create a false "verified".

**Code reference:** [_side (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L91)

#### Q24. How do you use the HiGHS API?

*Level: medium*

**Question:** How do you use the HiGHS API?

**Short spoken answer:** One `highspy.Highs` model per audit: a column per hidden cell with its limits, an equality row per line, simplex solver, output off. For each cell I set its cost to +1 or −1, run, read the solution and duals, then reset the cost.

**Deep explanation:** A first run with all costs zero tests feasibility. The time limit is set to HiGHS's run time so far plus the time left. HiGHS minimises, so the upper bound is found by minimising $-x_i$ and the duals are multiplied by −1 before checking.

**Likely follow-up:** Why keep one model instead of building one per cell?

**Follow-up answer:** The constraints never change, only the objective, so rebuilding would repeat work. Keeping the model also lets the solver start from its previous basis. I have not benchmarked the two approaches against each other.

**Code reference:** [_Model (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L50)

#### Q25. How is infeasibility detected?

*Level: medium*

**Question:** How is infeasibility detected?

**Short spoken answer:** In two places: if any lower limit exceeds its upper limit, or if HiGHS reports the equations infeasible. Both raise `InfeasibleError` with a plain message.

**Deep explanation:** The first catches contradictory assumptions, for example two cells that must each be at least 1 in a row whose remainder is 1. The second catches figures that agree line by line and in the grand total but still cannot be filled.

**Likely follow-up:** Give an example of the second.

**Follow-up answer:** A 2×2 table with two diagonal blanks, row remainder 2 and column remainder 3 for the same cell. Both sets of totals add to 6, so validation passes, but no number satisfies both equations.

**Code reference:** [solve_bounds (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L111)

#### Q26. How does the CSV parser avoid guessing?

*Level: medium*

**Question:** How does the CSV parser avoid guessing?

**Short spoken answer:** It accepts only whole numbers or `S`, requires `Total` in the last column and last row, and reports every bad cell with its position. It never fills in a value.

**Deep explanation:** It decodes UTF-8 with an optional byte-order mark, strips trailing empty lines, checks dimensions, then parses each token with a full-match digit pattern. Empty and `NA` get their own messages. All problems are collected and raised together as `ParseError`.

**Likely follow-up:** Why check `len(token) > 12` before converting?

**Follow-up answer:** To reject absurdly long digit strings cheaply before building a huge integer. Anything legal is at most 1,000,000,000.

**Code reference:** [parse_csv (csv_parser.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/csv_parser.py#L69)

#### Q27. What does `validate_table` check that the parser does not?

*Level: medium*

**Question:** What does `validate_table` check that the parser does not?

**Short spoken answer:** Arithmetic consistency: published cells must not exceed their total, a fully published line must add exactly, and both sets of totals must add to the grand total.

**Deep explanation:** It first checks structure (dimensions, unique non-empty labels, value range) because tables can also arrive from the grid editor or the API, not only from CSV.

**Likely follow-up:** Why check structure again if the parser already did?

**Follow-up answer:** The API accepts JSON directly, so the parser is not on that path. Every entry point must pass through the same validation.

**Code reference:** [validate_table (table_checks.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/validation/table_checks.py#L37)

#### Q28. How are explanations like "(17 + 14) − (13 + 15) = 3" produced?

*Level: medium*

**Question:** How are explanations like "(17 + 14) − (13 + 15) = 3" produced?

**Short spoken answer:** From the certificate. Each equation with a non-zero multiplier becomes "add" or "subtract the hidden cells of this line", and any variable that does not cancel is listed with the limit used.

**Deep explanation:** `explain` recomputes the residual $r = e_i - A^{\top}y$, builds `Term`s from the used lines and `Adjustment`s from non-zero residuals, then formats the arithmetic. The sentence is therefore a rendering of the proof, not a separate calculation.

**Likely follow-up:** Why can different multipliers give the same bound?

**Follow-up answer:** Adding $t$ to all row multipliers of a connected block and subtracting $t$ from its column multipliers changes nothing. `normalise` uses this to pick the version with the fewest terms.

**Code reference:** [explain (explain.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/explain.py#L109), [normalise (explain.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/explain.py#L61)

#### Q29. How does the front end cancel an audit?

*Level: medium*

**Question:** How does the front end cancel an audit?

**Short spoken answer:** It aborts the fetch with an `AbortController`. The server notices the disconnect, closes the stream generator and kills the child process.

**Deep explanation:** `useAudit` also stores the controller and ignores updates from a superseded run, so a slow old request cannot overwrite new results.

**Likely follow-up:** Which bug does that guard prevent?

**Follow-up answer:** A race where results from the earlier settings arrive after a re-audit and are shown as current.

**Code reference:** [useAudit (useAudit.ts)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/lib/useAudit.ts#L11), [test_disconnecting_from_a_live_server_stops_the_solver (test_api.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/integration/test_api.py#L162)

#### Q30. How does accept and undo work in repair?

*Level: medium*

**Question:** How does accept and undo work in repair?

**Short spoken answer:** Accepted cells are a list in the draft. Before each accept the previous list is pushed to a history stack; undo pops it.

**Deep explanation:** Accepted cells are sent as `complementary` in the config. Results remember which set was audited; if the current set differs the view is marked stale and export is disabled.

**Likely follow-up:** Why store history in the draft rather than the panel?

**Follow-up answer:** The panel unmounts when you change tabs or screens. A review found undo history was lost that way, and moving it into the draft fixed it.

**Code reference:** [Results (Results.tsx)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/pages/Results.tsx#L18)

#### Q31. How are witnesses sent without repeating large tables?

*Level: medium*

**Question:** How are witnesses sent without repeating large tables?

**Short spoken answer:** Identical example tables are stored once; each proof refers to one by index.

**Deep explanation:** `Encoder` keeps a dictionary from the filling tuple to its index and sends only new ones with each finding. Many cells reach their extremes in the same corner solution.

**Likely follow-up:** What is the worst case?

**Follow-up answer:** Every bound uses a different table: $2n$ vectors of length $n$, so quadratic size. For 500 cells that is half a million numbers.

**Code reference:** [Encoder (serial.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/serial.py#L61)

### DSA questions

#### Q32. Which data structures matter in this project?

*Level: medium*

**Question:** Which data structures matter in this project?

**Short spoken answer:** Adjacency lists for the hidden-cell graph, an explicit stack for Tarjan's algorithm, a queue for breadth-first search, a binary heap for Dijkstra, union-find for connected blocks, and dictionaries keyed by cells and lines.

**Deep explanation:** The equations are stored sparsely: each `Line` holds only the indices of its hidden cells. A dense matrix for a 50×50 table would have 100 rows by up to 2,500 columns, mostly zeros.

**Likely follow-up:** Where is a hash map essential?

**Follow-up answer:** In `build_system`, `position` maps a cell to its variable number, so each line is built in time proportional to its length.

**Code reference:** [_adjacency (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L14)

#### Q33. Explain your bridge-finding algorithm.

*Level: hard*

**Question:** Explain your bridge-finding algorithm.

**Short spoken answer:** Tarjan's low-link method. A depth-first search numbers vertices; `low` is the earliest number reachable from a subtree using one back edge. A tree edge is a bridge if the child's `low` is greater than the parent's number.

**Deep explanation:** Vertices are rows and columns, edges are hidden cells, so $V \le 100$ and $E \le 2500$. The search skips the edge it arrived by. Time is $O(V+E)$. It is written with an explicit stack of (vertex, incoming edge, next position).

**Likely follow-up:** Why iterative?

**Follow-up answer:** Python's default recursion limit is about 1,000, and a deep search could hit it; a test walks a long path to make sure it does not overflow. With at most 100 vertices the real app would be fine either way, but the function is general.

**Code reference:** [find_bridges (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L22), [test_long_path_does_not_overflow_the_stack (test_graph.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/unit/test_graph.py#L30)

#### Q34. Why is skipping the "parent vertex" not enough in general for bridge finding?

*Level: hard*

**Question:** Why is skipping the "parent vertex" not enough in general for bridge finding?

**Short spoken answer:** With parallel edges, two vertices joined twice form a cycle, so skipping the parent vertex would wrongly call an edge a bridge. Skipping the incoming edge avoids that.

**Deep explanation:** Here each row-column pair has at most one cell, so parallel edges cannot occur, but the code compares the edge identifier (the cell), which is correct in both situations.

**Likely follow-up:** How did you test the algorithm?

**Follow-up answer:** A property test compares it with NetworkX's bridge function on generated sets of cells. NetworkX is only a test dependency.

**Code reference:** [find_bridges (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L22), [test_bridges_agree_with_networkx (test_graph.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/unit/test_graph.py#L37)

#### Q35. How do you decide whether a cell can move at all, not just whether it is a bridge?

*Level: hard*

**Question:** How do you decide whether a cell can move at all, not just whether it is a bridge?

**Short spoken answer:** I build a residual graph from one example table and search for a path that closes a loop through the cell. An arc exists only in a direction where that value can still change.

**Deep explanation:** Row→column means the cell can go up; column→row means it can go down. Breadth-first search from one end of the target to the other finds a loop along which all totals stay fixed. No such loop means the value is fixed.

**Likely follow-up:** How does that differ from the bridge test?

**Follow-up answer:** A bridge is on no loop at all. A cell can be on a loop and still be fixed, because every way round is blocked by a value at its limit. Bridges are therefore used to explain, never to declare safety.

**Code reference:** [shift_cycle (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L53)

#### Q36. Where do you use Dijkstra's algorithm and why that one?

*Level: medium*

**Question:** Where do you use Dijkstra's algorithm and why that one?

**Short spoken answer:** In repair, to find the cheapest loop through an exposed cell. Edge costs are non-negative (0 for hidden cells, value + 1 for published cells), which is exactly Dijkstra's requirement.

**Deep explanation:** With a binary heap it runs in $O(E \log V)$. Stale heap entries are skipped with `if distance > best[node]`. The path is rebuilt from a `came` map.

**Likely follow-up:** Why value + 1 and not value?

**Follow-up answer:** So that hiding a zero still costs something. Otherwise the search would add any number of zero cells for free.

**Code reference:** [_cheapest_loop (search.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L54)

#### Q37. Where is union-find used?

*Level: medium*

**Question:** Where is union-find used?

**Short spoken answer:** To group the equations into connected blocks, so that each block's multipliers can be simplified independently.

**Deep explanation:** `_components` unions the row line and column line of every variable, with path halving in `find`. It runs in near-linear time.

**Likely follow-up:** Could you have used depth-first search instead?

**Follow-up answer:** Yes, it would give the same groups in linear time. Union-find is a compact way to do it from a list of pairs.

**Code reference:** [_components (explain.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/explain.py#L40)

### Mathematics questions

#### Q38. How does a table become a system of equations?

*Level: easy*

**Question:** How does a table become a system of equations?

**Short spoken answer:** Each hidden cell is an unknown. For every row and column with unknowns, the unknowns add up to the total minus the published cells.

**Deep explanation:** That gives $Ax=b$, where $A$ has one column per hidden cell and one row per line, with entries 0 or 1, plus limits $l \le x \le u$. Each column of $A$ has exactly two ones: its row and its column.

**Likely follow-up:** Are all the equations independent?

**Follow-up answer:** No. In a connected block the row equations and the column equations add to the same sum, so there is one dependency per block. The rank is the number of lines minus the number of connected blocks.

**Code reference:** [System (system.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L22)

#### Q39. Why did you use linear programming instead of directly calculating the hidden values?

*Level: medium*

**Question:** Why did you use linear programming instead of directly calculating the hidden values?

**Short spoken answer:** Usually there is no single value to calculate: there are more unknowns than independent equations, so many tables fit. LP finds the smallest and largest value each unknown can take under all the constraints.

**Deep explanation:** Solving $Ax=b$ alone ignores $x \ge 0$ and the other limits, which are what make many bounds tight. LP handles equalities and limits together: minimise and maximise $x_i$ over $\lbrace x : Ax=b,\ l \le x \le u\rbrace $.

**Likely follow-up:** Could Gaussian elimination find the exact cells?

**Follow-up answer:** It finds the cells fixed by the equations alone. It misses cells fixed only because other values are at their limits, and it gives no ranges.

**Code reference:** [solve_bounds (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L111)

#### Q40. Counts are integers. Why is a linear program, not integer programming, enough?

*Level: hard*

**Question:** Counts are integers. Why is a linear program, not integer programming, enough?

**Short spoken answer:** The constraint matrix is the incidence matrix of a bipartite graph, which is totally unimodular. With integer right-hand sides and limits, every corner of the feasible region is an integer point.

**Deep explanation:** An LP attains its optimum at a corner, so the LP minimum and maximum are achieved by real integer tables. There is no integrality gap, and no branch-and-bound is needed.

**Likely follow-up:** Would this still hold for three-way tables?

**Follow-up answer:** No. The incidence matrices of three-way tables are not totally unimodular in general, so LP bounds could be fractional and not attained. That is one reason the tool is limited to two-way tables.

**Code reference:** [MATHEMATICAL_FOUNDATIONS.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/MATHEMATICAL_FOUNDATIONS.md)

#### Q41. Prove that your matrix is totally unimodular, briefly.

*Level: hard*

**Question:** Prove that your matrix is totally unimodular, briefly.

**Short spoken answer:** Each column has exactly two ones, one in a row-equation and one in a column-equation. A matrix whose rows split into two groups with one 1 per column in each group is totally unimodular.

**Deep explanation:** Induction on square submatrices. A zero column gives determinant 0. A column with one 1 lets us expand along it to a smaller submatrix. If every column has two ones, the sum of row-group rows equals the sum of column-group rows, so the rows are dependent and the determinant is 0.

**Likely follow-up:** Where does the integrality then come from?

**Follow-up answer:** A corner solves a square system with a unimodular matrix, determinant ±1. By Cramer's rule the solution is an integer when the right-hand side is.

**Code reference:** [MATHEMATICAL_FOUNDATIONS.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/MATHEMATICAL_FOUNDATIONS.md)

#### Q42. What is the dual of your problem?

*Level: hard*

**Question:** What is the dual of your problem?

**Short spoken answer:** There is one dual number per equation. For the upper bound of cell $i$, choose $y$ to minimise $y^{\top}b$ plus the penalty from the limits for whatever $A^{\top}y$ fails to cover.

**Deep explanation:** For any $y$, set $r=e_i-A^{\top}y$. Then $x_i = y^{\top}b + r^{\top}x \le y^{\top}b+\sum_j \max(r_j l_j, r_j u_j)$. Minimising the right side over $y$ is the dual problem.

**Likely follow-up:** What are weak and strong duality here?

**Follow-up answer:** Weak duality: every $y$ gives a valid bound. Strong duality: at the optimum the bound equals the best value a real table reaches. I use weak duality for soundness and the witness to show tightness.

**Code reference:** [certified_bound (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L57)

#### Q43. Give a worked certificate for the disclosed cell.

*Level: medium*

**Question:** Give a worked certificate for the disclosed cell.

**Short spoken answer:** Add the equations of rows R1 and R2 and subtract columns C1 and C2. Everything cancels except R1,C3, giving $17+14-13-15=3$.

**Deep explanation:** So $y=(+1,+1,-1,-1)$ on R1, R2, C1, C2 and $A^{\top}y$ is exactly the unit vector of R1,C3. The residual is zero, so the same $y$ proves both $x \le 3$ and $x \ge 3$.

**Likely follow-up:** What would $y=0$ prove?

**Follow-up answer:** Only the cell's own limits, 0 to 16. It is still a valid bound, just weak. A test checks that bad multipliers can never verify the value 3.

**Code reference:** [test_a_wrong_solver_answer_cannot_become_verified (test_bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py#L78)

#### Q44. Why is the solver's answer alone not enough?

*Level: hard*

**Question:** Why is the solver's answer alone not enough?

**Short spoken answer:** HiGHS works in floating point with tolerances, and any library or my use of it could have a bug. A wrong bound here means telling a publisher something is safe when it is not.

**Deep explanation:** So the solver only proposes. The certificate shows the value cannot go beyond the bound, and the witness shows it reaches it. Both are checked with `Fraction` and integers by code that shares no model-building logic with the solver path.

**Likely follow-up:** If the checker has a bug, what then?

**Follow-up answer:** Then the guarantee fails. It is small, about a hundred lines, imports no solver, and is tested with altered certificates. Its results are also compared with exhaustive enumeration on thousands of small tables.

**Code reference:** [check_certificate (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L81), [test_checker_imports_only_the_standard_library_and_domain_types (test_checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/unit/test_checker.py#L70)

#### Q45. Why exact rational arithmetic?

*Level: medium*

**Question:** Why exact rational arithmetic?

**Short spoken answer:** Floating point cannot represent most fractions exactly, so comparisons near a boundary can go wrong. `Fraction` keeps numerator and denominator as integers, so the proof is exact.

**Deep explanation:** In binary floating point $0.1+0.2 \ne 0.3$. The checker computes $y^{\top}b$ and the residuals with `Fraction`, then takes the floor for an upper bound or the ceiling for a lower bound, because the true value is an integer.

**Likely follow-up:** Are your duals actually fractions?

**Follow-up answer:** For a totally unimodular system an optimal basic dual is integral, so in practice they are whole numbers. `limit_denominator(1000)` removes floating-point noise, and the checker would reject a bad conversion anyway.

**Code reference:** [certified_bound (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L57)

#### Q46. Why may you round a certificate's bound down or up?

*Level: medium*

**Question:** Why may you round a certificate's bound down or up?

**Short spoken answer:** The unknown is an integer. If $x \le 3.7$ is proven, then $x \le 3$.

**Deep explanation:** `certified_bound` returns `math.floor` for upper bounds and `math.ceil` for lower bounds. `check_certificate` then requires the claimed integer to equal that number exactly.

**Likely follow-up:** Why equal and not "at least as strong"?

**Follow-up answer:** A claim that is weaker than the proof or stronger than it means something is inconsistent, so it is rejected either way.

**Code reference:** [check_certificate (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L81)

#### Q47. What is the null space of your matrix and what does it mean?

*Level: hard*

**Question:** What is the null space of your matrix and what does it mean?

**Short spoken answer:** The vectors $d$ with $Ad=0$: changes to the hidden cells that leave every total unchanged. They are combinations of alternating +1 and −1 around loops.

**Deep explanation:** Its dimension is (hidden cells) − rank. For the sample: 9 cells, 8 lines, one connected block, rank 7, so dimension 2: one loop in the R1/R2–C1/C2 block and one in the R3/R4–C3/C4 block. R1,C3 is zero in both, so it cannot change.

**Likely follow-up:** Does being non-zero in the null space guarantee freedom?

**Follow-up answer:** No. The limits still apply: the movement may be blocked because a value on the loop is already at 0 or at its maximum.

**Code reference:** [shift_cycle (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L53)

#### Q48. How can a cell with several blanks in its row and column still be exact?

*Level: medium*

**Question:** How can a cell with several blanks in its row and column still be exact?

**Short spoken answer:** Because equations combine. A block of cells can cancel between two rows and two columns and leave one cell alone.

**Deep explanation:** In graph terms the cell is a bridge: removing it splits the graph, and subtracting the column equations of one side from its row equations isolates it. Two blanks per line protects only against the single-line subtraction.

**Likely follow-up:** Is "every line has two blanks" ever sufficient?

**Follow-up answer:** No. The sample satisfies it and still leaks. Protection is a property of the whole pattern.

**Code reference:** [reference_4x4.csv](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/samples/reference_4x4.csv), [bridge_multipliers (analysis.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/graph/analysis.py#L94)

#### Q49. How do the attacker assumptions change the mathematics?

*Level: medium*

**Question:** How do the attacker assumptions change the mathematics?

**Short spoken answer:** They tighten the limits of the primary cells. "At least 1" raises the lower limit; "at most k" lowers the upper limit. A smaller feasible region can only narrow the ranges.

**Deep explanation:** These model real knowledge: if a publication says counts under 5 are suppressed, the reader knows every suppressed primary value is from 1 to 4, which can turn a wide range into a disclosure.

**Likely follow-up:** What if the assumption is false for the real data?

**Follow-up answer:** Validation rejects it: a marked cell above the threshold, or a zero with "at least 1", is reported as an error, because the audit would otherwise describe an impossible attacker.

**Code reference:** [validate_config (system.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/model/system.py#L76)

#### Q50. Why is repair a heuristic and not optimal?

*Level: medium*

**Question:** Why is repair a heuristic and not optimal?

**Short spoken answer:** Choosing the fewest or cheapest extra cells is a hard combinatorial problem. I use a greedy search: cheapest loop for one exposed cell at a time, then remove anything unnecessary.

**Deep explanation:** Greedy choices for one target can be poor for another. Published research formulates the exact problem as integer programming (Fischetti and Salazar, 2001), which this project does not attempt.

**Likely follow-up:** Then what can you promise about a suggestion?

**Follow-up answer:** That its effect is measured, not assumed: the plan is re-solved and verified, and unresolved cells are reported. Nothing is promised about minimality.

**Code reference:** [suggest (search.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L113)

#### Q51. How does the repair search know when nothing can work?

*Level: hard*

**Question:** How does the repair search know when nothing can work?

**Short spoken answer:** It first hides every cell still allowed and checks the exposed cells. If a cell is still too narrow, no subset can help, so it is reported as unprotectable.

**Deep explanation:** This relies on monotonicity: removing published figures only enlarges the set of consistent tables, so ranges never shrink. A property test checks that hiding more never narrows a range.

**Likely follow-up:** What about rejected cells?

**Follow-up answer:** They are excluded from "allowed", so the answer is relative to what the user will still hide, and the message says so.

**Code reference:** [suggest (search.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L113), [test_hiding_more_never_narrows_and_transposing_only_permutes (test_bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py#L118)

### API and data questions

#### Q52. What endpoints does the API have?

*Level: medium*

**Question:** What endpoints does the API have?

**Short spoken answer:** Health and samples; parse, validate, audit and repair; four export kinds; and verify.

**Deep explanation:** `GET /api/health`, `GET /api/samples`, `POST /api/parse` (raw CSV), `POST /api/validate`, `POST /api/audit` (NDJSON), `POST /api/repair`, `POST /api/export/{protected,findings,report,bundle}`, `POST /api/verify`.

**Likely follow-up:** Why is it mostly POST even for reads such as export?

**Follow-up answer:** The server keeps no resources to address by URL. Each request carries the table, and table data should not appear in URLs, which end up in logs and history.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84)

#### Q53. How do you validate API input?

*Level: medium*

**Question:** How do you validate API input?

**Short spoken answer:** Pydantic models in strict mode with extra fields forbidden and size limits, then the same table and config validation used everywhere.

**Deep explanation:** Strict mode means `"5"` or `5.0` are not accepted as integers. Validation errors are converted to the common `{"issues": [...]}` shape with field names only, so values are not echoed back.

**Likely follow-up:** Which status codes do you return?

**Follow-up answer:** 200 for success, 422 for invalid input, 413 too large, 429 busy, 504 time limit, 500 for an unexpected calculation failure.

**Code reference:** [Strict (schemas.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/schemas.py#L9), [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84)

#### Q54. Why does the server recompute the audit for exports?

*Level: medium*

**Question:** Why does the server recompute the audit for exports?

**Short spoken answer:** Because it cannot trust findings sent by the client, and it stores none. The export is calculated from the table and settings.

**Deep explanation:** This costs a second audit per export. The alternative is server-side sessions or signed results, which add state or key management.

**Likely follow-up:** Could the exported file differ from what was on screen?

**Follow-up answer:** The same inputs go through the same code, so the ranges match. A witness table could differ, since several tables can reach the same extreme, but each is checked.

**Code reference:** [run (jobs.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/jobs.py#L29)

### Security questions

#### Q55. What are the main security measures?

*Level: medium*

**Question:** What are the main security measures?

**Short spoken answer:** Upload size limits enforced on the bytes actually received, strict validation, no storage or logging of tables, security headers, CSV formula neutralising, and HTML escaping in reports.

**Deep explanation:** The content security policy allows only same-origin resources. API responses are `no-store`. The app has no authentication and no rate limiting, which is why it binds to 127.0.0.1 by default.

**Likely follow-up:** Is it safe to put on the internet?

**Follow-up answer:** As a demo with synthetic data, with low limits. For real data it would need authentication, rate limiting, TLS at a proxy and a review.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84)

#### Q56. You limit upload size. How, if a client sends no Content-Length?

*Level: hard*

**Question:** You limit upload size. How, if a client sends no Content-Length?

**Short spoken answer:** An ASGI middleware counts the bytes as they arrive and returns 413 once the cap is exceeded, whatever the headers say.

**Deep explanation:** `BodyLimit` reads the body, applies a per-path cap (256 KB parse, 2 MB JSON, 20 MB verify) and replays it to the application. A test sends a chunked body without a length. This gap was found in a review and fixed test-first.

**Likely follow-up:** Doesn't buffering the body use memory?

**Follow-up answer:** Yes, at most the cap per request. That is acceptable for these sizes; larger uploads would need streaming to disk or an incremental parser.

**Code reference:** [BodyLimit (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L50), [test_size_limit_holds_without_a_declared_length (test_api.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/integration/test_api.py#L152)

#### Q57. Tell me about a security bug in this project.

*Level: hard*

**Question:** Tell me about a security bug in this project.

**Short spoken answer:** The proof verifier parsed multipliers with `Fraction(text)`, which accepts `"1e1000000000"` and tries to build a billion-digit number, hanging the check. Now only small plain fractions are accepted.

**Deep explanation:** The fix is a full-match pattern before `Fraction`, plus running verification in the killable solver process so slow input cannot stall the server. Both have tests.

**Likely follow-up:** What general lesson did it teach?

**Follow-up answer:** A library that "parses numbers" may accept far more than you expect. Validate the shape of untrusted input before handing it over.

**Code reference:** [_fraction (bundle.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/bundle.py#L15), [test_only_small_plain_fractions_are_read_from_a_bundle (test_exports.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/unit/test_exports.py#L80)

#### Q58. What is CSV formula injection and how do you prevent it?

*Level: medium*

**Question:** What is CSV formula injection and how do you prevent it?

**Short spoken answer:** A label like `=HYPERLINK(...)` can run when the CSV is opened in a spreadsheet. Text starting with `=`, `+`, `-`, `@`, tab or return is prefixed with an apostrophe.

**Deep explanation:** `_safe` is applied to labels in both CSV exports. In the HTML report every label and description goes through `html.escape`.

**Likely follow-up:** And in the web interface itself?

**Follow-up answer:** React escapes text it renders, and no raw HTML injection is used.

**Code reference:** [_safe (exports.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/exports.py#L20)

#### Q59. Do any exports leak hidden values?

*Level: medium*

**Question:** Do any exports leak hidden values?

**Short spoken answer:** The protected CSV contains none. Findings, report and proof bundle contain derived values, and an exact finding is the sensitive value, so they are marked internal.

**Deep explanation:** `published_view` blanks every hidden cell before writing. A test confirms the protected CSV parses back and the bundle's table has no hidden value. Example tables are solver-chosen fillings, not the original data.

**Likely follow-up:** In check mode you never had the real values, so what can leak?

**Follow-up answer:** The inference itself. If the range is a single number, that number is the true value.

**Code reference:** [published_view (serial.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/io/serial.py#L15)

#### Q60. Do you keep or log user tables?

*Level: medium*

**Question:** Do you keep or log user tables?

**Short spoken answer:** No. Requests are processed in memory, the server writes nothing to disk, and request content is not logged. A test checks that nothing from the table appears in logs.

**Deep explanation:** After validation the server clears the `build_system` cache so a table is not retained between requests. The child process exits after each job. Errors from the child never include a traceback.

**Likely follow-up:** Can you guarantee the memory is wiped?

**Follow-up answer:** No. Python cannot securely erase memory, and the operating system may swap. I only claim no deliberate storage or logging.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84), [test_nothing_from_the_table_is_logged (test_api.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/integration/test_api.py#L136)

### Testing questions

#### Q61. How do you know the results are correct?

*Level: easy*

**Question:** How do you know the results are correct?

**Short spoken answer:** Three independent checks: every bound carries a proof checked in exact arithmetic, the bounds match brute-force enumeration on thousands of small tables, and the sample values are fixed golden tests.

**Deep explanation:** `tests/oracle.py` enumerates every integer filling and shares no code with the application. `scripts/crosscheck.py 3000` compared 9,925 hidden cells with no mismatch.

**Likely follow-up:** Small tables only. Why trust large ones?

**Follow-up answer:** The oracle is exponential, so it cannot check large tables. There the certificate and witness check applies to every cell at any size; it does not depend on enumeration.

**Code reference:** [enumerate_tables (oracle.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/oracle.py#L10), [main (crosscheck.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/scripts/crosscheck.py#L19)

#### Q62. What is property-based testing and where do you use it?

*Level: medium*

**Question:** What is property-based testing and where do you use it?

**Short spoken answer:** Instead of hand-picked examples, you state a property and a library generates many inputs. I use Hypothesis to assert that solver bounds equal enumeration, are proven, and contain the true value.

**Deep explanation:** Other properties: hiding more never narrows a range; swapping rows and columns only permutes results; bridges match NetworkX; a cell can move exactly when a residual loop exists; repair plans hold up under a fresh audit.

**Likely follow-up:** What happens when it finds a failure?

**Follow-up answer:** Hypothesis shrinks the input to a small failing case and reports it, which makes debugging much easier.

**Code reference:** [test_bounds_match_enumeration_and_are_proven (test_bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py#L97)

#### Q63. What tests exist and what are the results?

*Level: medium*

**Question:** What tests exist and what are the results?

**Short spoken answer:** 134 backend tests, 24 front-end tests and 7 browser tests all passed on the last run, with 90% line and branch coverage for the backend.

**Deep explanation:** Backend: unit, property and API integration tests. Front end: Vitest with Testing Library. Browser: Playwright against the real server and solver, including layout, contrast and no-outside-request checks at desktop and phone widths. The website for this guide has its own tests.

**Likely follow-up:** What does the coverage number not tell you?

**Follow-up answer:** Coverage shows lines ran, not that assertions are meaningful, and code run in child processes is not counted. Correctness rests on the oracle and proofs.

**Code reference:** [TEST_RESULTS.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/TEST_RESULTS.md), [workflow.spec.ts](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/e2e/workflow.spec.ts)

#### Q64. Do you mock anything?

*Level: medium*

**Question:** Do you mock anything?

**Short spoken answer:** The front-end tests replace the network with responses recorded from the real server. Backend tests use the real solver; two tests deliberately replace one solver method to simulate failure and lies.

**Deep explanation:** Mocks are used to create situations that are hard to produce: a solver that returns nothing, or returns useless multipliers. The point is to prove those never become "verified". Correctness tests are never mocked.

**Likely follow-up:** What is the risk of recorded responses?

**Follow-up answer:** They can drift from the real API. The Playwright tests run against the real server, which would catch a mismatch.

**Code reference:** [test_solver_failure_reports_unverified (test_bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py#L71), [server.ts](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/test/server.ts)

#### Q65. Which edge cases did you test?

*Level: medium*

**Question:** Which edge cases did you test?

**Short spoken answer:** All-zero lines, a single hidden cell, contradictory assumptions, expired time budget, very long graph paths, malformed and oversized input, unreadable proof bundles and formula-like labels.

**Deep explanation:** The important pattern is that each failure has a defined, visible result: an error message or an unverified cell, never a silent pass.

**Likely follow-up:** What is not tested?

**Follow-up answer:** Firefox, Safari, screen readers, real load from many users, and very large tables beyond the benchmark sizes.

**Code reference:** [test_expired_time_budget_reports_unverified (test_bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/properties/test_bounds.py#L64)

#### Q66. Did you follow test-driven development?

*Level: medium*

**Question:** Did you follow test-driven development?

**Short spoken answer:** Tests were written first and seen to fail, then made to pass; the project log notes this for the main features, and every defect found in review was reproduced by a test before its fix.

**Deep explanation:** The implementation log and test results files record commands and outcomes per feature. Regression tests stay in the suite, for example the upload-limit and fraction-parsing tests.

**Likely follow-up:** Show me a test that failed for the right reason.

**Follow-up answer:** The chunked-upload test failed because a request without Content-Length was accepted past the cap; it passed after the middleware counted actual bytes.

**Code reference:** [IMPLEMENTATION_LOG.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/IMPLEMENTATION_LOG.md), [test_size_limit_holds_without_a_declared_length (test_api.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/integration/test_api.py#L152)

#### Q67. Why is an oracle that shares no code important?

*Level: hard*

**Question:** Why is an oracle that shares no code important?

**Short spoken answer:** If the test used the same equation builder as the application, a modelling mistake would appear in both and the test would still pass.

**Deep explanation:** The oracle recomputes remainders from the table itself and walks all fillings with simple pruning. The checker similarly rebuilds the equations in `_equations` instead of importing `build_system`.

**Likely follow-up:** Is it fully independent?

**Follow-up answer:** The oracle's test harness passes it the limits from `build_system` when assumptions are used, so assumption limits are not independently derived in that test. The plain crosscheck script uses only the oracle's own limits.

**Code reference:** [enumerate_tables (oracle.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/oracle.py#L10), [_equations (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L19)

### Deployment questions

#### Q68. Is it deployed?

*Level: easy*

**Question:** Is it deployed?

**Short spoken answer:** No hosted instance is running. There is a Dockerfile that is built and smoke-tested in CI, and a Render blueprint for a small public demo that has not been applied.

**Deep explanation:** Deploying needs a hosting account. After deployment `scripts/smoke.sh` can check the address: health, page, parse, audit and that exactly one exact leak is found in the sample.

**Likely follow-up:** Why should I believe it would work in a container?

**Follow-up answer:** The CI `docker` job builds the image, runs it in demo mode and runs the smoke script against it.

**Code reference:** [render.yaml](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/render.yaml), [smoke.sh](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/scripts/smoke.sh)

#### Q69. Explain your Dockerfile.

*Level: medium*

**Question:** Explain your Dockerfile.

**Short spoken answer:** Two stages: a Node image builds the front end, then a slim Python image installs the backend and copies the built files. It runs as a non-root user with a health check.

**Deep explanation:** Multi-stage keeps Node and build tools out of the final image. `CELLGUARD_HOST=0.0.0.0` is set inside the container; samples and static paths are set by environment variables.

**Likely follow-up:** Why copy `package.json` before the rest of the front end?

**Follow-up answer:** Docker caches layers. Dependencies are reinstalled only when the lock file changes, not on every source edit.

**Code reference:** [Dockerfile](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/Dockerfile)

#### Q70. Which environment variables configure it?

*Level: medium*

**Question:** Which environment variables configure it?

**Short spoken answer:** `PORT`, `CELLGUARD_HOST`, `CELLGUARD_MAX_SIDE`, `CELLGUARD_TIME_BUDGET`, `CELLGUARD_MAX_JOBS`, `CELLGUARD_DEMO`, plus `CELLGUARD_SAMPLES` and `CELLGUARD_STATIC` for file locations.

**Deep explanation:** Defaults suit a local run: host 127.0.0.1, port 8000, 50 per side, 60 seconds, 2 jobs. The demo blueprint lowers side to 20 and jobs to 1. There are no secrets.

**Likely follow-up:** What fails if `frontend/dist` is missing?

**Follow-up answer:** The API still works but `/` returns not found, because the static mount is added only if the folder exists.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84), [main (__main__.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/__main__.py#L8)

#### Q71. What deployment failures would you expect?

*Level: medium*

**Question:** What deployment failures would you expect?

**Short spoken answer:** Binding to localhost inside a container, wrong port, front end not built, out of memory on small plans, and cold starts on free hosting.

**Deep explanation:** The image sets host 0.0.0.0 and reads `PORT`. The health endpoint lets the platform detect a dead instance. Each job spawns a process that imports the solver, so memory per concurrent job matters.

**Likely follow-up:** How would you debug a failing health check?

**Follow-up answer:** Check the logs for the start-up line, confirm the port and host, then call `/api/health` from inside the container.

**Code reference:** [Dockerfile](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/Dockerfile), [render.yaml](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/render.yaml)

### Git and CI questions

#### Q72. Describe your CI pipeline.

*Level: easy*

**Question:** Describe your CI pipeline.

**Short spoken answer:** GitHub Actions with four jobs: backend (lint, type check, tests on Ubuntu and Windows), frontend (lint, type check, tests, build), browser (Playwright) and docker (build and smoke test).

**Deep explanation:** It runs on pushes to main and on pull requests, with read-only repository permission. Browser and docker jobs wait for backend and frontend. There is no automatic deployment step.

**Likely follow-up:** Why test on Windows too?

**Follow-up answer:** Process and pipe behaviour differs. A Windows-only `BrokenPipeError` on a finished child process had to be handled.

**Code reference:** [ci.yml](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/.github/workflows/ci.yml), [stream (worker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py#L30)

#### Q73. How is the Git history organised?

*Level: easy*

**Question:** How is the Git history organised?

**Short spoken answer:** A single `main` branch with one commit per feature using prefixes such as `feat`, `fix`, `build`, `docs` and `style`, each followed by a small commit recording the verification.

**Deep explanation:** History is linear and was never force-pushed. Secrets and build output are ignored, and a test checks the ignore rules.

**Likely follow-up:** You worked alone on main. How would you work in a team?

**Follow-up answer:** Short feature branches, pull requests with review, CI required before merge, and protected main.

**Code reference:** [test_git_ignores_secrets_and_build_output (test_repo_hygiene.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/tests/unit/test_repo_hygiene.py#L18)

#### Q74. What is the difference between CI and CD, and which do you have?

*Level: medium*

**Question:** What is the difference between CI and CD, and which do you have?

**Short spoken answer:** CI automatically builds and tests each change. CD automatically delivers or deploys what passed. CellGuard has CI; it has no continuous deployment.

**Deep explanation:** Adding CD would mean publishing the container image or triggering the host after all jobs pass, with the deploy credential held as a repository secret.

**Likely follow-up:** What gate would you add before deploying?

**Follow-up answer:** The smoke script against the new instance, with rollback to the previous image if it fails.

**Code reference:** [ci.yml](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/.github/workflows/ci.yml)

### Performance questions

#### Q75. How fast is it?

*Level: medium*

**Question:** How fast is it?

**Short spoken answer:** On my laptop a full audit took 0.04 s for 10×10, 0.28 s for 20×20 and 5.07 s for a 50×50 table with 528 hidden cells.

**Deep explanation:** These time the audit function: bounds, certificates, witnesses and checks, best of three, on random tables. They do not include HTTP or process start-up.

**Likely follow-up:** Where does the time go for large tables?

**Follow-up answer:** Two LP solves and two checks per hidden cell, and each check walks the equations. I have not profiled the split, so I would profile before optimising.

**Code reference:** [table (benchmark.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/scripts/benchmark.py#L12)

#### Q76. What is the complexity of an audit?

*Level: hard*

**Question:** What is the complexity of an audit?

**Short spoken answer:** Roughly $2n$ LP solves for $n$ hidden cells, plus graph work that is linear per cell. $n$ is at most 2,500.

**Deep explanation:** Bridge finding is $O(V+E)$ once. The residual-loop search is $O(V+E)$ per cell, so $O(n^2)$ overall. Each certificate check is linear in the size of the equations. Simplex has no useful worst-case bound but is fast in practice on network matrices.

**Likely follow-up:** How would you speed it up?

**Follow-up answer:** Solve components separately, reuse solutions that already attain another cell's extreme, or replace the LP with a network-flow method. Each must keep the same verification.

**Code reference:** [audit (audit.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/audit.py#L42)

#### Q77. Where do you cache and why?

*Level: medium*

**Question:** Where do you cache and why?

**Short spoken answer:** `build_system` and the checker's `_equations` use small LRU caches, because one audit asks for the same system many times.

**Deep explanation:** Both are pure functions of immutable inputs, which makes caching safe. The size is 4. In the web process the model cache is cleared after validation so tables are not retained.

**Likely follow-up:** What is the risk of `lru_cache` with mutable results?

**Follow-up answer:** A caller could modify the returned dictionary and corrupt later calls. The checker's comment notes that callers never modify it; a stricter design would return read-only mappings.

**Code reference:** [_equations (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L19)

### Scalability questions

#### Q78. What happens with 10 times more users?

*Level: hard*

**Question:** What happens with 10 times more users?

**Short spoken answer:** Each audit uses a CPU process, and only two run at once by default, so most users would get "server is busy". I would add a queue and more worker instances.

**Deep explanation:** The server is stateless, so instances can be added behind a load balancer. The concurrency counter is per process. A job queue with workers would give fair waiting; caching by input hash would help repeated samples but stores user data.

**Likely follow-up:** What breaks first?

**Follow-up answer:** CPU and memory from concurrent solver processes, then repair requests, which solve many times.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84)

#### Q79. How would you support 1,000 × 1,000 tables?

*Level: hard*

**Question:** How would you support 1,000 × 1,000 tables?

**Short spoken answer:** I would not by raising a limit. Up to a million unknowns needs a different pipeline: decompose by components, use network-flow algorithms, verify incrementally and show results in pages.

**Deep explanation:** Today the whole table is JSON in one request, results are held in the browser and the grid is a plain HTML table. All three would need redesign.

**Likely follow-up:** Which single change gives the most?

**Follow-up answer:** Replacing per-cell LP solves with flow computations on each connected block, since that dominates the work.

**Code reference:** [Table (table.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/domain/table.py#L23)

#### Q80. Is the concurrency counter safe without a lock?

*Level: medium*

**Question:** Is the concurrency counter safe without a lock?

**Short spoken answer:** Yes in this design: it is changed only on the single asyncio event loop, with no `await` between the check and the increment.

**Deep explanation:** With several uvicorn workers each has its own counter, so the limit becomes per worker. A shared limit would need an external store or a queue.

**Likely follow-up:** What if a request is cancelled mid-run?

**Follow-up answer:** The `finally` block decrements the counter and the child is killed, so a cancel does not leak a slot.

**Code reference:** [create_app (app.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/app.py#L84)

### Limitations questions

#### Q81. What are the main limitations?

*Level: easy*

**Question:** What are the main limitations?

**Short spoken answer:** Only two-way tables with all totals; no protection against outside knowledge or other releases; heuristic repair; no authentication; and no hosted deployment.

**Deep explanation:** Also untested on Firefox, Safari and screen readers, no URL routing (refresh loses work), and audits stop at the time budget.

**Likely follow-up:** Which would you fix first?

**Follow-up answer:** It depends on the user. For real use I would first handle linked releases, because that is where "no disclosure detected" can mislead most.

**Code reference:** [KNOWN_LIMITATIONS.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/KNOWN_LIMITATIONS.md)

#### Q82. Is this differential privacy?

*Level: hard*

**Question:** Is this differential privacy?

**Short spoken answer:** No. Differential privacy adds calibrated randomness and bounds what any output reveals about one person. CellGuard does exact inference on suppressed tables and adds no noise.

**Deep explanation:** Suppression protects only against the modelled inference. It offers no formal guarantee against auxiliary information.

**Likely follow-up:** Why not just use differential privacy then?

**Follow-up answer:** It changes the published numbers and needs a privacy budget. Many publishers need exact published counts, so they suppress; they need to audit that.

**Code reference:** [KNOWN_LIMITATIONS.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/KNOWN_LIMITATIONS.md)

#### Q83. Two releases of the same data: what happens?

*Level: hard*

**Question:** Two releases of the same data: what happens?

**Short spoken answer:** CellGuard audits each table alone, so it can miss that subtracting one release from another reveals a count.

**Deep explanation:** Handling it means adding the linked tables' equations into one system. The matrix may then stop being totally unimodular, so integer programming would be needed.

**Likely follow-up:** How would you at least warn users?

**Follow-up answer:** The interface already states that other releases can reveal more. A further step would be to accept a second table and check overlapping categories.

**Code reference:** [KNOWN_LIMITATIONS.md](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/docs/KNOWN_LIMITATIONS.md)

### Scenarios questions

#### Q84. A publisher says "every row has at least two blanks, so we are safe". What do you say?

*Level: medium*

**Question:** A publisher says "every row has at least two blanks, so we are safe". What do you say?

**Short spoken answer:** That is not sufficient. I would show the sample table: it follows that rule and one cell is still exactly recoverable.

**Deep explanation:** The two-blank rule stops single-line subtraction only. Combining lines can cancel whole blocks. The audit checks the whole pattern.

**Likely follow-up:** They say the reader would not bother.

**Follow-up answer:** The arithmetic is four subtractions, and the value was hidden precisely because it matters. The decision is theirs, but it should be made knowing the value is public.

**Code reference:** [reference_4x4.csv](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/samples/reference_4x4.csv)

#### Q85. A leak is found in a table that is already online. What would you do?

*Level: medium*

**Question:** A leak is found in a table that is already online. What would you do?

**Short spoken answer:** Say plainly that hiding more now cannot withdraw it, inform the data owner, and fix the process for future releases.

**Deep explanation:** The repair screen shows this warning in check mode. Changing a later release can even create a new leak by comparison with the old one.

**Likely follow-up:** Can your tool check that comparison?

**Follow-up answer:** Not today. It audits one table at a time, which I would state clearly.

**Code reference:** [RepairPanel (RepairPanel.tsx)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/frontend/src/components/RepairPanel.tsx#L21)

#### Q86. A user reports that the audit says "unverified". How do you investigate?

*Level: medium*

**Question:** A user reports that the audit says "unverified". How do you investigate?

**Short spoken answer:** Unverified means a certificate or witness failed or time ran out. I check the table size and time budget, then reproduce it in a test with the same pattern.

**Deep explanation:** In code, `_side` returns `None` if the solver is not optimal within the deadline or a check fails. I would log which of these happened, without logging table values.

**Likely follow-up:** Would you relax the check to make it pass?

**Follow-up answer:** Never. An unverified cell is honest; a wrong verified cell is harmful.

**Code reference:** [_side (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L91)

#### Q87. The solver dependency fails to install on a server. What is the impact?

*Level: medium*

**Question:** The solver dependency fails to install on a server. What is the impact?

**Short spoken answer:** The application cannot calculate anything, so it should fail at deployment, not at first use. The container build and smoke test would catch it.

**Deep explanation:** Versions are pinned in `pyproject.toml`. At run time a child that crashes produces "The calculation failed", and the web server stays up.

**Likely follow-up:** Would a fallback solver help?

**Follow-up answer:** The checker makes a second solver safe to add, but it is extra code to maintain. I would rather fail loudly.

**Code reference:** [pyproject.toml](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/pyproject.toml), [_child (worker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/api/worker.py#L18)

### Hard follow-ups questions

#### Q88. "Your witness comes from rounding floating-point numbers. So it is not exact."

*Level: hard*

**Question:** "Your witness comes from rounding floating-point numbers. So it is not exact."

**Short spoken answer:** Rounding only proposes a table. The checker then verifies, in integers, that it satisfies every equation and limit and gives the claimed value.

**Deep explanation:** If rounding produced a wrong table, `check_witness` would fail and the cell would be unverified. Correctness does not depend on how the candidate was found.

**Likely follow-up:** Same argument for the duals?

**Follow-up answer:** Yes. Any multipliers give a valid bound by arithmetic alone; poor ones give a weak bound that does not match the witness.

**Code reference:** [check_witness (checker.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/checker.py#L92)

#### Q89. "Your checker is in the same codebase. How is that independent verification?"

*Level: hard*

**Question:** "Your checker is in the same codebase. How is that independent verification?"

**Short spoken answer:** It is independent of the solver and of the model-building code, not of me. It rebuilds the equations itself and uses only exact arithmetic.

**Deep explanation:** A third party can reimplement the check from the bundle with a few dozen lines, because the formula is elementary. That is what gives the bundle its value.

**Likely follow-up:** What would make it stronger?

**Follow-up answer:** A second checker written by someone else, in another language, run in CI on the same bundles.

**Code reference:** [verify_bundle (bundle.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/bundle.py#L54)

#### Q90. "A valid proof bundle. So the published table is safe?"

*Level: hard*

**Question:** "A valid proof bundle. So the published table is safe?"

**Short spoken answer:** No. Valid means the stated bounds are correct for the table and assumptions inside the bundle. It says nothing about safety, and the bundle's table must match what was published.

**Deep explanation:** A bundle with exact disclosures verifies perfectly. Verification is about truth of the bounds, classification is a separate step.

**Likely follow-up:** Could someone forge a valid bundle for a different table?

**Follow-up answer:** Yes: it would be a correct proof about that other table. The bundle is not signed, so compare its figures with the publication.

**Code reference:** [verify_bundle (bundle.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/verify/bundle.py#L54)

#### Q91. "Total unimodularity means you did not need certificates at all."

*Level: hard*

**Question:** "Total unimodularity means you did not need certificates at all."

**Short spoken answer:** The theorem says the true LP optimum is integral. It does not say a floating-point program, or my code, computed it correctly.

**Deep explanation:** Certificates check the particular run. They also give the user a readable reason and let someone without a solver confirm the result.

**Likely follow-up:** What is the cost of certificates?

**Follow-up answer:** Extra time per cell and more data to transfer. For an audit tool that trade is worthwhile.

**Code reference:** [_side (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L91)

#### Q92. "Intervals are wide, so the individual is protected."

*Level: hard*

**Question:** "Intervals are wide, so the individual is protected."

**Short spoken answer:** Not necessarily. A wide interval says several values are consistent, not that they are equally likely. Outside knowledge can make one value very likely.

**Deep explanation:** The required width is a policy choice by the publisher. A range of 0 to 16 meets width 5, but it is not a probability statement.

**Likely follow-up:** What measure would you add?

**Follow-up answer:** Distribution-aware measures need assumptions about how likely each table is, which I do not have. I would keep the honest interval and warn.

**Code reference:** [classify (status.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/classify/status.py#L13)

#### Q93. "Your greedy repair could hide far more than needed."

*Level: hard*

**Question:** "Your greedy repair could hide far more than needed."

**Short spoken answer:** Yes, it can. It prefers cheap loops and then drops additions that turn out unnecessary, but it gives no optimality bound.

**Deep explanation:** The pruning pass tries removing added cells from the largest value down, keeping a removal only if every protected cell stays wide enough.

**Likely follow-up:** How would you measure the gap?

**Follow-up answer:** On small tables, try all subsets to find the true minimum cost and compare. I have not run that experiment, so I cannot quote a ratio.

**Code reference:** [suggest (search.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/repair/search.py#L113)

#### Q94. "What did you personally find hardest to get right?"

*Level: hard*

**Question:** "What did you personally find hardest to get right?"

**Short spoken answer:** Choose a real one you can explain, for example trusting nothing from the solver: getting the sign of the duals right for upper bounds and checking every answer exactly.

**Deep explanation:** HiGHS only minimises here, so maximisation negates the cost and the duals must be negated back. A wrong sign gives a certificate that fails, which the checker exposes immediately.

**Likely follow-up:** How did you know the sign was right?

**Follow-up answer:** The golden certificates and property tests only pass when every bound is proven; a wrong sign would leave cells unverified.

**Code reference:** [_Model (bounds.py)](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L50)


## 12. Software engineering fundamentals

Common fresher questions, each tied to CellGuard where there is an honest connection. CellGuard is
written in Python and TypeScript. **It contains no Java**, so do not claim Java experience from it.

### 12.1 Object-oriented programming

| Question | Short answer | Link to CellGuard |
|---|---|---|
| What are the four pillars? | Encapsulation hides state behind methods; abstraction exposes what, not how; inheritance reuses and specialises; polymorphism lets one call behave differently by type. | `_Model` encapsulates the HiGHS object. |
| Composition or inheritance? | Prefer composition: fewer hidden couplings, easier to change. Use inheritance for a true "is a". | The code composes small functions and dataclasses; `ParseError` inherits `ValueError`. |
| What is SOLID? | Single responsibility, open–closed, Liskov substitution, interface segregation, dependency inversion. | Single responsibility: the checker only checks. |
| What is immutability good for? | No surprise changes, safe to share and cache. | Frozen dataclasses make `lru_cache` safe. |
| Do you need classes everywhere? | No. Pure functions are often simpler. | Most backend logic is functions over data. |

### 12.2 Java fundamentals

| Question | Short answer |
|---|---|
| `==` or `equals()`? | `==` compares references for objects; `equals` compares content if overridden. Override `hashCode` with it. |
| Abstract class or interface? | An abstract class can hold state and constructors and is singly inherited; a class can implement many interfaces, which may have default methods. |
| `final`, `finally`, `finalize`? | Constant or non-overridable; block that always runs after try; a deprecated cleanup hook. |
| Is Java pass-by-reference? | No. It is pass-by-value; for objects the value is a reference. |
| String immutability? | Enables pooling, safe sharing and stable hash codes; build strings with `StringBuilder`. |
| Checked or unchecked exceptions? | Checked must be declared or caught; unchecked extend `RuntimeException`. |

### 12.3 Collections, arrays, strings and hash maps

| Question | Short answer | Link |
|---|---|---|
| `ArrayList` or `LinkedList`? | ArrayList: $O(1)$ index, amortised $O(1)$ append. LinkedList: $O(1)$ insert at a known node, poor locality. | Python lists are dynamic arrays. |
| How does a hash map work? | A hash picks a bucket; collisions are chained or probed; resizing keeps average $O(1)$, worst $O(n)$. Java turns long chains into trees. | `position` maps cell to variable index. |
| Why must keys be immutable? | A changed key hashes elsewhere and is lost. | Tuples are used as keys. |
| `HashMap` or `ConcurrentHashMap`? | The first is not thread-safe; the second allows concurrent access with fine-grained locking. | |
| Array search and insert costs? | Index $O(1)$, search $O(n)$, binary search $O(\log n)$ if sorted, insert in middle $O(n)$. | |
| Check two strings are anagrams? | Count characters in a map, $O(n)$; or sort, $O(n\log n)$. | |

### 12.4 Exception handling

| Question | Short answer | Link |
|---|---|---|
| Good exception practice? | Catch what you can handle, keep the message useful, never swallow silently, clean up in `finally`. | `stream` kills the process in `finally`. |
| When is catching everything acceptable? | At a boundary that must not leak details. | The child process returns "The calculation failed" without a traceback, which could contain table data. |
| Error or status value? | Exceptions for failure to do the job; values for expected outcomes. | `check_certificate` returns a list of problems; infeasibility raises. |

### 12.5 Multithreading, processes and deadlocks

| Question | Short answer | Link |
|---|---|---|
| Process or thread? | Processes have separate memory; threads share it, cheaper but need synchronisation. | One process per audit. |
| What is the GIL? | A lock in CPython so only one thread runs Python bytecode at a time; CPU work scales with processes. Free-threaded builds exist in newer versions. | A reason to use processes. |
| Concurrency or parallelism? | Dealing with many tasks by interleaving, against running them at the same instant. | asyncio interleaves; solver processes run in parallel. |
| Race condition? | A result depending on timing of unsynchronised access. | The UI ignores updates from a superseded audit run. |
| Four deadlock conditions? | Mutual exclusion, hold and wait, no preemption, circular wait. Break any one. | A pipe whose reader stops can block a writer; the server kills the child. |
| `synchronized` and `volatile` (Java)? | `synchronized` gives mutual exclusion and visibility; `volatile` gives visibility and ordering, not atomic compound updates. | |
| What is a thread pool? | Reused workers with a queue, to bound and cheapen concurrency. | CellGuard bounds jobs with a counter instead. |

### 12.6 JVM and memory management

| Question | Short answer |
|---|---|
| JDK, JRE, JVM? | Tools to build; runtime to run; the machine that executes bytecode. |
| Stack or heap? | Stack: per-thread frames and locals. Heap: shared objects, garbage collected. |
| How does garbage collection work? | Finds objects unreachable from roots; generational collectors assume most objects die young. |
| Class loading and JIT? | Classes load on demand through loaders; hot code is compiled to machine code at run time. |
| How does CPython free memory? | Reference counting plus a cycle collector. |
| Virtual memory and paging? | Each process sees its own address space; pages move between RAM and disk. Thrashing is constant paging. |

### 12.7 Trees, graphs, sorting, searching and complexity

| Question | Short answer | Link |
|---|---|---|
| BFS or DFS? | BFS uses a queue and finds shortest unweighted paths; DFS uses a stack and suits cycles, components, bridges. Both $O(V+E)$. | Both are used. |
| Binary search tree costs? | $O(h)$; $O(\log n)$ if balanced, $O(n)$ if degenerate. | |
| Heap operations? | Insert and pop $O(\log n)$, peek $O(1)$. | Priority queue in Dijkstra. |
| Dijkstra with negative edges? | It can be wrong; use Bellman–Ford. | Costs are non-negative. |
| Quick, merge, heap sort? | Average $O(n\log n)$. Quick: worst $O(n^2)$, in place. Merge: stable, extra space. Heap: in place, not stable. Python uses Timsort. | |
| What does big-O mean? | An upper bound on growth, ignoring constants. | An audit is about $2n$ LP solves. |
| P and NP-hard? | P: solvable in polynomial time. NP-hard: at least as hard as every problem in NP. | General integer programming is NP-hard; TU avoids it. |

### 12.8 DBMS and SQL

CellGuard **has no database**. Say so, then answer from study.

| Question | Short answer |
|---|---|
| Primary and foreign key? | Unique row identifier; a reference to another table's key. |
| Join types? | Inner keeps matches; left keeps all left rows; full keeps both; cross is every pair. |
| `WHERE` or `HAVING`? | Filter rows before grouping, or groups after. |
| Normal forms? | 1NF atomic values; 2NF no partial dependency on a composite key; 3NF no transitive dependency; BCNF every determinant is a key. |
| What is an index? | Usually a B-tree that speeds lookups and ranges at the cost of writes and space. |
| ACID? | Atomicity, consistency, isolation, durability. |
| Isolation problems? | Dirty, non-repeatable and phantom reads; higher levels prevent more, with less concurrency. |
| Second highest salary? | `SELECT MAX(salary) FROM emp WHERE salary < (SELECT MAX(salary) FROM emp);` |
| How would you add a database here? | Store audit metadata and results by user, never raw tables without need; index by owner and date. *(Proposed.)* |

### 12.9 Networks, HTTP and REST

| Question | Short answer | Link |
|---|---|---|
| TCP or UDP? | TCP: connection, ordered, reliable. UDP: no guarantees, low overhead. | HTTP here runs over TCP. |
| What happens when you open a URL? | DNS lookup, TCP connection, TLS handshake for HTTPS, HTTP request, response, rendering. | |
| What is DNS? | Maps names to addresses, resolved through a hierarchy and cached. | |
| HTTP or HTTPS? | HTTPS is HTTP over TLS: encryption, integrity, server identity. | A host or proxy would provide TLS. |
| Safe and idempotent methods? | GET is safe; PUT and DELETE are idempotent; POST is neither. | Audit uses POST to keep data out of URLs. |
| What is REST? | Resources addressed by URLs, standard methods, stateless requests. | Stateless JSON API, though action-style routes rather than pure resources. |
| Common status codes? | 200, 201, 204, 301, 400, 401, 403, 404, 413, 422, 429, 500, 504. | 413, 422, 429, 500, 504 are used. |
| What is CORS? | Browser rules for cross-origin requests. | Not needed: same origin serves page and API. |
| 401 or 403? | Not authenticated, or authenticated but not allowed. | No authentication here. |

### 12.10 Git, CI/CD, Docker and cloud

| Question | Short answer | Link |
|---|---|---|
| Merge or rebase? | Merge keeps history as it happened; rebase replays commits for a linear history. Do not rebase shared commits. | Linear `main`. |
| `reset` or `revert`? | Reset moves a branch; revert adds a commit that undoes. Use revert on shared history. | |
| `fetch` or `pull`? | Fetch downloads; pull downloads and integrates. | |
| Merge conflict? | Both sides changed the same lines: edit, test, commit. | |
| CI or CD? | Build and test each change, then deliver or deploy automatically. | CI only. |
| Image or container? | An image is the template; a container is a running instance. | Two-stage image. |
| Container or virtual machine? | Containers share the host kernel; VMs run their own. | |
| IaaS, PaaS, SaaS? | Rent machines; run your code on a managed platform; use finished software. | Render is PaaS (prepared, not used). |
| Horizontal or vertical scaling? | More instances, or a bigger one. | Stateless server allows horizontal. |

## 13. HR and project defence

Keep answers short, specific and true. Where a question assumes teamwork or a workplace you have not
had, say so and describe what you would do. Never invent an incident.

### 13.1 Tell me about yourself

> "I am a computer science student interested in backend and problem-solving work. My main recent
> project is CellGuard, which checks published tables for hidden values that can be calculated back.
> I enjoy work where I can verify that the answer is right. I am looking for a role where I can
> build software properly and learn from experienced engineers."

Adjust the first sentence to your real degree and year.

### 13.2 Explain your strongest project

Use the [60-second introduction](#1-the-60-second-introduction), then offer: "I can go into the
mathematics, the architecture or the testing."

### 13.3 Why did you choose this project?

> "I wanted a problem where mathematics is necessary, not decoration, and where correctness can be
> checked. Disclosure in tables is a real concern and small enough to build completely."

### 13.4 What was your personal contribution?

Answer from what you actually did. A truthful structure:

> "I chose the problem and set the scope and rules, including that no answer counts unless it is
> verified. I used coding assistance, and I ran it, checked it against the tests and studied how it
> works. I can walk you through any part."

Change or remove any clause that is not true for you, and be ready to open a file and explain it.

### 13.5 What was the most difficult bug?

Choose one from [section 7.1](#71-real-defects-and-fixes) and learn it in full. For example:

> "The proof verifier parsed multipliers with Python's Fraction, which also accepts exponent
> notation, so a crafted file could make it build an enormous number and hang. A review found it. A
> failing test came first, then a strict pattern check and moving verification into a killable
> process. I learnt to validate the shape of input before a library parses it."

Say "we found" or "I found" only as is accurate.

### 13.6 Tell me about a disagreement

> "CellGuard was a solo project, so I have no team disagreement from it. A design tension was
> whether to trust the solver or verify everything; verification cost more code, and I kept it
> because a wrong 'safe' is the worst outcome."

If you have a real example from college, use it instead.

### 13.7 How did you handle a deadline?

> "I break work into pieces that each run and are tested, and do the riskiest first. If time runs
> short, what exists still works, and I cut scope rather than testing."

### 13.8 Your manager gives you a Friday deadline

> "I would confirm what Friday must deliver and why, estimate honestly, and say early if it does not
> fit, with options: a smaller scope, more help or a later date. I would not hide the risk or ship
> something unverified without saying so."

### 13.9 A teammate does not contribute

> "I would talk to them privately first, to find out if they are blocked or unclear, agree small
> concrete tasks and check in. If it continued and threatened the work, I would raise it with the
> lead, describing facts rather than judging them."

### 13.10 Your project fails during a demo

> "Stay calm, say what should happen, and try the sample data once more. If it still fails, I show
> the screenshots in the user manual and the passing tests, explain what I would check, and follow
> up after. CellGuard runs locally, so I avoid depending on the venue network."

Rehearse: start the server before you walk in, and keep the 4×4 sample as your demo.

### 13.11 What did you learn?

> "That a result and a reason to believe it are different things. Separating the solver from the
> checker, and testing against brute force, changed how I think about correctness. I also learnt how
> much hidden trust sits in input handling."

### 13.12 Why should we hire you?

> "I can take a problem from a clear statement to a working, tested system, and I am honest about
> what it does not do. I am a fresher, so I will need guidance on production systems, and I learn by
> verifying rather than assuming."

### 13.13 Strengths and weaknesses

> "Strength: I check my claims, with tests and by being clear about limits. Weakness: I have not yet
> run software for real users at scale, so my instincts about operations are from study. I am
> working on it by learning monitoring and deployment."

Use a weakness that is actually yours.

### 13.14 What would you do differently?

> "I would talk to someone who publishes such tables before building, because rounded totals and
> linked releases may matter more than features I added. I would also add page routes early so work
> survives a refresh."

## 14. Final checklist before an interview

- Say the 60-second introduction aloud twice.
- Derive $(17+14)-(13+15)=3$ on paper without looking.
- Explain why LP gives integers here, in two sentences.
- Write the certificate inequality from memory.
- Draw the architecture from memory.
- Open [`_side`](https://github.com/francisglenpereira/CellGuard/blob/c4d355ecb0df9c7944bbcf20b6aeca8f41e9ecc6/backend/cellguard/solve/bounds.py#L91) and explain every line.
- Run the application and repair the sample once.
- Know three limitations and one proposed improvement for each.
