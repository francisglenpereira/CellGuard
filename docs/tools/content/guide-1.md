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
| Browser | React single-page app | Holds the draft, edits tables, shows results. No server session. | [[frontend/src/App.tsx#App]] |
| FastAPI app | HTTP layer | Body-size cap, strict validation, security headers, static files, job limit. | [[backend/cellguard/api/app.py#create_app]] |
| Solver process | One process per job | Isolates CPU work so it can be killed. | [[backend/cellguard/api/worker.py#stream]] |
| Model | Pure function | Table + assumptions → variables, equations, limits. | [[backend/cellguard/model/system.py#build_system]] |
| HiGHS | Third-party LP solver | Proposes each minimum and maximum. | [[backend/cellguard/solve/bounds.py#_Model]] |
| Checker | Exact arithmetic only | Accepts or rejects every certificate and witness. | [[backend/cellguard/verify/checker.py#check_certificate]] |
| Classify, explain, graph, repair, export | Domain logic | Status, readable arithmetic, bridges and loops, suggestions, files. | [[backend/cellguard/audit.py#audit]] |
| Local storage | Browser only | Optional list of recent audits, off by default. | [[frontend/src/lib/storage.ts#remember]] |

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
| [[backend/cellguard/domain/table.py]] | `Table`, `Issue` and size limits: shared types with no I/O. | Everything | Nothing |
| [[backend/cellguard/domain/config.py]] | `Config`: the attacker model and protection requirement. | API, model, checker | Nothing |
| [[backend/cellguard/domain/proof.py]] | `Certificate`: the proof object. | Solver, checker | Nothing |
| [[backend/cellguard/io/csv_parser.py]] | Strict CSV to `Table`. | `/api/parse` | domain |
| [[backend/cellguard/validation/table_checks.py]] | Structure and totals checks for any input path. | API, jobs | domain |
| [[backend/cellguard/model/system.py]] | Builds `Ax = b` and limits; small-count rule; config checks. | Solver, graph, repair, explain | domain |
| [[backend/cellguard/solve/bounds.py]] | HiGHS calls; turns results into verified bounds. | `audit`, repair, validate | model, checker |
| [[backend/cellguard/verify/checker.py]] | Exact verification, independent of the model code. | Solver, audit, bundle | domain only |
| [[backend/cellguard/verify/bundle.py]] | Re-checks a downloaded proof bundle. | `/api/verify` | checker |
| [[backend/cellguard/classify/status.py]] | The four statuses. | `audit` | Nothing |
| [[backend/cellguard/classify/explain.py]] | Simplifies multipliers and writes the arithmetic. | `audit` | model |
| [[backend/cellguard/graph/analysis.py]] | Bridges, movement loops, cut certificates. | `audit`, repair | domain |
| [[backend/cellguard/audit.py]] | Joins bounds, proofs, status, explanation and graph into one report per cell. | Jobs | all of the above |
| [[backend/cellguard/repair/search.py]] | Heuristic complementary suppression. | Jobs | solver, model |
| [[backend/cellguard/io/exports.py]] | Protected CSV, findings CSV, HTML report, proof bundle. | Jobs | serial |
| [[backend/cellguard/io/serial.py]] | Dictionary forms shared by API and exports; witness deduplication. | Jobs, exports | domain |
| [[backend/cellguard/api/app.py]] | Routes, limits, headers, static files. | Uvicorn | worker, parser, validation |
| [[backend/cellguard/api/schemas.py]] | Strict request models. | app, jobs | domain |
| [[backend/cellguard/api/jobs.py]] | What runs inside the solver process. | worker | audit, repair, exports |
| [[backend/cellguard/api/worker.py]] | Spawns, streams, times out and kills that process. | app | jobs |

### 4.2 Front-end files

| File | Role |
|---|---|
| [[frontend/src/App.tsx]] | Holds the draft and switches between the five views. |
| [[frontend/src/pages/Home.tsx]] | New audit, samples, recent audits. |
| [[frontend/src/pages/Create.tsx]] | Name, description, mode. |
| [[frontend/src/pages/Prepare.tsx]] | Table editor, CSV upload, validation. |
| [[frontend/src/pages/Configure.tsx]] | Sensitive cells and attacker assumptions. |
| [[frontend/src/pages/Results.tsx]] | Runs the audit; tabs; repair state. |
| [[frontend/src/components/DataGrid.tsx]] | Editable grid. |
| [[frontend/src/components/AuditTable.tsx]] | Result grid with statuses. |
| [[frontend/src/components/CellDetail.tsx]] | Proof, equations, example tables. |
| [[frontend/src/components/GraphView.tsx]] | SVG bipartite graph. |
| [[frontend/src/components/RepairPanel.tsx]] | Suggest, accept, reject, undo. |
| [[frontend/src/components/ExportPanel.tsx]] | Downloads and bundle verification. |
| [[frontend/src/lib/draft.ts]] | The draft type and its conversion to a request. |
| [[frontend/src/lib/api.ts]] | All HTTP calls, including the stream reader. |
| [[frontend/src/lib/useAudit.ts]] | Audit run state: running, done, incomplete, cancelled, error. |
| [[frontend/src/lib/storage.ts]] | Opt-in history. |

## 5. Code walkthrough

Read these six pieces closely. Most code questions come back to them.

### 5.1 Building the system

[[backend/cellguard/model/system.py#build_system]]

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

[[backend/cellguard/solve/bounds.py#_side]]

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

[[backend/cellguard/verify/checker.py#certified_bound]]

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

[[backend/cellguard/graph/analysis.py#find_bridges]] is Tarjan's algorithm with an explicit stack.
[[backend/cellguard/graph/analysis.py#bridge_multipliers]] turns a bridge into a ±1 certificate.

### 5.5 Repair

[[backend/cellguard/repair/search.py#suggest]]

1. Find exposed sensitive cells.
2. Hide everything still allowed; cells that are still narrow are **unprotectable**.
3. For each remaining cell, find the cheapest loop and hide its published cells; repeat until wide
   enough.
4. Remove additions that are not needed, then solve once more to report the "after" ranges.

### 5.6 Running and cancelling work

[[backend/cellguard/api/worker.py#stream]] spawns a process, polls a pipe without blocking the
event loop, enforces the deadline, and in `finally` kills the process. The browser side is
[[frontend/src/lib/useAudit.ts#useAudit]].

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
| Unit | [[backend/tests/unit/test_checker.py]] and siblings | Each module's rules, including rejection of altered certificates |
| Property | [[backend/tests/properties/test_bounds.py]] | Bounds equal enumeration and are proven; monotonicity; symmetry |
| Integration | [[backend/tests/integration/test_api.py]] | Real app: upload to re-verify, limits, cancel, no logging |
| UI | [[frontend/src/App.test.tsx]] | Screens, with recorded real responses replacing the network |
| End to end | [[e2e/workflow.spec.ts]], [[e2e/design.spec.ts]] | Full journeys; legibility, contrast and no outside requests |
| Cross-check | [[scripts/crosscheck.py]] | 3,000 random tables against the oracle |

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
[[backend/tests/fixtures_tables.py]]. **Mocking:** only to create failures (a solver that returns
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

[[.github/workflows/ci.yml]]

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
| Container | [[Dockerfile]], two stages, non-root user, health check |
| Hosting | [[render.yaml]] prepared, not applied |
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
