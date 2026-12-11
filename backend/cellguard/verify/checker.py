"""Independent exact verification. No solver, no floating point, no shared model code.

For any rational y, because A x = b:
    x_i = y.b + (e_i - A'y).x
so x_i is at most y.b + sum_j max(r_j * l_j, r_j * u_j) with r = e_i - A'y (min for a lower bound).
"""

import math
from collections.abc import Mapping
from fractions import Fraction
from functools import lru_cache

from cellguard.domain.config import Config
from cellguard.domain.proof import Certificate, LineKey
from cellguard.domain.table import Cell, Table


@lru_cache(maxsize=4)  # inputs are immutable; callers never modify the result
def _equations(table: Table, config: Config) -> tuple[
        dict[LineKey, tuple[int, list[Cell]]], dict[Cell, tuple[int, int]]]:
    """Rebuild b and the rows of A, and the bounds, from the published figures."""
    rows, cols = table.shape
    marked = config.primary | config.complementary
    equations: dict[LineKey, tuple[int, list[Cell]]] = {}
    lines = [(("row", r), table.row_totals[r], [(r, c) for c in range(cols)]) for r in range(rows)]
    lines += [(("col", c), table.col_totals[c], [(r, c) for r in range(rows)])
              for c in range(cols)]
    for key, total, cells in lines:
        hidden = []
        for r, c in cells:
            value = table.values[r][c]
            if value is None or (r, c) in marked:
                hidden.append((r, c))
            else:
                total -= value
        if hidden:
            equations[key] = (total, hidden)
    bounds: dict[Cell, tuple[int, int]] = {}
    for (kind, _), (_, hidden) in equations.items():
        if kind != "row":
            continue
        for r, c in hidden:
            low, high = 0, min(equations["row", r][0], equations["col", c][0])
            if (r, c) in config.primary:
                if config.primary_at_least_one:
                    low = 1
                if config.primary_at_most_threshold:
                    high = min(high, config.threshold)
            bounds[(r, c)] = (low, high)
    return equations, bounds


def hidden_bounds(table: Table, config: Config) -> dict[Cell, tuple[int, int]]:
    return _equations(table, config)[1]


def certified_bound(table: Table, config: Config, cell: Cell, sense: str,
                    multipliers: Mapping[LineKey, Fraction]) -> int:
    """The integer bound that y proves for this cell. Raises ValueError if y is not applicable."""
    equations, bounds = _equations(table, config)
    if sense not in ("lower", "upper"):
        raise ValueError("The bound direction must be 'lower' or 'upper'.")
    if cell not in bounds:
        raise ValueError("The certificate refers to a cell that is not hidden.")
    if not set(multipliers) <= set(equations):
        raise ValueError("The certificate uses an equation that does not exist.")
    residual: dict[Cell, Fraction] = {cell: Fraction(1)}
    value = Fraction(0)
    for key, y in multipliers.items():
        rhs, members = equations[key]
        value += y * rhs
        for member in members:
            residual[member] = residual.get(member, Fraction(0)) - y
    pick = max if sense == "upper" else min
    for member, r in residual.items():
        low, high = bounds[member]
        value += pick(r * low, r * high)
    return math.floor(value) if sense == "upper" else math.ceil(value)


def check_certificate(table: Table, config: Config, certificate: Certificate) -> list[str]:
    try:
        proven = certified_bound(table, config, certificate.cell, certificate.sense,
                                 dict(certificate.multipliers))
    except ValueError as error:
        return [str(error)]
    if proven != certificate.bound:
        return [f"The certificate proves {proven}, not the claimed {certificate.bound}."]
    return []


def check_witness(table: Table, config: Config, cell: Cell, claimed: int,
                  witness: Mapping[Cell, int]) -> list[str]:
    equations, bounds = _equations(table, config)
    if set(witness) != set(bounds):
        return ["The example table does not fill exactly the hidden cells."]
    failures = []
    if any(not low <= witness[c] <= high for c, (low, high) in bounds.items()):
        failures.append("The example table breaks a cell bound.")
    if any(sum(witness[m] for m in members) != rhs for rhs, members in equations.values()):
        failures.append("The example table does not match a published total.")
    if witness.get(cell) != claimed:
        failures.append("The example table does not reach the claimed value.")
    return failures
