# Architecture

One web process, no database, no accounts. The built React app is served by the same FastAPI
process as the API.

```
browser (React, TypeScript)
   │  JSON / CSV, audit results streamed as one JSON object per line
FastAPI  api/            input limits, headers, exports
   │  one child process per heavy request, killed on timeout or disconnect
audit.py ── model/       table + assumptions → Ax = b, l ≤ x ≤ u
         ── solve/       HiGHS finds bounds, duals and witnesses
         ── verify/      independent exact checker (standard library only)
         ── graph/       bridges and loops
         ── classify/    status and plain-language arithmetic
repair/                  loop search for extra cells to hide
io/                      CSV parsing and exports
domain/, validation/     data types and consistency checks
```

## Trust boundary

The solver works in floating point and is not trusted. `verify/` imports nothing from the solver,
and a test enforces that. A result is shown as verified only after the checker accepts it.

## Security and privacy

| Concern | Measure |
|---|---|
| Stored data | Tables are handled in memory; the equation cache is cleared after validation; nothing is written to disk |
| Logs | Request paths and codes only; no table contents or labels |
| Oversized input | 256 KB CSV, 2 MB JSON, 20 MB bundle, counted as bytes arrive; 50×50 cells (20×20 on the demo) |
| Long or stuck work | Child process with a time budget; limited concurrent jobs; stops when the client leaves |
| Hostile CSV or labels | Strict parser; formula prefixes neutralised in exports; HTML report escapes all text |
| Hostile proof bundle | Only small plain fractions are read; checking runs in the child process |
| Browser | Content Security Policy, `nosniff`, no referrer, no caching; no third-party requests |
| Recent audits | Off by default; kept in the browser's `localStorage`; table kept only on a second opt-in |

Not covered: there is no authentication or rate limiting, and the public demo is for synthetic data
only. Put it behind your own access control before using it with real data, or run it locally.

`opentelemetry-api` arrives as a dependency of a library. No exporter or SDK is installed, so no
telemetry is sent.
