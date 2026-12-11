# F8 — Repair (complementary suppression)

**User workflow:** exposed sensitive cell → suggested extra cells with the loop that explains why →
accept or reject → re-audit → compare before and after.

**Method (heuristic).** First hide every other cell: if the target is still too narrow it is
*unprotectable* (advise merging categories). Otherwise take the solver's best witness and find the
cheapest loop (Dijkstra) that can move the target by one; hidden cells are free, hiding a published
cell costs its value + 1. Hide the published cells on that loop, recompute, repeat until the width
is reached, then drop additions that were not needed. Every reported interval is checker-verified.

**Not claimed:** the fewest or cheapest cells. Rejected cells are never suggested again. Hiding
cannot withdraw figures that are already public. An attacker who knows this algorithm is not
modelled.

**Sensitive cells:** marked primary cells; if none, every hidden cell except added protective ones.

**Acceptance:** 4×4 repaired with R4·C1 giving [0, 16]; lone hidden cell needs three more;
unprotectable and rejected cases say so; random plans survive a fresh audit and resolve every cell
that hiding everything could resolve.
