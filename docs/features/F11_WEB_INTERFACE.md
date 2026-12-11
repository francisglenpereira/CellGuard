# F11 — Web interface

**Screens:** Home (new audit, samples, opt-in recent audits, limits) → New audit (name, description,
mode) → Table (CSV upload, grid editor, template, add/remove rows and columns, fill totals,
validate) → Protection (hide/mark cells, threshold rule, required width, attacker assumptions) →
Results with Table, Graph, Repair and Export views and a proof panel per cell.

**Rules:** a blank is never zero; an unfinished, cancelled or failed run is never shown as a pass;
status is text and icon, not colour alone; results can be cancelled and re-run; no third-party
requests, fonts or analytics.

**Look:** suppressed cells are hatched like a printed table, a proven leak is outlined in red with
its arithmetic beside it. System fonts only.

**Tests:** draft logic and screen behaviour with Vitest and Testing Library (HTTP responses recorded
from the real backend); Playwright drives the real server and solver.

**Checked by eye:** desktop (800 px) and phone (375 px) widths. Not checked: screen readers, Firefox,
Safari.
