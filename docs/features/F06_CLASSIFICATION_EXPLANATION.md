# F6 — Classification and explanation

**Statuses:** exact (`L = U`), narrow (`U − L <` required width), no disclosure detected under this
model, unverified (any missing proof). "Known small" flags `U ≤ threshold`. Only a verified,
wide-enough interval is shown as a pass.

**Explanation:** a certificate becomes "add these hidden sums, subtract those", plus any cell limit
the sums do not cancel. Equivalent multipliers (a uniform shift between rows and columns of a
connected block) are reduced to the shortest form; the bound is unchanged.

**Acceptance:** boundary tests; the hand certificate reads `(17 + 14) − (13 + 15) = 3`; every
normalised certificate still passes the checker on random tables.
