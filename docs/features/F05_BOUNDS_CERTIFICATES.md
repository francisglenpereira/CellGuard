# F5 — LP bounds, witnesses and certificates

**Purpose:** for every hidden cell find the smallest and largest value an outsider cannot rule out,
with proof.

**Mathematics.** `L_i = min x_i`, `U_i = max x_i` subject to `Ax = b`, `l ≤ x ≤ u`. `A` is the
incidence matrix of a bipartite graph, so it is totally unimodular and the LP vertices are integers.
The LP duals are the certificate multipliers; the LP solution is the witness.

**Trust model.** HiGHS only proposes. Multipliers are converted to fractions, the solution is rounded
to integers, and both go to the checker (F4). Any failure leaves the cell **unverified**.

**Errors:** contradictory assumptions or jointly impossible totals raise "infeasible"; an expired
time budget yields unverified cells.

**Acceptance:** golden 4×4 intervals; equality with brute force on random tables with zeros, caps
and lower limits; injected solver failure and wrong duals never produce a verified result.
