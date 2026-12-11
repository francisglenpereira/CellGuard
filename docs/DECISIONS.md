# Decisions

The approved MVP is the feasibility specification. Where the earlier research report differs, the
specification wins.

| # | Decision | Reason |
|--:|---|---|
| 1 | No database, XLSX, linked tables, Benders or SQLite, although the research report mentions them | Excluded by specification §11 |
| 2 | Commit with the already configured Git identity | It is the owner's own address and appears on their résumé |
| 3 | No `LICENSE` file yet | Specification recommends MIT but the owner has not confirmed it |
| 4 | Spec roadmap numbering (F0–F12) rather than the 30-step list in the build request | Same work, grouped; the request allows combining coupled tasks |
| 5 | CSV is sent as the raw request body; `python-multipart` removed | Nothing is spooled to disk, and one dependency less |
| 6 | Time budget 60 s, 2 concurrent solver processes, 50×50 by default; all configurable by environment | Specification requires limits without fixing values |
| 7 | Exports recompute the audit on the server | A stateless server must not trust findings sent by the client |
| 8 | Recent audits use `localStorage`, not IndexedDB | A few small records; same privacy; simpler to test |
| 9 | TypeScript 6.0.3 | typescript-eslint does not yet accept TypeScript 7 |
| 10 | No router, state or graph library | One short flow; hand-written SVG |
| 11 | The feasibility check clears its equation cache, and bundle verification runs in the solver process | No table stays in server memory between requests; slow input cannot stall the server |
| 12 | Limitations live in `docs/KNOWN_LIMITATIONS.md`; no second limitations file | One place to keep current |
| 13 | MIT licence, chosen by the owner on 2026-12-11 | Replaces entry 3 |
| 14 | Source Serif 4 and Source Sans 3, shipped with the app (OFL) | Same look on every system, still no outside requests |
