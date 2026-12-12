=== Basics | easy
Q: What is CellGuard, in one sentence?
S: A web tool that checks a published two-way count table, calculates what a reader can still work out about each hidden cell, proves it, and suggests what else to hide.
D: The input is a table of counts with row totals, column totals and a grand total, where some cells are `S`. The output is, per hidden cell, the smallest and largest value consistent with the published figures, a status, and a proof that is checked in exact arithmetic.
F: So it is a data-anonymisation tool?
A: Not exactly. It does not change or anonymise data. It audits one kind of release, a two-way count table with suppressed cells, and reports what can be inferred from it.
R: backend/cellguard/audit.py#audit
=== Problem statement | easy
Q: What problem does it solve?
S: Hiding a small count is not enough when totals are printed, because subtraction can bring the hidden value back. CellGuard finds those cases before a reader does.
D: With one blank in a row the value is `total − published`. With many blanks the leak can come from combining several rows and columns. In the sample table every affected line has at least two blanks, yet one cell equals $(17+14)-(13+15)=3$.
F: Why can't a person just check by eye?
A: They can spot a single blank, but not a combination of four equations. The number of combinations grows quickly, and a check by eye gives no proof that nothing was missed.
R: samples/reference_4x4.csv
=== Motivation | easy
Q: Why did you choose this project?
S: I wanted a project where mathematics does real work rather than decorate a CRUD app: the answer comes from linear algebra, optimisation and graph theory, and it can be verified.
D: Each idea has a job. Linear equations model the totals, linear programming finds the ranges, duality turns a solver answer into a proof, and graph theory explains the result and drives the repair.
F: Is this problem used in the real world?
A: Yes. Statistical disclosure control is a standard concern for official statistics, and cell suppression is one of its established methods. CellGuard is a small, focused auditor for one table shape, not a replacement for full tools.
R: docs/PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md
=== Basics | easy
Q: What are primary and complementary suppression?
S: Primary suppression hides a cell because its own value is sensitive. Complementary suppression hides other cells so the sensitive one cannot be calculated.
D: In code, a `Config` has two sets: `primary` and `complementary`. Cells typed as `S` in the input are hidden too. Marked primary cells are the sensitive ones; if none are marked, every hidden cell except the added protective ones counts as sensitive.
F: Why does the difference matter in the audit?
A: Only sensitive cells need to be uncertain. A complementary cell being recoverable is acceptable, so repair targets sensitive cells only, and the attacker assumptions apply only to primary cells.
R: backend/cellguard/domain/config.py#Config, backend/cellguard/model/system.py#build_system
=== Basics | easy
Q: What do the four statuses mean?
S: Exact means the value is known. Narrow means the range is thinner than you require. No disclosure detected means it is wide enough under this model. Unverified means a proof is missing.
D: With verified bounds $[L,U]$ and required width $w$: exact if $L=U$, narrow if $U-L<w$, otherwise no disclosure detected. If either bound lacks a certificate or witness the status is unverified.
F: Why not call it "safe"?
A: Because the claim is only true under the stated model. A reader with another release or outside knowledge might still learn the value.
R: backend/cellguard/classify/status.py#classify
=== Architecture | medium
Q: Walk me through the architecture.
S: A React front end talks to a FastAPI server. The server runs each calculation in a separate process: it builds equations, asks HiGHS for bounds, verifies them in exact arithmetic and streams results back.
D: Layers are one-directional: `domain` (data types) → `validation` and `model` → `solve` → `verify` → `classify`, `graph`, `repair` → `io` → `api`. The server is stateless: the browser holds the draft and sends the whole table with each request.
F: Why is there no database?
A: Nothing needs to be shared or kept. Storing tables would add sensitive data to protect. Opt-in history lives in the browser's local storage.
R: backend/cellguard/api/app.py#create_app, frontend/src/App.tsx#App
=== Architecture | medium
Q: What happens between clicking "Run audit" and seeing results?
S: The browser validates the assumptions, then posts to `/api/audit`. The server starts a child process that yields one finding per hidden cell, and the browser reads them line by line.
D: `Configure.run` calls `/api/validate`. `Results` calls `useAudit.start`, which calls `api.audit`. `app.run_audit` returns a `StreamingResponse` of NDJSON. `worker.stream` spawns a process running `jobs.run`, which calls `audit`, and pipes events back: `start`, `finding`…, `done` or `error`.
F: How do you know the stream finished properly?
A: The UI treats a run as complete only when it receives `done` with `complete: true`. If the stream ends early the phase becomes `incomplete`, so a partial run is never shown as a pass.
R: frontend/src/lib/useAudit.ts#useAudit, backend/cellguard/api/worker.py#stream
=== Architecture | medium
Q: Why run the solver in a separate process instead of a thread?
S: A process can be killed. If a solve hangs or the user cancels, the server kills that process and stays responsive; a thread cannot be forcibly stopped in Python.
D: `stream` uses `multiprocessing.get_context("spawn")`, a one-way pipe and a deadline of budget plus a 15 s grace. The `finally` block calls `kill()` and `join`, which also runs when the client disconnects.
F: What is the cost?
A: Process start-up on every request, because spawn starts a fresh interpreter and imports the solver. I have not measured that overhead separately. A process pool would reduce it but makes killing a single job harder.
R: backend/cellguard/api/worker.py#stream
=== Design decisions | medium
Q: Why stream NDJSON instead of returning one JSON response or using WebSockets?
S: Results appear cell by cell, progress is visible and cancelling is just aborting the request. It needs only HTTP, with no extra protocol.
D: Each line is one JSON event. The client splits the byte stream on newlines and keeps the incomplete tail in a buffer. WebSockets give two-way messaging, which is not needed here; Server-Sent Events would be a fair alternative but `EventSource` cannot send a POST body.
F: What if a chunk splits a line in the middle?
A: `api.audit` keeps the last partial piece in `buffer` and parses only complete lines, and the decoder is used in streaming mode so multi-byte characters are not broken.
R: frontend/src/lib/api.ts#audit
=== Architecture | medium
Q: Where is the application state?
S: In the browser. A `Draft` object holds the table as typed text, the marks, repair decisions and settings. The server receives a complete payload each time and remembers nothing.
D: `App` owns the draft and passes it to the pages. `toPayload` converts text to numbers and returns errors instead of guessing. `NO_REPAIRS` is spread into the draft whenever figures or protection settings change.
F: Why keep cells as strings?
A: So a blank can never silently become zero. `Number("")` is 0 in JavaScript, which would invent data. The text is checked against a digits-only pattern first.
R: frontend/src/lib/draft.ts#toPayload
=== Code | medium
Q: How is a table represented?
S: An immutable `Table` dataclass: labels, a tuple of tuples of values where `None` means hidden, the row and column totals, and the grand total.
D: `frozen=True` with tuples makes it hashable, so `build_system` and the checker's `_equations` can use `lru_cache`. Cells are `(row, column)` pairs, zero-based internally and one-based in error messages.
F: Why `None` instead of a sentinel such as −1?
A: A sentinel can leak into arithmetic unnoticed. Adding `None` raises an error, and the type checker forces every use to handle it.
R: backend/cellguard/domain/table.py#Table
=== Code | medium
Q: Explain `build_system`.
S: It turns the table and the assumptions into the linear system: one variable per hidden cell, one equation per row or column that contains a hidden cell, and lower and upper limits.
D: For each line, the right-hand side is the total minus the published cells. The upper limit of a cell is the smaller of its two right-hand sides. For primary cells, `at_least_one` raises the lower limit to 1 and `at_most_threshold` caps the upper limit. Each `Line` is a sparse row of $A$.
F: What is its complexity?
A: It visits each row and each column once, so $O(rc)$ for an $r \times c$ table.
R: backend/cellguard/model/system.py#build_system
=== Code | hard
Q: Explain `_side`, the function where a bound is accepted.
S: It asks HiGHS to minimise or maximise one cell, turns the answer into an exact certificate and an integer example table, and returns it only if both pass the independent checker.
D: Steps: optimise; round the primal values to get the witness; convert each non-zero dual to `Fraction(d).limit_denominator(1000)`; build a `Certificate` claiming the witness value; run `check_certificate` and `check_witness`. Any failure returns `None`.
F: What does `None` turn into for the user?
A: `CellBounds.verified` is false, so the status is unverified. A solver problem can reduce what CellGuard can say, but it cannot create a false "verified".
R: backend/cellguard/solve/bounds.py#_side
=== Code | medium
Q: How do you use the HiGHS API?
S: One `highspy.Highs` model per audit: a column per hidden cell with its limits, an equality row per line, simplex solver, output off. For each cell I set its cost to +1 or −1, run, read the solution and duals, then reset the cost.
D: A first run with all costs zero tests feasibility. The time limit is set to HiGHS's run time so far plus the time left. HiGHS minimises, so the upper bound is found by minimising $-x_i$ and the duals are multiplied by −1 before checking.
F: Why keep one model instead of building one per cell?
A: The constraints never change, only the objective, so rebuilding would repeat work. Keeping the model also lets the solver start from its previous basis. I have not benchmarked the two approaches against each other.
R: backend/cellguard/solve/bounds.py#_Model
=== Code | medium
Q: How is infeasibility detected?
S: In two places: if any lower limit exceeds its upper limit, or if HiGHS reports the equations infeasible. Both raise `InfeasibleError` with a plain message.
D: The first catches contradictory assumptions, for example two cells that must each be at least 1 in a row whose remainder is 1. The second catches figures that agree line by line and in the grand total but still cannot be filled.
F: Give an example of the second.
A: A 2×2 table with two diagonal blanks, row remainder 2 and column remainder 3 for the same cell. Both sets of totals add to 6, so validation passes, but no number satisfies both equations.
R: backend/cellguard/solve/bounds.py#solve_bounds
=== Code | medium
Q: How does the CSV parser avoid guessing?
S: It accepts only whole numbers or `S`, requires `Total` in the last column and last row, and reports every bad cell with its position. It never fills in a value.
D: It decodes UTF-8 with an optional byte-order mark, strips trailing empty lines, checks dimensions, then parses each token with a full-match digit pattern. Empty and `NA` get their own messages. All problems are collected and raised together as `ParseError`.
F: Why check `len(token) > 12` before converting?
A: To reject absurdly long digit strings cheaply before building a huge integer. Anything legal is at most 1,000,000,000.
R: backend/cellguard/io/csv_parser.py#parse_csv
=== Code | medium
Q: What does `validate_table` check that the parser does not?
S: Arithmetic consistency: published cells must not exceed their total, a fully published line must add exactly, and both sets of totals must add to the grand total.
D: It first checks structure (dimensions, unique non-empty labels, value range) because tables can also arrive from the grid editor or the API, not only from CSV.
F: Why check structure again if the parser already did?
A: The API accepts JSON directly, so the parser is not on that path. Every entry point must pass through the same validation.
R: backend/cellguard/validation/table_checks.py#validate_table
=== Code | medium
Q: How are explanations like "(17 + 14) − (13 + 15) = 3" produced?
S: From the certificate. Each equation with a non-zero multiplier becomes "add" or "subtract the hidden cells of this line", and any variable that does not cancel is listed with the limit used.
D: `explain` recomputes the residual $r = e_i - A^{\top}y$, builds `Term`s from the used lines and `Adjustment`s from non-zero residuals, then formats the arithmetic. The sentence is therefore a rendering of the proof, not a separate calculation.
F: Why can different multipliers give the same bound?
A: Adding $t$ to all row multipliers of a connected block and subtracting $t$ from its column multipliers changes nothing. `normalise` uses this to pick the version with the fewest terms.
R: backend/cellguard/classify/explain.py#explain, backend/cellguard/classify/explain.py#normalise
=== DSA | medium
Q: Which data structures matter in this project?
S: Adjacency lists for the hidden-cell graph, an explicit stack for Tarjan's algorithm, a queue for breadth-first search, a binary heap for Dijkstra, union-find for connected blocks, and dictionaries keyed by cells and lines.
D: The equations are stored sparsely: each `Line` holds only the indices of its hidden cells. A dense matrix for a 50×50 table would have 100 rows by up to 2,500 columns, mostly zeros.
F: Where is a hash map essential?
A: In `build_system`, `position` maps a cell to its variable number, so each line is built in time proportional to its length.
R: backend/cellguard/graph/analysis.py#_adjacency
=== DSA | hard
Q: Explain your bridge-finding algorithm.
S: Tarjan's low-link method. A depth-first search numbers vertices; `low` is the earliest number reachable from a subtree using one back edge. A tree edge is a bridge if the child's `low` is greater than the parent's number.
D: Vertices are rows and columns, edges are hidden cells, so $V \le 100$ and $E \le 2500$. The search skips the edge it arrived by. Time is $O(V+E)$. It is written with an explicit stack of (vertex, incoming edge, next position).
F: Why iterative?
A: Python's default recursion limit is about 1,000, and a deep search could hit it; a test walks a long path to make sure it does not overflow. With at most 100 vertices the real app would be fine either way, but the function is general.
R: backend/cellguard/graph/analysis.py#find_bridges, backend/tests/unit/test_graph.py#test_long_path_does_not_overflow_the_stack
=== DSA | hard
Q: Why is skipping the "parent vertex" not enough in general for bridge finding?
S: With parallel edges, two vertices joined twice form a cycle, so skipping the parent vertex would wrongly call an edge a bridge. Skipping the incoming edge avoids that.
D: Here each row-column pair has at most one cell, so parallel edges cannot occur, but the code compares the edge identifier (the cell), which is correct in both situations.
F: How did you test the algorithm?
A: A property test compares it with NetworkX's bridge function on generated sets of cells. NetworkX is only a test dependency.
R: backend/cellguard/graph/analysis.py#find_bridges, backend/tests/unit/test_graph.py#test_bridges_agree_with_networkx
=== DSA | hard
Q: How do you decide whether a cell can move at all, not just whether it is a bridge?
S: I build a residual graph from one example table and search for a path that closes a loop through the cell. An arc exists only in a direction where that value can still change.
D: Row→column means the cell can go up; column→row means it can go down. Breadth-first search from one end of the target to the other finds a loop along which all totals stay fixed. No such loop means the value is fixed.
F: How does that differ from the bridge test?
A: A bridge is on no loop at all. A cell can be on a loop and still be fixed, because every way round is blocked by a value at its limit. Bridges are therefore used to explain, never to declare safety.
R: backend/cellguard/graph/analysis.py#shift_cycle
=== DSA | medium
Q: Where do you use Dijkstra's algorithm and why that one?
S: In repair, to find the cheapest loop through an exposed cell. Edge costs are non-negative (0 for hidden cells, value + 1 for published cells), which is exactly Dijkstra's requirement.
D: With a binary heap it runs in $O(E \log V)$. Stale heap entries are skipped with `if distance > best[node]`. The path is rebuilt from a `came` map.
F: Why value + 1 and not value?
A: So that hiding a zero still costs something. Otherwise the search would add any number of zero cells for free.
R: backend/cellguard/repair/search.py#_cheapest_loop
=== DSA | medium
Q: Where is union-find used?
S: To group the equations into connected blocks, so that each block's multipliers can be simplified independently.
D: `_components` unions the row line and column line of every variable, with path halving in `find`. It runs in near-linear time.
F: Could you have used depth-first search instead?
A: Yes, it would give the same groups in linear time. Union-find is a compact way to do it from a list of pairs.
R: backend/cellguard/classify/explain.py#_components
=== Mathematics | easy
Q: How does a table become a system of equations?
S: Each hidden cell is an unknown. For every row and column with unknowns, the unknowns add up to the total minus the published cells.
D: That gives $Ax=b$, where $A$ has one column per hidden cell and one row per line, with entries 0 or 1, plus limits $l \le x \le u$. Each column of $A$ has exactly two ones: its row and its column.
F: Are all the equations independent?
A: No. In a connected block the row equations and the column equations add to the same sum, so there is one dependency per block. The rank is the number of lines minus the number of connected blocks.
R: backend/cellguard/model/system.py#System
=== Mathematics | medium
Q: Why did you use linear programming instead of directly calculating the hidden values?
S: Usually there is no single value to calculate: there are more unknowns than independent equations, so many tables fit. LP finds the smallest and largest value each unknown can take under all the constraints.
D: Solving $Ax=b$ alone ignores $x \ge 0$ and the other limits, which are what make many bounds tight. LP handles equalities and limits together: minimise and maximise $x_i$ over $\{x : Ax=b,\ l \le x \le u\}$.
F: Could Gaussian elimination find the exact cells?
A: It finds the cells fixed by the equations alone. It misses cells fixed only because other values are at their limits, and it gives no ranges.
R: backend/cellguard/solve/bounds.py#solve_bounds
=== Mathematics | hard
Q: Counts are integers. Why is a linear program, not integer programming, enough?
S: The constraint matrix is the incidence matrix of a bipartite graph, which is totally unimodular. With integer right-hand sides and limits, every corner of the feasible region is an integer point.
D: An LP attains its optimum at a corner, so the LP minimum and maximum are achieved by real integer tables. There is no integrality gap, and no branch-and-bound is needed.
F: Would this still hold for three-way tables?
A: No. The incidence matrices of three-way tables are not totally unimodular in general, so LP bounds could be fractional and not attained. That is one reason the tool is limited to two-way tables.
R: docs/MATHEMATICAL_FOUNDATIONS.md
=== Mathematics | hard
Q: Prove that your matrix is totally unimodular, briefly.
S: Each column has exactly two ones, one in a row-equation and one in a column-equation. A matrix whose rows split into two groups with one 1 per column in each group is totally unimodular.
D: Induction on square submatrices. A zero column gives determinant 0. A column with one 1 lets us expand along it to a smaller submatrix. If every column has two ones, the sum of row-group rows equals the sum of column-group rows, so the rows are dependent and the determinant is 0.
F: Where does the integrality then come from?
A: A corner solves a square system with a unimodular matrix, determinant ±1. By Cramer's rule the solution is an integer when the right-hand side is.
R: docs/MATHEMATICAL_FOUNDATIONS.md
=== Mathematics | hard
Q: What is the dual of your problem?
S: There is one dual number per equation. For the upper bound of cell $i$, choose $y$ to minimise $y^{\top}b$ plus the penalty from the limits for whatever $A^{\top}y$ fails to cover.
D: For any $y$, set $r=e_i-A^{\top}y$. Then $x_i = y^{\top}b + r^{\top}x \le y^{\top}b+\sum_j \max(r_j l_j, r_j u_j)$. Minimising the right side over $y$ is the dual problem.
F: What are weak and strong duality here?
A: Weak duality: every $y$ gives a valid bound. Strong duality: at the optimum the bound equals the best value a real table reaches. I use weak duality for soundness and the witness to show tightness.
R: backend/cellguard/verify/checker.py#certified_bound
=== Mathematics | medium
Q: Give a worked certificate for the disclosed cell.
S: Add the equations of rows R1 and R2 and subtract columns C1 and C2. Everything cancels except R1,C3, giving $17+14-13-15=3$.
D: So $y=(+1,+1,-1,-1)$ on R1, R2, C1, C2 and $A^{\top}y$ is exactly the unit vector of R1,C3. The residual is zero, so the same $y$ proves both $x \le 3$ and $x \ge 3$.
F: What would $y=0$ prove?
A: Only the cell's own limits, 0 to 16. It is still a valid bound, just weak. A test checks that bad multipliers can never verify the value 3.
R: backend/tests/properties/test_bounds.py#test_a_wrong_solver_answer_cannot_become_verified
=== Mathematics | hard
Q: Why is the solver's answer alone not enough?
S: HiGHS works in floating point with tolerances, and any library or my use of it could have a bug. A wrong bound here means telling a publisher something is safe when it is not.
D: So the solver only proposes. The certificate shows the value cannot go beyond the bound, and the witness shows it reaches it. Both are checked with `Fraction` and integers by code that shares no model-building logic with the solver path.
F: If the checker has a bug, what then?
A: Then the guarantee fails. It is small, about a hundred lines, imports no solver, and is tested with altered certificates. Its results are also compared with exhaustive enumeration on thousands of small tables.
R: backend/cellguard/verify/checker.py#check_certificate, backend/tests/unit/test_checker.py#test_checker_imports_only_the_standard_library_and_domain_types
=== Mathematics | medium
Q: Why exact rational arithmetic?
S: Floating point cannot represent most fractions exactly, so comparisons near a boundary can go wrong. `Fraction` keeps numerator and denominator as integers, so the proof is exact.
D: In binary floating point $0.1+0.2 \ne 0.3$. The checker computes $y^{\top}b$ and the residuals with `Fraction`, then takes the floor for an upper bound or the ceiling for a lower bound, because the true value is an integer.
F: Are your duals actually fractions?
A: For a totally unimodular system an optimal basic dual is integral, so in practice they are whole numbers. `limit_denominator(1000)` removes floating-point noise, and the checker would reject a bad conversion anyway.
R: backend/cellguard/verify/checker.py#certified_bound
=== Mathematics | medium
Q: Why may you round a certificate's bound down or up?
S: The unknown is an integer. If $x \le 3.7$ is proven, then $x \le 3$.
D: `certified_bound` returns `math.floor` for upper bounds and `math.ceil` for lower bounds. `check_certificate` then requires the claimed integer to equal that number exactly.
F: Why equal and not "at least as strong"?
A: A claim that is weaker than the proof or stronger than it means something is inconsistent, so it is rejected either way.
R: backend/cellguard/verify/checker.py#check_certificate
=== Mathematics | hard
Q: What is the null space of your matrix and what does it mean?
S: The vectors $d$ with $Ad=0$: changes to the hidden cells that leave every total unchanged. They are combinations of alternating +1 and −1 around loops.
D: Its dimension is (hidden cells) − rank. For the sample: 9 cells, 8 lines, one connected block, rank 7, so dimension 2: one loop in the R1/R2–C1/C2 block and one in the R3/R4–C3/C4 block. R1,C3 is zero in both, so it cannot change.
F: Does being non-zero in the null space guarantee freedom?
A: No. The limits still apply: the movement may be blocked because a value on the loop is already at 0 or at its maximum.
R: backend/cellguard/graph/analysis.py#shift_cycle
=== Mathematics | medium
Q: How can a cell with several blanks in its row and column still be exact?
S: Because equations combine. A block of cells can cancel between two rows and two columns and leave one cell alone.
D: In graph terms the cell is a bridge: removing it splits the graph, and subtracting the column equations of one side from its row equations isolates it. Two blanks per line protects only against the single-line subtraction.
F: Is "every line has two blanks" ever sufficient?
A: No. The sample satisfies it and still leaks. Protection is a property of the whole pattern.
R: samples/reference_4x4.csv, backend/cellguard/graph/analysis.py#bridge_multipliers
=== Mathematics | medium
Q: How do the attacker assumptions change the mathematics?
S: They tighten the limits of the primary cells. "At least 1" raises the lower limit; "at most k" lowers the upper limit. A smaller feasible region can only narrow the ranges.
D: These model real knowledge: if a publication says counts under 5 are suppressed, the reader knows every suppressed primary value is from 1 to 4, which can turn a wide range into a disclosure.
F: What if the assumption is false for the real data?
A: Validation rejects it: a marked cell above the threshold, or a zero with "at least 1", is reported as an error, because the audit would otherwise describe an impossible attacker.
R: backend/cellguard/model/system.py#validate_config
=== Mathematics | medium
Q: Why is repair a heuristic and not optimal?
S: Choosing the fewest or cheapest extra cells is a hard combinatorial problem. I use a greedy search: cheapest loop for one exposed cell at a time, then remove anything unnecessary.
D: Greedy choices for one target can be poor for another. Published research formulates the exact problem as integer programming (Fischetti and Salazar, 2001), which this project does not attempt.
F: Then what can you promise about a suggestion?
A: That its effect is measured, not assumed: the plan is re-solved and verified, and unresolved cells are reported. Nothing is promised about minimality.
R: backend/cellguard/repair/search.py#suggest
=== Mathematics | hard
Q: How does the repair search know when nothing can work?
S: It first hides every cell still allowed and checks the exposed cells. If a cell is still too narrow, no subset can help, so it is reported as unprotectable.
D: This relies on monotonicity: removing published figures only enlarges the set of consistent tables, so ranges never shrink. A property test checks that hiding more never narrows a range.
F: What about rejected cells?
A: They are excluded from "allowed", so the answer is relative to what the user will still hide, and the message says so.
R: backend/cellguard/repair/search.py#suggest, backend/tests/properties/test_bounds.py#test_hiding_more_never_narrows_and_transposing_only_permutes
=== Design decisions | medium
Q: Why not just use the graph and skip the LP?
S: The graph tells whether a value can move, not how far. The LP gives the actual lowest and highest values and the dual numbers for the proof.
D: Bounds on a two-way table can also be computed with network-flow algorithms, which would be a valid alternative. I used a mature LP solver and kept the graph for explanation and repair.
F: Would a flow algorithm be better?
A: It could be faster and purely integer, so no floating point at all. It would mean writing or adopting a min-cost flow routine and extracting a certificate from the minimum cut.
R: backend/cellguard/solve/bounds.py#solve_bounds, backend/cellguard/graph/analysis.py#find_bridges
=== Design decisions | medium
Q: Why are certificates for bridge cells replaced with another one?
S: For a bridge there is a certificate made only of +1 and −1 on one side of the cut. It reads as simple addition and subtraction, so I prefer it when it proves the same bound.
D: `_tidy` builds it with `bridge_multipliers`, verifies it with `check_certificate`, and keeps it only if it passes; otherwise it keeps the solver's certificate, simplified by `normalise`.
F: Is it safe to swap proofs?
A: Yes, because every certificate is checked. A certificate that does not prove the claimed bound is simply not used.
R: backend/cellguard/audit.py#_tidy
=== API and data | medium
Q: What endpoints does the API have?
S: Health and samples; parse, validate, audit and repair; four export kinds; and verify.
D: `GET /api/health`, `GET /api/samples`, `POST /api/parse` (raw CSV), `POST /api/validate`, `POST /api/audit` (NDJSON), `POST /api/repair`, `POST /api/export/{protected,findings,report,bundle}`, `POST /api/verify`.
F: Why is it mostly POST even for reads such as export?
A: The server keeps no resources to address by URL. Each request carries the table, and table data should not appear in URLs, which end up in logs and history.
R: backend/cellguard/api/app.py#create_app
=== API and data | medium
Q: How do you validate API input?
S: Pydantic models in strict mode with extra fields forbidden and size limits, then the same table and config validation used everywhere.
D: Strict mode means `"5"` or `5.0` are not accepted as integers. Validation errors are converted to the common `{"issues": [...]}` shape with field names only, so values are not echoed back.
F: Which status codes do you return?
A: 200 for success, 422 for invalid input, 413 too large, 429 busy, 504 time limit, 500 for an unexpected calculation failure.
R: backend/cellguard/api/schemas.py#Strict, backend/cellguard/api/app.py#create_app
=== API and data | medium
Q: Why does the server recompute the audit for exports?
S: Because it cannot trust findings sent by the client, and it stores none. The export is calculated from the table and settings.
D: This costs a second audit per export. The alternative is server-side sessions or signed results, which add state or key management.
F: Could the exported file differ from what was on screen?
A: The same inputs go through the same code, so the ranges match. A witness table could differ, since several tables can reach the same extreme, but each is checked.
R: backend/cellguard/api/jobs.py#run
=== Security | medium
Q: What are the main security measures?
S: Upload size limits enforced on the bytes actually received, strict validation, no storage or logging of tables, security headers, CSV formula neutralising, and HTML escaping in reports.
D: The content security policy allows only same-origin resources. API responses are `no-store`. The app has no authentication and no rate limiting, which is why it binds to 127.0.0.1 by default.
F: Is it safe to put on the internet?
A: As a demo with synthetic data, with low limits. For real data it would need authentication, rate limiting, TLS at a proxy and a review.
R: backend/cellguard/api/app.py#create_app
=== Security | hard
Q: You limit upload size. How, if a client sends no Content-Length?
S: An ASGI middleware counts the bytes as they arrive and returns 413 once the cap is exceeded, whatever the headers say.
D: `BodyLimit` reads the body, applies a per-path cap (256 KB parse, 2 MB JSON, 20 MB verify) and replays it to the application. A test sends a chunked body without a length. This gap was found in a review and fixed test-first.
F: Doesn't buffering the body use memory?
A: Yes, at most the cap per request. That is acceptable for these sizes; larger uploads would need streaming to disk or an incremental parser.
R: backend/cellguard/api/app.py#BodyLimit, backend/tests/integration/test_api.py#test_size_limit_holds_without_a_declared_length
=== Security | hard
Q: Tell me about a security bug in this project.
S: The proof verifier parsed multipliers with `Fraction(text)`, which accepts `"1e1000000000"` and tries to build a billion-digit number, hanging the check. Now only small plain fractions are accepted.
D: The fix is a full-match pattern before `Fraction`, plus running verification in the killable solver process so slow input cannot stall the server. Both have tests.
F: What general lesson did it teach?
A: A library that "parses numbers" may accept far more than you expect. Validate the shape of untrusted input before handing it over.
R: backend/cellguard/verify/bundle.py#_fraction, backend/tests/unit/test_exports.py#test_only_small_plain_fractions_are_read_from_a_bundle
=== Security | medium
Q: What is CSV formula injection and how do you prevent it?
S: A label like `=HYPERLINK(...)` can run when the CSV is opened in a spreadsheet. Text starting with `=`, `+`, `-`, `@`, tab or return is prefixed with an apostrophe.
D: `_safe` is applied to labels in both CSV exports. In the HTML report every label and description goes through `html.escape`.
F: And in the web interface itself?
A: React escapes text it renders, and no raw HTML injection is used.
R: backend/cellguard/io/exports.py#_safe
=== Security | medium
Q: Do any exports leak hidden values?
S: The protected CSV contains none. Findings, report and proof bundle contain derived values, and an exact finding is the sensitive value, so they are marked internal.
D: `published_view` blanks every hidden cell before writing. A test confirms the protected CSV parses back and the bundle's table has no hidden value. Example tables are solver-chosen fillings, not the original data.
F: In check mode you never had the real values, so what can leak?
A: The inference itself. If the range is a single number, that number is the true value.
R: backend/cellguard/io/serial.py#published_view
=== Security | medium
Q: Do you keep or log user tables?
S: No. Requests are processed in memory, the server writes nothing to disk, and request content is not logged. A test checks that nothing from the table appears in logs.
D: After validation the server clears the `build_system` cache so a table is not retained between requests. The child process exits after each job. Errors from the child never include a traceback.
F: Can you guarantee the memory is wiped?
A: No. Python cannot securely erase memory, and the operating system may swap. I only claim no deliberate storage or logging.
R: backend/cellguard/api/app.py#create_app, backend/tests/integration/test_api.py#test_nothing_from_the_table_is_logged
