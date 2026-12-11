"""Compare CellGuard with exhaustive enumeration on many random small tables.

Usage: python scripts/crosscheck.py [number_of_tables]
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "tests"))

from fixtures_tables import suppressed, table_from  # noqa: E402
from oracle import enumerate_tables  # noqa: E402

from cellguard.domain.config import Config  # noqa: E402
from cellguard.solve.bounds import solve_bounds  # noqa: E402


def main(count: int) -> None:
    rng = random.Random(2026)
    cells_checked = 0
    for number in range(count):
        rows, cols = rng.randint(1, 4), rng.randint(1, 4)
        full = table_from([[rng.randint(0, 5) for _ in range(cols)] for _ in range(rows)])
        everywhere = [(r, c) for r in range(rows) for c in range(cols)]
        hidden = sorted(rng.sample(everywhere, rng.randint(1, min(len(everywhere), 10))))
        table = suppressed(full, hidden)
        _, ranges = enumerate_tables(table, hidden)
        for result in solve_bounds(table, Config()):
            found = (result.lower_bound, result.upper_bound)
            if not result.verified or found != ranges[result.cell]:
                raise SystemExit(f"MISMATCH on table {number}, cell {result.cell}: "
                                 f"{found} instead of {ranges[result.cell]}")
            cells_checked += 1
    print(f"{count} tables, {cells_checked} hidden cells: every verified interval equals "
          "exhaustive enumeration.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
