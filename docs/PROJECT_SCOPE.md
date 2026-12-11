# Project scope

**Problem.** Suppressed values in published count tables can often be recalculated from the totals.

**Users.** People who publish counts: analysts, clinic or school administrators, survey teams; and
anyone checking a table that is already out.

**In scope (built):** two-way tables with all totals; CSV and manual input; primary suppression by
threshold or by hand; attacker assumptions; exact bounds with certificates and witnesses; graph
view; heuristic repair; exports; proof-bundle verification.

**Out of scope:** three or more dimensions, hierarchies, linked releases, rounding or noise,
averages and magnitudes, spreadsheets (XLSX), user accounts, databases, AI features.

The detailed product specification is
[PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md](PROJECT_FEASIBILITY_AND_PRODUCT_SPEC.md). Differences
from it are recorded in [DECISIONS.md](DECISIONS.md).
