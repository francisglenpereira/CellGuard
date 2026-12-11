# F9 — Exports

| File | Contents | Hidden values |
|---|---|---|
| Protected table (CSV) | what may be published | never |
| Findings (CSV) | status and interval per hidden cell | derived intervals; exact findings reveal the value |
| Report (HTML) | table, threat model, arithmetic, repair decisions, limits; self-contained, printable | as above, with a warning |
| Proof bundle (JSON) | published view, settings, certificates, example tables | no original values |

CSV labels beginning `= + - @` are prefixed with `'`. All HTML text is escaped; no external links.
`verify/bundle.py` re-checks a bundle offline and rejects changed, incomplete or malformed files.

**Note:** the report and bundle record which cells are primary. Keep them internal.
