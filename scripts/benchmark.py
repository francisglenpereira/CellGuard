"""Time full audits (bounds, certificates, witnesses, checks) on random tables. Prints a table."""

import platform
import random
import time

from cellguard.audit import audit
from cellguard.domain.config import Config
from cellguard.domain.table import Table


def table(n: int, hidden: float, rng: random.Random) -> Table:
    full = [[rng.randint(1, 40) for _ in range(n)] for _ in range(n)]
    shown = tuple(tuple(None if rng.random() < hidden else v for v in line) for line in full)
    return Table(tuple(f"r{i}" for i in range(n)), tuple(f"c{i}" for i in range(n)), shown,
                 tuple(map(sum, full)), tuple(map(sum, zip(*full, strict=True))),
                 sum(map(sum, full)))


if __name__ == "__main__":
    print(platform.processor(), "Python", platform.python_version())
    print("| Table | Hidden cells | Verified | Seconds (best of 3) |\n|---|--:|--:|--:|")
    for n, hidden in ((10, 0.3), (20, 0.3), (50, 0.2)):
        sample = table(n, hidden, random.Random(1))
        times = []
        for _ in range(3):
            start = time.perf_counter()
            reports = list(audit(sample, Config()))
            times.append(time.perf_counter() - start)
        verified = sum(r.bounds.verified for r in reports)
        print(f"| {n}×{n} | {len(reports)} | {verified} | {min(times):.2f} |")
