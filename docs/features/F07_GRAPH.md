# F7 — Graph, bridges and cycles

**Model:** one vertex per row and column, one edge per hidden cell.

**Bridges:** own iterative Tarjan (NetworkX only as a test oracle). A bridge has no cycle, so when
values are strictly inside their limits it is fixed (Gusfield 1988). Its proof is the cut: add the
totals on one side, subtract the totals on the other.

**Zeros and caps:** the residual graph is directed (up only below the upper limit, down only above
the lower limit). A cell is fixed exactly when no directed cycle passes through it. The cycle found
is shown to the user as the way values can shift.

**Acceptance:** agreement with NetworkX on random graphs; cycle existence equals non-exactness
against solver results on random tables; applying a cycle yields another valid table.
