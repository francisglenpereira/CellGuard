# F3 — Constraint builder and brute-force oracle

**Purpose:** express "what an outsider knows" as `Ax = b, lower ≤ x ≤ upper, x integer`.

**Model:** one variable per hidden cell; one equation per row or column that has a hidden cell,
with right-hand side `total − published cells`. `upper` is the smaller line residual, capped at the
threshold for primary cells if the attacker knows the rule. `lower` is 0, or 1 under the second
assumption. Hidden true values are never read.

**Sensitive cells:** the primary cells; if none are marked, every hidden cell.

**Oracle:** `backend/tests/oracle.py` enumerates every consistent integer table. It shares no code
with the application and is the reference for later features.

**Acceptance:** golden equations for the 4×4 table; the oracle finds 168 tables; the true table
satisfies the model on random cases.
