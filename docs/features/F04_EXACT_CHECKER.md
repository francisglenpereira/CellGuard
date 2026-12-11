# F4 — Exact certificate and witness checker

**Purpose:** decide whether a claimed bound is proven, without trusting the solver.

**Mathematics.** Since `Ax = b`, for any rational `y`: `x_i = y·b + (e_i − Aᵀy)·x`. Bounding each
term of the second part by the cell's own limits gives a valid upper (or lower) bound. A poor `y`
gives a weak bound, never a false one. A **witness** is an integer filling that satisfies every
equation and reaches the bound; certificate plus witness shows the bound is exact.

**Independence:** `verify/` rebuilds `A`, `b` and the bounds from the table and imports only the
standard library and `domain/`. A test enforces this.

**Acceptance:** hand certificate for the 4×4 table proves R1·C3 = 3; altered claims, multipliers
and witnesses are rejected.
