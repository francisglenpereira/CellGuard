# Testing

| Layer | Command | What it checks |
|---|---|---|
| Backend lint and types | `ruff check backend`, then `mypy` in `backend/` | style, strict typing |
| Backend tests | `pytest` in `backend/` | units, properties (Hypothesis), enumeration oracle, API, cancellation |
| Frontend | `npm run lint`, `npm run typecheck`, `npm test` in `frontend/` | draft logic and screens |
| Browser | `npm ci`, `npx playwright install chromium`, `npx playwright test` in `e2e/` | real server, solver and browser |
| Correctness sweep | `python scripts/crosscheck.py 3000` | intervals against exhaustive enumeration |
| Documentation | `npx playwright test docs.spec.ts` in `e2e/` | practice site, manual and guide: features, links, phone width |
| Smoke | `bash scripts/smoke.sh http://127.0.0.1:8000` | a running instance |

Mathematical tests always use the real solver. The frontend tests replay HTTP responses recorded
from the real backend.

Last local measurement (2026-12-12): 134 backend tests with 90% line-and-branch coverage, 24
frontend tests, 7 application browser tests and 16 documentation tests. Coverage of the checker, graph and explanation modules is 100%.
Lines run only inside child processes are not counted.

The HTML documents and the question data are generated. After editing anything in
`docs/tools/content/` or `docs/USER_MANUAL.md`, run `npm ci` and `npm run build` in `docs/tools/`
(it uses the Chromium installed for `e2e/`).

Not tested: screen readers, Firefox, Safari, load from many simultaneous users.
