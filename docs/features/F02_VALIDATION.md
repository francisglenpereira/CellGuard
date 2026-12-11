# F2 — Validation

**Purpose:** reject contradictory or malformed figures before any mathematics runs.

**Rules:** unique non-empty labels; matching dimensions; counts 0…1,000,000,000;
published cells never exceed a line total; a line with no suppressed cell adds up exactly;
row totals and column totals both add to the grand total.

**Not covered here:** whether *any* integer filling exists when several lines interact. That is
decided by the solver and reported as "infeasible".

**Acceptance:** `backend/tests/unit/test_validation.py` passes; every message names its line.
