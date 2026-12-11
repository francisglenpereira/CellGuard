# CellGuard — Feasibility and Product Specification

**Phase 1 report · 11 December 2026 · Status: awaiting your approval**

CellGuard is a proof-producing disclosure auditor for published count tables.

No application code has been written, nothing has been installed, and nothing has been committed or pushed.

---

## 1. Executive summary

CellGuard takes a two-way table of counts in which some cells are hidden, works out what an outsider can still calculate about them from the published figures, proves each finding, and helps you hide additional cells before you publish.

It can be built by one undergraduate. The core mathematics is established, the dependencies are free and available for your Python 3.12, and the central example has been checked exhaustively.

It is **not** new mathematics and **not** the first software to do this. Its value is a clear web product with independently verifiable explanations.

## 2. Decision: **GO**, with five conditions

| # | Condition |
|--:|---|
| 1 | The MVP is limited to two-way additive count tables with all totals published. |
| 2 | The claim is "auditable, proof-producing tool", never "novel method" or "guarantees privacy". |
| 3 | Repair is described as a heuristic. No optimality claim. |
| 4 | The free hosted demo has small size limits; full-size use is local. |
| 5 | You confirm the Git identity and licence (section 29) before the first commit. |

## 3. Why CellGuard is useful

Publishers hide small counts to protect people, then print totals. Subtraction can give the hidden number back. Statistical agencies manage this with specialist tools (section 26). A school, hospital department, NGO or student body usually has a spreadsheet and a rule such as "hide values below 5", and no check that the rule worked.

CellGuard answers three questions: *Can a hidden value be recovered? How do you know? What else should I hide?*

**Realistic limit:** real demand among small publishers has not been tested with users. Show the prototype to one person who publishes such tables.

## 4. What you see after starting it

You run one command and open `http://localhost:8000`.

### Home

```
┌─ CellGuard ─────────────────────────────────────────────────┐
│ Find what your published table gives away.                  │
│ Upload counts, mark hidden cells, get proof of any leak.    │
│                                                             │
│  [ New audit ]   [ Load sample project ▾ ]                  │
│                                                             │
│  Recent audits (stored only in this browser; off by default)│
│  How it works · What it does not guarantee                  │
└─────────────────────────────────────────────────────────────┘
```

### New audit

Name, description, table type. The MVP offers one type, *two-way count table*, and one choice of starting point:

- **Prepare to publish:** you have the full counts and decide what to hide.
- **Check a published table:** hidden cells are already blanked and their values are unknown to you.

### Upload and prepare

Upload CSV, load a sample, or type into a grid.

```
Row,   C1, C2, C3, C4, Total
R1,    S,  S,  S,  12, 29
R2,    S,  S,  11, 14, 39
R3,    15, 13, S,  S,  39
R4,    10, 16, S,  S,  40
Total, 38, 44, 27, 38, 147
```

This is the reference sample used throughout this report.

| Entry | Meaning |
|---|---|
| a non-negative integer, including `0` | published count |
| `S` | suppressed |
| `NA` | missing; not supported in the MVP, you must resolve it |
| blank | **error**: you must choose zero or suppressed |

A downloadable template and a realistic example are provided. Errors name the row and column: "Row 2: published cells exceed the row total by 3."

### Configure protection

```
Suppression rule:  hide counts from 1 to [4]      [Apply]  ☐ also hide zeros
Minimum uncertainty (upper − lower): [5]
Attacker knows:    ☐ primary cells are at most 4   ☐ primary cells are at least 1
Sensitive cells:   click cells to mark
```

In plain words: **primary suppression** hides a cell because it is sensitive. **Complementary suppression** hides other cells so that the first one cannot be calculated.

### Results

```
 9 hidden cells · 1 exact disclosure · 0 narrow · 8 no disclosure detected · 0 unverified

        C1       C2       C3        C4      Total
 R1   [0–13]   [1–14]  ■ = 3 !!     12        29
 R2   [0–13]   [1–14]     11        14        39
 R3     15       13     [0–11]    [0–11]      39
 R4     10       16     [2–13]    [1–12]      40
 Tot    38       44       27        38       147

 [Table] [Graph] [Repair] [Export]
```

Every status has a text label and an icon, not colour alone.

### Cell detail (click R1·C3)

```
R1 · C3     Interval [3, 3]     EXACTLY DISCLOSED     Certificate: VERIFIED

Hidden cells in row R1 add to 29 − 12 = 17
Hidden cells in row R2 add to 39 − 25 = 14
Hidden cells in col C1 add to 38 − 25 = 13
Hidden cells in col C2 add to 44 − 29 = 15

(17 + 14) − (13 + 15) = 3

[Show equations] [Show certificate] [Show example tables] [Download proof]
```

For an interval such as [0, 13] it shows two complete example tables, one with the cell at 0 and one at 13. Both match every published total.

### Graph view

Rows on the left, columns on the right, one edge per hidden cell. Bridges are thick and labelled. Clicking an edge opens the same cell detail. Selecting a non-bridge shows a cycle along which values can shift.

```
 R1 ──── C1        R3 ──── C3
  │ ╲   ╱ │         │ ╲   ╱ │
  │  ╳    │         │  ╳    │
 R2 ──── C2        R4 ──── C4
  R1 ═══════════════════ C3     ← bridge
```

### Repair

```
Exposed: R1·C3 (width 0, need 5)
Suggestion 1: also hide R4·C1 (value 10)
  Why: closes the loop R1–C3–R4–C1, so values can shift around it.
  Effect: R1·C3 becomes [0, 16]
[Accept] [Reject and show another]      [Re-audit]
```

Then a side-by-side view of original and repaired tables, with intervals before and after.

If the table was **already published**, the screen says that hiding more cannot withdraw figures that are already out; the suggestion applies to a future release only if the underlying data differ.

### Export

| Output | Format |
|---|---|
| Protected table | CSV (XLSX in version 2) |
| Findings | CSV |
| Audit report with explanations and repair decisions | self-contained HTML, printable to PDF |
| Proof bundle for offline re-verification | JSON |

The protected table contains no hidden values. The report and bundle warn before including anything derived from them, because an exact finding *is* the sensitive value.

## 5. User workflows

```mermaid
flowchart LR
  A[New audit or sample] --> B[Upload or type table]
  B --> C{Valid?}
  C -- no --> B
  C -- yes --> D[Mark hidden and sensitive cells]
  D --> E[Audit]
  E --> F{Sensitive cell exposed?}
  F -- no --> H[Export]
  F -- yes --> G[Review suggestions]
  G --> E
```

1. **Publisher:** full table → apply threshold → audit → accept repairs → re-audit → export protected table.
2. **Reviewer:** published table with `S` → audit → read proofs → export report.
3. **Learner:** load sample → click cells → open graph.

## 6. Screens and interactions

| Screen | Controls | Each control does |
|---|---|---|
| Home | New audit, Load sample, Recent | creates, loads, reopens |
| Create | name, description, mode, Continue | sets audit metadata |
| Prepare | file picker, grid, template, Validate | parses and checks |
| Configure | threshold, width, assumptions, cell toggles, Run | sets the threat model |
| Results | table, tabs, filters, cell click, Cancel | shows findings, stops a run |
| Cell detail | equations, certificate, witnesses, download | shows evidence |
| Graph | edge and vertex click, highlight bridges | shows structure |
| Repair | accept, reject, undo, re-audit | edits the suppression set |
| Export | four download buttons | produces files |

Controls that belong to later versions are not shown at all.

## 7. Mathematical foundations

### 7.1 Model

Let xᵢ be the hidden cells. Each row and column gives one equation: the hidden cells in that line add to (total − published cells). So

**Ax = b, l ≤ x ≤ u, x integer.**

lᵢ is 0, or 1 if the attacker knows it. uᵢ is the smaller of the two line residuals, tightened to 4 (or your threshold) if the attacker knows the cell is primary.

For each hidden cell: **Lᵢ = min xᵢ, Uᵢ = max xᵢ**.

| Result | Meaning |
|---|---|
| Exact disclosure: Lᵢ = Uᵢ | the value can be calculated |
| Narrow: Uᵢ − Lᵢ < required width | the attacker learns too much |
| No disclosure detected | width is sufficient **under this model** |
| Infeasible input | no table matches the figures and assumptions |
| Unsupported | outside the MVP's table type |
| Unverified | timeout, solver failure or certificate failure |

Only "no disclosure detected" is shown as a pass, and only when both bounds are verified. As an information flag, Uᵢ ≤ threshold means the attacker knows the count is small even if not its value.

### 7.2 Why a two-way table is special

A has one column per hidden cell with a 1 in its row equation and a 1 in its column equation. That is the incidence matrix of a bipartite graph, which is **totally unimodular**. With integer b, l and u, every LP vertex is an integer point. So the LP minimum and maximum equal the integer ones.

This does **not** hold in general for linked or three-way tables. Example: x₁+x₂=1, x₂+x₃=1, x₁+x₃+x₄=1, x ≥ 0. The LP allows x₂ ∈ [0.5, 1]; integrality forces x₂ = 1. The MVP rejects such inputs.

### 7.3 Certificates

**Upper bound.** For *any* rational vector y, since Ax = b:

xᵢ = yᵀb + (eᵢ − Aᵀy)ᵀx ≤ yᵀb + Σⱼ max(rⱼlⱼ, rⱼuⱼ), where r = eᵢ − Aᵀy.

**Lower bound:** the same with min and ≥.

Your forms are the special case with l = 0 and no u: if Aᵀy ≥ eᵢ then xᵢ ≤ yᵀb; if Aᵀy ≤ eᵢ then yᵀb ≤ xᵢ. The general form also covers bounds the attacker knows.

The checker uses Python fractions only. It derives A, b, l, u itself from the table, recomputes the bound from y and compares it with the claim. A poor y gives a weaker bound, never a false one.

**Attainment.** A witness table x with Ax = b, l ≤ x ≤ u, integer, and xᵢ equal to the bound. A cell's interval is **verified** only when both bounds have a certificate *and* a witness.

For this table type an integral optimal y with entries −1, 0, 1 exists (it is a minimum cut), which is why explanations can read "add these totals, subtract those". HiGHS may return a shifted equivalent, so the explanation layer normalises it. This normalisation needs its own tests.

### 7.4 Graph view of the same facts

Hidden cells are edges between row and column vertices. Values can shift only around a cycle, alternately up and down.

- If all hidden values are strictly inside their bounds, a cell is fixed exactly when its edge is a **bridge** (Gusfield, *SIAM J. Computing* 17, 1988).
- With zeros or caps, direct each edge by what can still increase or decrease. The cell is fixed when no such directed cycle passes through it.

The attacker's graph does not need the true values: the LP witness supplies a feasible point.

### 7.5 Concept decisions

| Concept | Feature it powers | Scope |
|---|---|---|
| Linear algebra (sparse A, b) | model building, certificate check | MVP |
| Rank, row space, null space | explanation for general linked tables | V2 |
| Linear programming | lower and upper bounds | MVP |
| LP duality | certificates and explanations | MVP |
| Total unimodularity | why LP answers are integer here | MVP |
| Integer programming | linked tables, exact repair | Advanced |
| Bipartite graphs | graph view, repair search | MVP |
| Bridge detection | marks structurally fixed cells | MVP |
| Complementary suppression | repair | MVP |
| Combinatorial optimisation | greedy shortest-cycle repair | MVP; exact in V2 |
| Benders decomposition | optimal repair on large tables | Advanced |

## 8. Correctness analysis

A throwaway script (in a temporary folder, not part of the project) was run with the SciPy HiGHS already present on this machine.

**The 4×4 reference table**

| | C1 | C2 | C3 | C4 | Total |
|---|--:|--:|--:|--:|--:|
| R1 | **8** | **6** | **3** | 12 | 29 |
| R2 | **5** | **9** | 11 | 14 | 39 |
| R3 | 15 | 13 | **7** | **4** | 39 |
| R4 | 10 | 16 | **6** | **8** | 40 |
| Total | 38 | 44 | 27 | 38 | 147 |

Bold cells are hidden. Results:

- Exhaustive enumeration finds **168** integer tables consistent with the publication.
- Intervals in reading order: [0,13], [1,14], [3,3], [0,13], [1,14], [0,11], [0,11], [2,13], [1,12]. Only R1·C3 is exact.
- All 18 bounds have an exact certificate and an integer witness.
- The hand certificate y = +1 on R1, R2 and −1 on C1, C2 satisfies Aᵀy = e exactly for R1·C3, and yᵀb = 3.
- Telling the attacker that R1·C3 is below 5 changes no interval here.
- Hiding any one further cell can repair it in 7 ways; the smallest hidden value is R4·C1 = 10, giving [0,16].

**Random tables:** 600 tables up to 4×4, with zeros and with or without caps of 5, 3,211 hidden cells. LP certificate bounds matched exhaustive enumeration for every lower and upper bound; the directed-cycle test matched exactness for every cell; the bridge test matched wherever its precondition held. No mismatch.

This supports the method. It is not a test of the application, which does not exist.

**Timing** (SciPy, model rebuilt for each LP, 10 LPs sampled and extrapolated, your Ryzen 7 7840HS):

| Table | Hidden cells | Per LP | Estimated full audit |
|---|--:|--:|--:|
| 20×20 | 115 | 4.5 ms | 1.0 s |
| 50×50 | 521 | 8.3 ms | 8.6 s |
| 100×100 | 1,040 | 19.5 ms | 41 s |

These are rough estimates, not benchmarks. Certificate checking is excluded, and `highspy` with warm starts was not measured.

## 9. MVP scope (mandatory)

- Two-way additive count tables up to 50×50 interior cells, all totals published
- CSV import, manual grid entry, downloadable template, sample datasets
- Validation with row and column error messages
- Manual and threshold-based suppression; sensitive-cell marking
- Required width; attacker assumptions "primary ≤ k−1" and "primary ≥ 1"
- Sparse model; LP lower and upper bounds
- Certificates, witnesses and exact verification
- Exact and narrow disclosure classification
- Plain-language explanation and graph view with bridges
- Greedy repair with accept, reject, undo, re-audit and before/after view
- Export: CSV, HTML report, JSON proof bundle
- Web interface and REST API
- Unit, integration, property and browser tests; CI; Docker; documentation

## 10. Future features

**Version 2:** XLSX import and export; several linked publications and differencing; arbitrary per-cell attacker bounds; hidden or rounded totals; better repair (exact MILP on small tables); rank-based explanations; larger tables.

**Advanced research:** integer-only bounds for general tables; certified branch-and-bound; Benders decomposition; hierarchical and multidimensional tables.

## 11. Explicit exclusions from the MVP

Excel; individual-level records; magnitude tables (sums of money) and dominance rules; percentages; subtotals and hierarchies; linked or three-way tables; missing values; hidden totals; rounding or noise; differential privacy; optimal repair; PDF or image extraction; user accounts; a server database; collaboration; mobile app; AI features.

## 12. Architecture

A modular monolith: one FastAPI process serving both the API and the built React files. The server keeps **no state** between requests.

```mermaid
flowchart TB
  UI[React app in browser<br/>holds table and decisions] -->|JSON or CSV| API[FastAPI]
  API --> V[Parser and validator]
  V --> M[Model builder]
  M --> W[Solver worker process]
  W --> LP[HiGHS bounds]
  LP --> CHK[Exact checker<br/>imports no solver code]
  CHK --> CLS[Classifier and explainer]
  CLS -->|results streamed per cell| UI
  M --> G[Graph analysis]
  M --> R[Repair search]
```

### Backend and engine structure

```
backend/cellguard/
  domain/      table, config, finding types (pure, no I/O)
  io/          csv parsing, exports
  validation/
  model/       A, b, bounds
  solve/       HiGHS adapter
  verify/      exact certificate and witness checker
  graph/       bridges, cycles
  classify/    statuses and explanations
  repair/
  api/         routes and schemas
```

Rules: `verify/` imports only `domain/` and the standard library plus the model builder's output format; it never imports HiGHS. The checker rebuilds the equations from the table itself, so a model-builder bug cannot certify itself. A test enforces the import rule.

### Frontend structure

`pages/` (home, create, prepare, configure, results, repair, export), `components/` (table grid, cell detail, SVG graph), `api/` (typed client), `state/` (audit draft). No analytics or third-party calls.

### Database

None. Recent audits are an opt-in feature in the browser's IndexedDB, storing name and date unless you choose to keep the table.

### API

| Method and path | Purpose |
|---|---|
| `GET /api/health` | liveness and version |
| `GET /api/samples` | sample projects and template |
| `POST /api/parse` | CSV → table and parse errors |
| `POST /api/validate` | table → consistency and feasibility |
| `POST /api/audit` | table + config → streamed findings |
| `POST /api/repair` | table + config + rejected cells → suggestions |
| `POST /api/verify` | proof bundle → verification result |
| `POST /api/export/{kind}` | table, report or findings file |

### Request flow and responsiveness

Browser → size and type limits → parse → validate → model → solver in a separate process → exact check → each cell's result streamed back. The page shows progress and a Cancel button. A per-request time budget applies; cells not finished are reported **Unverified**. The separate process keeps the server responsive and can be stopped if stuck.

### Test architecture

`tests/unit`, `tests/integration` (API), `tests/properties` (Hypothesis with a brute-force oracle), `tests/fixtures` (golden tables), `frontend/src/**/*.test.tsx`, `e2e/` (Playwright).

### Deployment architecture

Multi-stage Docker: Node builds the frontend; a Python 3.12 slim image runs the API and serves it. One container, no volume, no secrets.

## 13. Technology selection

| Decision | Choice | Rejected and why |
|---|---|---|
| Solver | `highspy` | `scipy.optimize.linprog` works and exposes duals but rebuilds each model and adds a large dependency; commercial solvers are paid; a hand-written simplex is a numerics project of its own |
| Bridges | own iterative Tarjan, with NetworkX as test oracle | NetworkX at runtime is easier but leaves nothing of yours to explain; recursion would overflow on large graphs |
| Verification | exact fractions | floating-point tolerance cannot be called a proof |
| Web | FastAPI + React + TypeScript + Vite | Streamlit and Gradio are quicker but limit the grid, graph and repair interactions and look like demos |
| Graph drawing | hand-written SVG | a bipartite layout needs no D3 |
| Storage | none | nothing needs it |

**Why this architecture:** the problem is one computation on one small input. A stateless single service is the least code that gives a real web product, protects data and deploys on a free tier.

An alternative engine, integer max-flow, would solve two-way tables without floating point. I recommend **keeping LP as the engine**, as you specified, because it extends to linked tables and its duals give the certificates. Max-flow can serve as an extra test oracle later.

## 14. Dependencies and licences

Versions and licence fields read from PyPI and npm on 11 December 2026. "Windows" means a compatible wheel or JavaScript package exists; nothing was installed.

| Dependency | Purpose | Licence | Compatibility | Risk |
|---|---|---|---|---|
| highspy 1.16.1 | LP solving | MIT | cp312 win64 wheel | released 2 December 2026; pin it |
| numpy 2.5.5 | highspy arrays | BSD-3-Clause and others | needs Python ≥3.12 | low |
| FastAPI 0.167.0 | API | MIT | ≥3.11 | pre-1.0, releases often; pin |
| uvicorn 0.56.0 | server | BSD-3-Clause | ok | low |
| pydantic 2.14.4 | schemas | MIT | ok | low |
| python-multipart 0.0.34 | uploads | Apache-2.0 | ok | low |
| pytest 9.2.0, pytest-cov 7.1.0 | tests | MIT | ok | low |
| hypothesis 6.173.0 | property tests | MPL-2.0 | ok | test-only |
| httpx 0.29.0 | API tests | BSD-3-Clause | ok | low |
| networkx 3.7 | test oracle | BSD-3-Clause | ok | test-only |
| ruff 0.17.7, mypy 2.4.1 | lint, types | MIT | ok | low |
| React 19.3.1 | interface | MIT | Node 24 ok | low |
| TypeScript **6.0.x** | types | Apache-2.0 | ok | **do not use 7.0.2 yet:** typescript-eslint 8.75.0 accepts `<6.1.0` |
| Vite 8.4.2, Vitest 5.1.2 | build, tests | MIT | Node 24 ok | low |
| Testing Library 16.3.3 | component tests | MIT | ok | low |
| Playwright 1.66.0 | browser tests | Apache-2.0 | Node ≥20 | downloads browsers (large) |
| ESLint 10.16.0 | lint | MIT | Node 24 ok | check plugin support |

Optional later: openpyxl 3.1.5 (MIT) for XLSX.

No dependency requires payment or proprietary software. Docker Desktop is free for personal and educational use under Docker's own terms, which you should check; the project runs without it locally. Transitive licences will be listed by a licence report in Phase 2.

**Data:** the synthetic samples are your own. The [UCI Adult dataset](https://archive.ics.uci.edu/dataset/2/adult) is CC BY 4.0 and needs attribution if aggregated tables from it are included.

## 15. Windows environment inspection

| Item | Found |
|---|---|
| OS | Windows 11 Home Single Language, build 26300, 64-bit |
| CPU, RAM | Ryzen 7 7840HS, 8 cores / 16 threads; 15.3 GB |
| Free disk (C:) | 427 GB |
| Python | 3.14.3 (default on PATH), 3.13, **3.12.4**; `venv` works |
| Node, npm | 24.13.1, 11.8.0 |
| Git | 2.50.1 |
| GitHub CLI | **not installed** (not required) |
| Docker | client 29.9.2 installed; **engine not running** |
| uv, pnpm | not installed (not required) |
| VS Code, WSL launcher | present (WSL distributions not checked) |
| Long paths | enabled |
| Registries | PyPI and npm reachable |
| `C:\Users\franc\Projects` | exists, holds `SilentGuardian` |
| `...\Projects\CellGuard` | did not exist; this report created `CellGuard\docs\` only |
| Previous research | `Desktop\Math_Proj\reports\` |

Notes for Phase 2: the default `python` is 3.14, so the virtual environment must be created with `py -3.12`. Git's global default branch is `master` and `core.autocrlf` is `true`; the repository will use `main` locally and a `.gitattributes` for line endings. No global setting will be changed.

## 16. GitHub inspection

| Question | Answer |
|---|---|
| Exists? | yes, `francisglenpereira/CellGuard`, public, created 11 December 2026 |
| Accessible? | yes |
| Empty? | yes: size 0, no refs |
| Branches, commits | none; default branch name `main` |
| Licence | none set |
| Authentication | Git Credential Manager has a stored credential for user `francisglenpereira` |
| Push permission | a dry-run push over that credential was accepted and changed nothing; the first real push is the final proof |
| Local remote | none yet; the project folder is not a Git repository |
| Git identity | the configured global identity of the repository owner |

No access problem needs fixing. Because the repository is public, the commit email will be visible. GitHub offers a private `noreply` address (GitHub → Settings → Emails) if you prefer.

## 17. Risks

| Risk | Likelihood | Effect | Response |
|---|---|---|---|
| Repair is harder than it looks | high | weak suggestions | cycle-based search (single-cell greedy fails when a cycle needs three new cells); re-audit proves the result; say "no repair found" honestly |
| A cell cannot be protected at all | medium | confusing loop | first test with every interior cell hidden; if still too narrow, advise merging categories |
| Messy real spreadsheets | high | time sink | strict template in MVP |
| Explanations unreadable for large certificates | medium | weak product | group terms; collapse; keep full certificate downloadable |
| Dual normalisation bug | medium | confusing proof | checker validates the displayed certificate itself |
| Slow on free hosting | high | poor demo | small hosted limits; local demo |
| Scope creep | high | unfinished project | MVP list is fixed; changes need your approval |
| Overclaiming in interview | medium | lost credibility | sections 26 and 27 |
| Name clash | certain | search confusion | an unrelated [iOS security app is also called CellGuard](https://cellguard.seemoo.tu-darmstadt.de/); keep the name with a clear subtitle, or rename now |
| Your time and exams | unknown | delay | milestones each leave a working state |

## 18. Security and data handling

**Threat model for the audit.** The attacker knows the published figures, the table structure, that values are non-negative integers, and any assumption you tick. The attacker is **not** assumed to have other data sources, other releases, or knowledge of the repair algorithm. A repair algorithm known to the attacker can itself leak information; the report says so.

CellGuard provides no differential privacy and no formal privacy guarantee.

**Handling uploads**

- No database; nothing written to disk by the application; CSV capped at 256 KB (to stay below the web framework's spill-to-disk size, to be verified by test)
- Request bodies, cell values and labels never logged; error messages cite positions
- Limits on size, rows, columns, digits and run time; a limit on concurrent audits
- UTF-8 CSV only; spreadsheet formula injection neutralised on export; labels escaped in HTML
- No third-party calls, fonts or trackers
- The hosted demo shows: "Public demo. Use sample or synthetic data only." Sensitive tables belong on a local run, where data never leaves your machine.

## 19. Unit-testing strategy

| Module | Examples |
|---|---|
| Parsing | `S`, `0`, blank, `NA`, negatives, decimals, BOM, CRLF, ragged rows, huge numbers |
| Validation | inconsistent totals, negative residual, mismatched grand total |
| Model | exact A, b, l, u for golden tables |
| Bounds | golden intervals; infeasible; solver error → Unverified |
| Graph | bridges on trees, cycles, disconnected and single-edge graphs |
| Certificate generation | claimed bound equals recomputed bound |
| Verification | accepts valid; rejects changed y, bound, witness, or table |
| Classification | boundary at width = required, and one less |
| Repair | repaired table passes audit; rejected cells never suggested; unprotectable case |
| Export | no hidden value in protected table; formula escaping |

Target: high branch coverage on the engine, with the actual figure reported, not promised.

Note on tampering: altering y can still yield a *true* but weaker bound. A tampered certificate "fails" when the recomputed bound no longer equals the claim.

## 20. Integration-testing strategy

API test of the full path: upload → validate → build → audit → read findings → fetch certificate → verify → suggest repair → apply → re-audit → export → re-verify the exported bundle. Further cases: infeasible upload, oversized upload, timeout, cancelled request, unsupported table.

Playwright runs the same path in a browser with the 4×4 sample, plus keyboard use of the grid.

## 21. Mathematical correctness test plan

An independent brute-force enumerator is the oracle for small tables.

1. The true value lies in [L, U].
2. L and U equal the enumerated minimum and maximum.
3. Every valid certificate verifies exactly; every witness satisfies the equations.
4. Claim-altering tampering is rejected.
5. Publishing one more true figure never widens an interval.
6. Hiding one more cell never narrows another's interval.
7. Permuting rows or columns, or transposing, only permutes results.
8. Inconsistent input is rejected.
9. Injected solver failure and timeout never produce a pass.
10. Bridge and directed-cycle results agree with exactness where applicable.

Golden data: the 4×4 table, the 2×2 interval block, an all-zero line, a single hidden cell, an unprotectable table. A failing test is fixed in the code; expected values change only with a written reason.

## 22. Feature roadmap

I recommend three changes to your order: set up CI first, build the **exact checker before the solver**, and write the brute-force oracle with the model builder.

| # | Feature | Includes |
|--:|---|---|
| 0 | Repository setup | structure, `.gitignore`, licence, CI skeleton |
| 1 | Table model and CSV parser | |
| 2 | Validation | |
| 3 | Constraint builder + brute-force oracle | |
| 4 | Exact checker | tested with hand certificates |
| 5 | LP bounds and certificates | |
| 6 | Classification and explanation | |
| 7 | Graph and bridges | |
| 8 | Repair engine | |
| 9 | Export | |
| 10 | API | |
| 11a–d | Interface: prepare, results and proof, graph, repair and export | |
| 12 | Docker, deployment, documentation | |

Each follows: criteria → tests → code → all tests → inspection → commit. Each completed, passing milestone is pushed and the remote commit checked.

### Feature specification

| Feature | User action | Internal operation | Expected result | Acceptance test |
|---|---|---|---|---|
| New audit | enter name, choose mode | client state | prepare screen | browser test |
| Sample project | pick sample | `GET /samples` | filled table | 4×4 loads |
| CSV import | choose file | parser | grid or located errors | each bad file gives its message |
| Manual entry | type in grid | same validator | same as import | identical result to CSV |
| Template | download | static file | valid CSV | template parses |
| Validate | click Validate | residuals, feasibility | pass or reasons | inconsistent table rejected |
| Threshold | set k, Apply | mark 1…k−1 | cells marked primary | boundary values |
| Mark sensitive or hidden | click cell | update config | badge | state survives navigation |
| Assumptions | tick boxes | change l, u | tighter intervals | golden case |
| Run audit | click Run | model, LP, check | statuses and intervals | matches oracle |
| Cancel | click Cancel | abort, stop worker | partial, marked incomplete | no false pass |
| Cell detail | click cell | explanation | arithmetic and certificate | shows 3 for R1·C3 |
| Witnesses | show examples | stored solutions | two valid tables | totals match |
| Graph | open tab, click edge | bridges, cycles | highlighted structure | bridge is R1–C3 |
| Repair | accept or reject | cycle search | new suggestion and intervals | re-audit passes |
| Undo | click Undo | client history | previous set | state equal |
| Compare | view | two audits | before and after | values match both |
| Exports | click button | exporters | files | re-parse and re-verify |
| Recent audits | opt in | IndexedDB | list; delete works | off by default |

## 23. Milestones

| Milestone | Features | Accepted when |
|---|---|---|
| M1 Foundations | 0–3 | CI green; bad inputs rejected; oracle solves the 4×4 |
| M2 Verified engine | 4–6 | property tests agree with oracle; every bound verified |
| M3 Analysis and repair | 7–9 | R1·C3 repaired and re-verified |
| M4 Web product (**MVP**) | 10–11 | browser test completes the workflow |
| M5 Release | 12 | image builds; deployment tested; docs complete |

## 24. Estimated effort

Assumes 18–20 focused hours a week, working with an assistant that writes code which **you read and can explain**, and no prior LP experience. These are judgment estimates.

| Milestone | Hours |
|---|--:|
| M1 | 30 |
| M2 | 45 |
| M3 | 35 |
| M4 | 55 |
| M5 | 20 |
| Learning the mathematics, interview preparation | 25 |
| **Total** | **about 210 (10–11 weeks)** |

For 6–8 weeks: drop manual grid entry, recent audits and the animated graph; keep checker, tests and repair.

The assistant can write code faster than this. The hours are mostly for you to understand it, which decides whether you can defend it.

## 25. Deployment options

| Option | Current limits found | Verdict |
|---|---|---|
| [Render free web service](https://render.com/docs/free) | 512 MB, 0.1 CPU (from the page's glossary); sleeps after 15 min idle; about 1 min wake; 750 h a month; temporary filesystem; not for production | **recommended for the demo**; confirm Docker support and card requirement at sign-up, as that page states neither |
| [Hugging Face Spaces](https://huggingface.co/docs/hub/en/spaces-overview) | 2 CPU, 16 GB, but creating a Docker Space now needs a paid plan | rejected |
| Koyeb | secondary sources report a small free instance and a card hold; not verified on an official page | fallback only |
| Google Cloud Run | has a free allowance; I believe it needs a billing account; not verified | not recommended |
| Fly.io | sources conflict about any free offer | rejected |

With 0.1 CPU the hosted demo may be around ten times slower than your laptop. Propose a hosted limit of **20×20**, set after measuring. Rollback: redeploy the previous successful commit. No deployment will be called successful until the live URL passes a smoke test.

CI (GitHub Actions, free for public repositories): lint, types, unit, integration and property tests on Ubuntu and Windows; frontend tests and build; Docker build; browser test.

## 26. Existing work and differentiation

| Tool | What it already does |
|---|---|
| [GaussSuppression](https://cran.r-project.org/web/packages/GaussSuppression/refman/GaussSuppression.html) (R, MIT) | secondary suppression; `ComputeIntervals` solves LPs for suppressed cells; `FixRiskyIntervals` adds suppressions where intervals are risky |
| [sdcTable](https://cran.r-project.org/web/packages/sdcTable/sdcTable.pdf) (R) | attacker bounds and secondary suppression |
| [τ-ARGUS](https://research.cbs.nl/casc/Software/TauManualV4.1.pdf) | agency-grade tabular protection |
| [Fischetti and Salazar](https://pubsonline.informs.org/doi/fpi/10.1287/mnsc.47.7.1008.9805) | optimal cell suppression (research) |
| [Reconstruction demo code](https://github.com/simsong/cacm_understanding_database_reconstruction) | SAT-based reconstruction for teaching |

**This corrects my earlier research report,** which understated how much GaussSuppression covers: interval computation and interval-based repair already exist.

**Meaningful differences you can claim once built:** needs no R; guided web workflow; every bound carries a certificate and witness checked in exact arithmetic by code separate from the solver; downloadable proof bundle; plain-language and graph explanations. I did not find these combined in a small web tool, from a limited search.

Use τ-ARGUS or GaussSuppression, not CellGuard, for official statistics. In Phase 2 they can also serve as an optional cross-check.

## 27. Résumé bullets — **future targets, not yet true**

- *[Target]* Built a disclosure auditor that bounds suppressed cells in two-way count tables using linear programming and the total unimodularity of bipartite constraint matrices.
- *[Target]* Designed LP-duality certificates and witnesses, verified in exact rational arithmetic independently of the solver.
- *[Target]* Implemented bridge detection and a cycle-based complementary-suppression heuristic with automatic re-audit.
- *[Target]* Validated against exhaustive enumeration on [N] randomised tables; shipped with FastAPI, React, Docker and CI; audits [R×C] tables in [T] seconds.

### Interview explanation outline

Problem: totals leak hidden counts. Why mathematics: the question "what values are consistent?" is an optimisation over all consistent tables, which cannot be enumerated at scale. How: Ax = b, two LPs per cell, duality for proof, graph cycles for intuition and repair. Yours: model builder, checker, explanation, bridges, repair, product. Libraries: HiGHS does the optimisation. Verification: oracle, properties, exact checker. Performance: measured figures only. Limits: section 18. Competitors: section 26.

## 28. Expected repository structure

```
CellGuard/
├─ backend/        pyproject.toml, cellguard/, tests/
├─ frontend/       package.json, src/
├─ e2e/
├─ samples/        CSV templates and datasets with sources
├─ docs/           PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md, API.md
├─ .github/workflows/ci.yml
├─ Dockerfile, .dockerignore, .gitignore, .gitattributes
├─ README.md, LICENSE, THIRD_PARTY_LICENSES.md
├─ PROJECT_SCOPE.md, ARCHITECTURE.md, MATHEMATICAL_FOUNDATIONS.md
└─ INSTALLATION.md, TESTING.md, DEVELOPMENT_ROADMAP.md, LIMITATIONS.md, REFERENCES.md
```

Commits use your Git identity only, with no co-author or generator lines and no assistant branding. Third-party licence notices are kept.

## 29. Blockers and decisions needing your approval

**Blockers:** none for development. Docker Desktop must be started before Docker work, and a Render account (yours to create) is needed before deployment.

| # | Decision | My recommendation |
|--:|---|---|
| 1 | Commit email | confirm the commit address, or use the GitHub `noreply` address |
| 2 | Project licence | MIT |
| 3 | Name | keep "CellGuard — Disclosure Auditor" |
| 4 | MVP scope (section 9) | approve as written |
| 5 | Roadmap order (CI first, checker before solver) | approve |
| 6 | Hosting | Render free, 20×20 demo limit |
| 7 | Commit this report to the repository in Feature 0 | yes |

To start: answer these, then send **APPROVE PHASE 2 — START CELLGUARD DEVELOPMENT.**
