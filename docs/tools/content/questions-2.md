=== Testing | easy
Q: How do you know the results are correct?
S: Three independent checks: every bound carries a proof checked in exact arithmetic, the bounds match brute-force enumeration on thousands of small tables, and the sample values are fixed golden tests.
D: `tests/oracle.py` enumerates every integer filling and shares no code with the application. `scripts/crosscheck.py 3000` compared 9,925 hidden cells with no mismatch.
F: Small tables only. Why trust large ones?
A: The oracle is exponential, so it cannot check large tables. There the certificate and witness check applies to every cell at any size; it does not depend on enumeration.
R: backend/tests/oracle.py#enumerate_tables, scripts/crosscheck.py#main
=== Testing | medium
Q: What is property-based testing and where do you use it?
S: Instead of hand-picked examples, you state a property and a library generates many inputs. I use Hypothesis to assert that solver bounds equal enumeration, are proven, and contain the true value.
D: Other properties: hiding more never narrows a range; swapping rows and columns only permutes results; bridges match NetworkX; a cell can move exactly when a residual loop exists; repair plans hold up under a fresh audit.
F: What happens when it finds a failure?
A: Hypothesis shrinks the input to a small failing case and reports it, which makes debugging much easier.
R: backend/tests/properties/test_bounds.py#test_bounds_match_enumeration_and_are_proven
=== Testing | medium
Q: What tests exist and what are the results?
S: 134 backend tests, 24 front-end tests and 7 browser tests all passed on the last run, with 90% line and branch coverage for the backend.
D: Backend: unit, property and API integration tests. Front end: Vitest with Testing Library. Browser: Playwright against the real server and solver, including layout, contrast and no-outside-request checks at desktop and phone widths. The website for this guide has its own tests.
F: What does the coverage number not tell you?
A: Coverage shows lines ran, not that assertions are meaningful, and code run in child processes is not counted. Correctness rests on the oracle and proofs.
R: docs/TEST_RESULTS.md, e2e/workflow.spec.ts
=== Testing | medium
Q: Do you mock anything?
S: The front-end tests replace the network with responses recorded from the real server. Backend tests use the real solver; two tests deliberately replace one solver method to simulate failure and lies.
D: Mocks are used to create situations that are hard to produce: a solver that returns nothing, or returns useless multipliers. The point is to prove those never become "verified". Correctness tests are never mocked.
F: What is the risk of recorded responses?
A: They can drift from the real API. The Playwright tests run against the real server, which would catch a mismatch.
R: backend/tests/properties/test_bounds.py#test_solver_failure_reports_unverified, frontend/src/test/server.ts
=== Testing | medium
Q: Which edge cases did you test?
S: All-zero lines, a single hidden cell, contradictory assumptions, expired time budget, very long graph paths, malformed and oversized input, unreadable proof bundles and formula-like labels.
D: The important pattern is that each failure has a defined, visible result: an error message or an unverified cell, never a silent pass.
F: What is not tested?
A: Firefox, Safari, screen readers, real load from many users, and very large tables beyond the benchmark sizes.
R: backend/tests/properties/test_bounds.py#test_expired_time_budget_reports_unverified
=== Testing | medium
Q: Did you follow test-driven development?
S: Tests were written first and seen to fail, then made to pass; the project log notes this for the main features, and every defect found in review was reproduced by a test before its fix.
D: The implementation log and test results files record commands and outcomes per feature. Regression tests stay in the suite, for example the upload-limit and fraction-parsing tests.
F: Show me a test that failed for the right reason.
A: The chunked-upload test failed because a request without Content-Length was accepted past the cap; it passed after the middleware counted actual bytes.
R: docs/IMPLEMENTATION_LOG.md, backend/tests/integration/test_api.py#test_size_limit_holds_without_a_declared_length
=== Testing | hard
Q: Why is an oracle that shares no code important?
S: If the test used the same equation builder as the application, a modelling mistake would appear in both and the test would still pass.
D: The oracle recomputes remainders from the table itself and walks all fillings with simple pruning. The checker similarly rebuilds the equations in `_equations` instead of importing `build_system`.
F: Is it fully independent?
A: The oracle's test harness passes it the limits from `build_system` when assumptions are used, so assumption limits are not independently derived in that test. The plain crosscheck script uses only the oracle's own limits.
R: backend/tests/oracle.py#enumerate_tables, backend/cellguard/verify/checker.py#_equations
=== Deployment | easy
Q: Is it deployed?
S: No hosted instance is running. There is a Dockerfile that is built and smoke-tested in CI, and a Render blueprint for a small public demo that has not been applied.
D: Deploying needs a hosting account. After deployment `scripts/smoke.sh` can check the address: health, page, parse, audit and that exactly one exact leak is found in the sample.
F: Why should I believe it would work in a container?
A: The CI `docker` job builds the image, runs it in demo mode and runs the smoke script against it.
R: render.yaml, scripts/smoke.sh
=== Deployment | medium
Q: Explain your Dockerfile.
S: Two stages: a Node image builds the front end, then a slim Python image installs the backend and copies the built files. It runs as a non-root user with a health check.
D: Multi-stage keeps Node and build tools out of the final image. `CELLGUARD_HOST=0.0.0.0` is set inside the container; samples and static paths are set by environment variables.
F: Why copy `package.json` before the rest of the front end?
A: Docker caches layers. Dependencies are reinstalled only when the lock file changes, not on every source edit.
R: Dockerfile
=== Deployment | medium
Q: Which environment variables configure it?
S: `PORT`, `CELLGUARD_HOST`, `CELLGUARD_MAX_SIDE`, `CELLGUARD_TIME_BUDGET`, `CELLGUARD_MAX_JOBS`, `CELLGUARD_DEMO`, plus `CELLGUARD_SAMPLES` and `CELLGUARD_STATIC` for file locations.
D: Defaults suit a local run: host 127.0.0.1, port 8000, 50 per side, 60 seconds, 2 jobs. The demo blueprint lowers side to 20 and jobs to 1. There are no secrets.
F: What fails if `frontend/dist` is missing?
A: The API still works but `/` returns not found, because the static mount is added only if the folder exists.
R: backend/cellguard/api/app.py#create_app, backend/cellguard/__main__.py#main
=== Deployment | medium
Q: What deployment failures would you expect?
S: Binding to localhost inside a container, wrong port, front end not built, out of memory on small plans, and cold starts on free hosting.
D: The image sets host 0.0.0.0 and reads `PORT`. The health endpoint lets the platform detect a dead instance. Each job spawns a process that imports the solver, so memory per concurrent job matters.
F: How would you debug a failing health check?
A: Check the logs for the start-up line, confirm the port and host, then call `/api/health` from inside the container.
R: Dockerfile, render.yaml
=== Git and CI | easy
Q: Describe your CI pipeline.
S: GitHub Actions with four jobs: backend (lint, type check, tests on Ubuntu and Windows), frontend (lint, type check, tests, build), browser (Playwright) and docker (build and smoke test).
D: It runs on pushes to main and on pull requests, with read-only repository permission. Browser and docker jobs wait for backend and frontend. There is no automatic deployment step.
F: Why test on Windows too?
A: Process and pipe behaviour differs. A Windows-only `BrokenPipeError` on a finished child process had to be handled.
R: .github/workflows/ci.yml, backend/cellguard/api/worker.py#stream
=== Git and CI | easy
Q: How is the Git history organised?
S: A single `main` branch with one commit per feature using prefixes such as `feat`, `fix`, `build`, `docs` and `style`, each followed by a small commit recording the verification.
D: History is linear and was never force-pushed. Secrets and build output are ignored, and a test checks the ignore rules.
F: You worked alone on main. How would you work in a team?
A: Short feature branches, pull requests with review, CI required before merge, and protected main.
R: backend/tests/unit/test_repo_hygiene.py#test_git_ignores_secrets_and_build_output
=== Git and CI | medium
Q: What is the difference between CI and CD, and which do you have?
S: CI automatically builds and tests each change. CD automatically delivers or deploys what passed. CellGuard has CI; it has no continuous deployment.
D: Adding CD would mean publishing the container image or triggering the host after all jobs pass, with the deploy credential held as a repository secret.
F: What gate would you add before deploying?
A: The smoke script against the new instance, with rollback to the previous image if it fails.
R: .github/workflows/ci.yml
=== Performance | medium
Q: How fast is it?
S: On my laptop a full audit took 0.04 s for 10×10, 0.28 s for 20×20 and 5.07 s for a 50×50 table with 528 hidden cells.
D: These time the audit function: bounds, certificates, witnesses and checks, best of three, on random tables. They do not include HTTP or process start-up.
F: Where does the time go for large tables?
A: Two LP solves and two checks per hidden cell, and each check walks the equations. I have not profiled the split, so I would profile before optimising.
R: scripts/benchmark.py#table
=== Performance | hard
Q: What is the complexity of an audit?
S: Roughly $2n$ LP solves for $n$ hidden cells, plus graph work that is linear per cell. $n$ is at most 2,500.
D: Bridge finding is $O(V+E)$ once. The residual-loop search is $O(V+E)$ per cell, so $O(n^2)$ overall. Each certificate check is linear in the size of the equations. Simplex has no useful worst-case bound but is fast in practice on network matrices.
F: How would you speed it up?
A: Solve components separately, reuse solutions that already attain another cell's extreme, or replace the LP with a network-flow method. Each must keep the same verification.
R: backend/cellguard/audit.py#audit
=== Performance | medium
Q: Where do you cache and why?
S: `build_system` and the checker's `_equations` use small LRU caches, because one audit asks for the same system many times.
D: Both are pure functions of immutable inputs, which makes caching safe. The size is 4. In the web process the model cache is cleared after validation so tables are not retained.
F: What is the risk of `lru_cache` with mutable results?
A: A caller could modify the returned dictionary and corrupt later calls. The checker's comment notes that callers never modify it; a stricter design would return read-only mappings.
R: backend/cellguard/verify/checker.py#_equations
=== Scalability | hard
Q: What happens with 10 times more users?
S: Each audit uses a CPU process, and only two run at once by default, so most users would get "server is busy". I would add a queue and more worker instances.
D: The server is stateless, so instances can be added behind a load balancer. The concurrency counter is per process. A job queue with workers would give fair waiting; caching by input hash would help repeated samples but stores user data.
F: What breaks first?
A: CPU and memory from concurrent solver processes, then repair requests, which solve many times.
R: backend/cellguard/api/app.py#create_app
=== Scalability | hard
Q: How would you support 1,000 × 1,000 tables?
S: I would not by raising a limit. Up to a million unknowns needs a different pipeline: decompose by components, use network-flow algorithms, verify incrementally and show results in pages.
D: Today the whole table is JSON in one request, results are held in the browser and the grid is a plain HTML table. All three would need redesign.
F: Which single change gives the most?
A: Replacing per-cell LP solves with flow computations on each connected block, since that dominates the work.
R: backend/cellguard/domain/table.py#Table
=== Scalability | medium
Q: Is the concurrency counter safe without a lock?
S: Yes in this design: it is changed only on the single asyncio event loop, with no `await` between the check and the increment.
D: With several uvicorn workers each has its own counter, so the limit becomes per worker. A shared limit would need an external store or a queue.
F: What if a request is cancelled mid-run?
A: The `finally` block decrements the counter and the child is killed, so a cancel does not leak a slot.
R: backend/cellguard/api/app.py#create_app
=== Limitations | easy
Q: What are the main limitations?
S: Only two-way tables with all totals; no protection against outside knowledge or other releases; heuristic repair; no authentication; and no hosted deployment.
D: Also untested on Firefox, Safari and screen readers, no URL routing (refresh loses work), and audits stop at the time budget.
F: Which would you fix first?
A: It depends on the user. For real use I would first handle linked releases, because that is where "no disclosure detected" can mislead most.
R: docs/KNOWN_LIMITATIONS.md
=== Limitations | hard
Q: Is this differential privacy?
S: No. Differential privacy adds calibrated randomness and bounds what any output reveals about one person. CellGuard does exact inference on suppressed tables and adds no noise.
D: Suppression protects only against the modelled inference. It offers no formal guarantee against auxiliary information.
F: Why not just use differential privacy then?
A: It changes the published numbers and needs a privacy budget. Many publishers need exact published counts, so they suppress; they need to audit that.
R: docs/KNOWN_LIMITATIONS.md
=== Limitations | hard
Q: Two releases of the same data: what happens?
S: CellGuard audits each table alone, so it can miss that subtracting one release from another reveals a count.
D: Handling it means adding the linked tables' equations into one system. The matrix may then stop being totally unimodular, so integer programming would be needed.
F: How would you at least warn users?
A: The interface already states that other releases can reveal more. A further step would be to accept a second table and check overlapping categories.
R: docs/KNOWN_LIMITATIONS.md
=== Design decisions | medium
Q: Why FastAPI?
S: Type-based request validation with Pydantic, async streaming responses and a small amount of code, in the same language as the solver.
D: Flask would work but needs validation and streaming patterns added; Django brings an ORM and admin that this stateless service would not use; a Node server would need to call Python for the solver.
F: Is the audit async?
A: The HTTP layer is. The CPU work is not: it runs in a child process so the event loop is never blocked.
R: backend/cellguard/api/app.py#create_app
=== Design decisions | medium
Q: Why HiGHS?
S: It is a fast open-source LP solver with a Python package and access to dual values, under the MIT licence.
D: Alternatives: GLPK (GPL), CBC or CLP, OR-Tools, SciPy's `linprog` (which itself uses HiGHS but rebuilds the model per call), or commercial solvers.
F: What if HiGHS were replaced?
A: Only `solve/bounds.py` changes. The checker would still verify whatever the new solver proposes.
R: backend/cellguard/solve/bounds.py#_Model, backend/pyproject.toml
=== Design decisions | medium
Q: Why React without a router or state library?
S: One short, linear flow: the app has five views and one draft object. `useState` is enough, so extra libraries would add code without value.
D: The cost is real: no shareable or bookmarkable views, and Back or refresh loses work.
F: When would you add them?
A: Saved audits or deep links would justify a router; shared state across many distant components would justify a store.
R: frontend/src/App.tsx#App
=== Design decisions | medium
Q: Why is the graph hand-drawn SVG instead of a library?
S: The layout is fixed, two columns of vertices, so it needs only lines and labels. A graph library would add size for layout features I do not use.
D: Each edge is a focusable element with a label and keyboard handling, and a wide invisible line makes it easier to click.
F: When does it stop being useful?
A: With large dense tables the lines overlap and become unreadable. It would need filtering to one connected block or the selected loop.
R: frontend/src/components/GraphView.tsx#GraphView
=== Code | medium
Q: How does the front end cancel an audit?
S: It aborts the fetch with an `AbortController`. The server notices the disconnect, closes the stream generator and kills the child process.
D: `useAudit` also stores the controller and ignores updates from a superseded run, so a slow old request cannot overwrite new results.
F: Which bug does that guard prevent?
A: A race where results from the earlier settings arrive after a re-audit and are shown as current.
R: frontend/src/lib/useAudit.ts#useAudit, backend/tests/integration/test_api.py#test_disconnecting_from_a_live_server_stops_the_solver
=== Code | medium
Q: How does accept and undo work in repair?
S: Accepted cells are a list in the draft. Before each accept the previous list is pushed to a history stack; undo pops it.
D: Accepted cells are sent as `complementary` in the config. Results remember which set was audited; if the current set differs the view is marked stale and export is disabled.
F: Why store history in the draft rather than the panel?
A: The panel unmounts when you change tabs or screens. A review found undo history was lost that way, and moving it into the draft fixed it.
R: frontend/src/pages/Results.tsx#Results
=== Code | medium
Q: How are witnesses sent without repeating large tables?
S: Identical example tables are stored once; each proof refers to one by index.
D: `Encoder` keeps a dictionary from the filling tuple to its index and sends only new ones with each finding. Many cells reach their extremes in the same corner solution.
F: What is the worst case?
A: Every bound uses a different table: $2n$ vectors of length $n$, so quadratic size. For 500 cells that is half a million numbers.
R: backend/cellguard/io/serial.py#Encoder
=== Scenarios | medium
Q: A publisher says "every row has at least two blanks, so we are safe". What do you say?
S: That is not sufficient. I would show the sample table: it follows that rule and one cell is still exactly recoverable.
D: The two-blank rule stops single-line subtraction only. Combining lines can cancel whole blocks. The audit checks the whole pattern.
F: They say the reader would not bother.
A: The arithmetic is four subtractions, and the value was hidden precisely because it matters. The decision is theirs, but it should be made knowing the value is public.
R: samples/reference_4x4.csv
=== Scenarios | medium
Q: A leak is found in a table that is already online. What would you do?
S: Say plainly that hiding more now cannot withdraw it, inform the data owner, and fix the process for future releases.
D: The repair screen shows this warning in check mode. Changing a later release can even create a new leak by comparison with the old one.
F: Can your tool check that comparison?
A: Not today. It audits one table at a time, which I would state clearly.
R: frontend/src/components/RepairPanel.tsx#RepairPanel
=== Scenarios | medium
Q: A user reports that the audit says "unverified". How do you investigate?
S: Unverified means a certificate or witness failed or time ran out. I check the table size and time budget, then reproduce it in a test with the same pattern.
D: In code, `_side` returns `None` if the solver is not optimal within the deadline or a check fails. I would log which of these happened, without logging table values.
F: Would you relax the check to make it pass?
A: Never. An unverified cell is honest; a wrong verified cell is harmful.
R: backend/cellguard/solve/bounds.py#_side
=== Scenarios | medium
Q: The solver dependency fails to install on a server. What is the impact?
S: The application cannot calculate anything, so it should fail at deployment, not at first use. The container build and smoke test would catch it.
D: Versions are pinned in `pyproject.toml`. At run time a child that crashes produces "The calculation failed", and the web server stays up.
F: Would a fallback solver help?
A: The checker makes a second solver safe to add, but it is extra code to maintain. I would rather fail loudly.
R: backend/pyproject.toml, backend/cellguard/api/worker.py#_child
=== Hard follow-ups | hard
Q: "Your witness comes from rounding floating-point numbers. So it is not exact."
S: Rounding only proposes a table. The checker then verifies, in integers, that it satisfies every equation and limit and gives the claimed value.
D: If rounding produced a wrong table, `check_witness` would fail and the cell would be unverified. Correctness does not depend on how the candidate was found.
F: Same argument for the duals?
A: Yes. Any multipliers give a valid bound by arithmetic alone; poor ones give a weak bound that does not match the witness.
R: backend/cellguard/verify/checker.py#check_witness
=== Hard follow-ups | hard
Q: "Your checker is in the same codebase. How is that independent verification?"
S: It is independent of the solver and of the model-building code, not of me. It rebuilds the equations itself and uses only exact arithmetic.
D: A third party can reimplement the check from the bundle with a few dozen lines, because the formula is elementary. That is what gives the bundle its value.
F: What would make it stronger?
A: A second checker written by someone else, in another language, run in CI on the same bundles.
R: backend/cellguard/verify/bundle.py#verify_bundle
=== Hard follow-ups | hard
Q: "A valid proof bundle. So the published table is safe?"
S: No. Valid means the stated bounds are correct for the table and assumptions inside the bundle. It says nothing about safety, and the bundle's table must match what was published.
D: A bundle with exact disclosures verifies perfectly. Verification is about truth of the bounds, classification is a separate step.
F: Could someone forge a valid bundle for a different table?
A: Yes: it would be a correct proof about that other table. The bundle is not signed, so compare its figures with the publication.
R: backend/cellguard/verify/bundle.py#verify_bundle
=== Hard follow-ups | hard
Q: "Total unimodularity means you did not need certificates at all."
S: The theorem says the true LP optimum is integral. It does not say a floating-point program, or my code, computed it correctly.
D: Certificates check the particular run. They also give the user a readable reason and let someone without a solver confirm the result.
F: What is the cost of certificates?
A: Extra time per cell and more data to transfer. For an audit tool that trade is worthwhile.
R: backend/cellguard/solve/bounds.py#_side
=== Hard follow-ups | hard
Q: "Intervals are wide, so the individual is protected."
S: Not necessarily. A wide interval says several values are consistent, not that they are equally likely. Outside knowledge can make one value very likely.
D: The required width is a policy choice by the publisher. A range of 0 to 16 meets width 5, but it is not a probability statement.
F: What measure would you add?
A: Distribution-aware measures need assumptions about how likely each table is, which I do not have. I would keep the honest interval and warn.
R: backend/cellguard/classify/status.py#classify
=== Hard follow-ups | hard
Q: "Your greedy repair could hide far more than needed."
S: Yes, it can. It prefers cheap loops and then drops additions that turn out unnecessary, but it gives no optimality bound.
D: The pruning pass tries removing added cells from the largest value down, keeping a removal only if every protected cell stays wide enough.
F: How would you measure the gap?
A: On small tables, try all subsets to find the true minimum cost and compare. I have not run that experiment, so I cannot quote a ratio.
R: backend/cellguard/repair/search.py#suggest
=== Hard follow-ups | hard
Q: "What did you personally find hardest to get right?"
S: Choose a real one you can explain, for example trusting nothing from the solver: getting the sign of the duals right for upper bounds and checking every answer exactly.
D: HiGHS only minimises here, so maximisation negates the cost and the duals must be negated back. A wrong sign gives a certificate that fails, which the checker exposes immediately.
F: How did you know the sign was right?
A: The golden certificates and property tests only pass when every bound is proven; a wrong sign would leave cells unverified.
R: backend/cellguard/solve/bounds.py#_Model
=== Basics | medium
Q: What is the difference between the two modes?
S: In Prepare mode you have the true counts and choose what to hide. In Check mode the table is already published and the hidden values are unknown.
D: The mode changes the interface only: which cells can be marked, the suppression rule panel, and the fill-totals button. The audit mathematics is identical.
F: Does the audit use the true values in Prepare mode?
A: No. Cells that are hidden are removed from the equations except through the totals, so the result is what an outsider can infer.
R: frontend/src/pages/Configure.tsx#Configure
=== Problem statement | medium
Q: What input does CellGuard refuse, and why is refusal a feature?
S: Missing values, rounded or inconsistent totals, non-integers, negatives and tables over the size limit. Guessing would produce a confident but wrong audit.
D: The mathematics assumes exact integer equations. Silent repair of input would change the question being answered.
F: Real publications often round. What then?
A: Rounded totals become inequalities, which the model does not currently express. It is a reasonable extension using ranged constraints.
R: backend/cellguard/validation/table_checks.py#validate_table
=== Motivation | medium
Q: How is this different from a normal CRUD web project?
S: There are no records to create or edit on a server. The value is in the computation: modelling, optimisation, proof checking and graph algorithms.
D: The web layer is deliberately thin. Most engineering effort is in correctness: validation, verification, tests against brute force and honest failure states.
F: What web-engineering skills does it still show?
A: A typed REST API, streaming, cancellation, process isolation, input limits, a responsive accessible UI, CI and containerisation.
R: backend/cellguard/audit.py#audit
=== Motivation | medium
Q: Who would use this, and have you had real users?
S: The intended users are people publishing small count tables, such as in health or education. It has not been used by real users; it was tested with sample and generated data.
D: I would validate it by asking a data publisher to try a table of their usual shape and see which restrictions block them first.
F: What feedback would change your priorities?
A: If most real tables have rounded totals or linked releases, those matter more than any interface improvement.
R: docs/PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md
