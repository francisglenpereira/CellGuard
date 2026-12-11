"""Lower and upper bounds for every hidden cell, using HiGHS.

The solver is only a proposer: each bound is kept only if the exact checker accepts both its
certificate and its witness. Otherwise the cell is reported as unverified.
"""

import time
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from fractions import Fraction

import highspy

from cellguard.domain.config import Config
from cellguard.domain.proof import Certificate, LineKey, Sense
from cellguard.domain.table import Cell, Table
from cellguard.model.system import System, build_system
from cellguard.verify.checker import check_certificate, check_witness


class InfeasibleError(ValueError):
    """No integer table matches the published figures and assumptions."""


@dataclass(frozen=True)
class Side:
    certificate: Certificate
    witness: dict[Cell, int]


@dataclass(frozen=True)
class CellBounds:
    cell: Cell
    lower: Side | None
    upper: Side | None

    @property
    def lower_bound(self) -> int | None:
        return self.lower.certificate.bound if self.lower else None

    @property
    def upper_bound(self) -> int | None:
        return self.upper.certificate.bound if self.upper else None

    @property
    def verified(self) -> bool:
        return self.lower is not None and self.upper is not None


class _Model:
    def __init__(self, system: System) -> None:
        self.system = system
        self.highs = highspy.Highs()  # type: ignore[no-untyped-call]
        self.highs.setOptionValue("output_flag", False)
        self.highs.setOptionValue("solver", "simplex")
        for low, high in zip(system.lower, system.upper, strict=True):
            self.highs.addCol(0.0, low, high, 0, [], [])
        for line in system.lines:
            k = len(line.members)
            self.highs.addRow(line.rhs, line.rhs, k, list(line.members), [1.0] * k)

    def _run(self, deadline: float | None) -> highspy.HighsModelStatus | None:
        if deadline is not None:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            self.highs.setOptionValue("time_limit", self.highs.getRunTime() + left)
        self.highs.run()
        return self.highs.getModelStatus()

    def feasible(self, deadline: float | None) -> bool | None:
        status = self._run(deadline)
        if status == highspy.HighsModelStatus.kInfeasible:
            return False
        return True if status == highspy.HighsModelStatus.kOptimal else None

    def optimise(self, i: int, sense: Sense,
                 deadline: float | None) -> tuple[list[float], list[float]] | None:
        """Return (x, y) for min x_i or max x_i, with y oriented for the checker."""
        sign = 1.0 if sense == "lower" else -1.0
        self.highs.changeColCost(i, sign)
        try:
            if self._run(deadline) != highspy.HighsModelStatus.kOptimal:
                return None
            solution = self.highs.getSolution()
            return list(solution.col_value), [sign * d for d in solution.row_dual]
        finally:
            self.highs.changeColCost(i, 0.0)


def _side(model: _Model, table: Table, config: Config, i: int, sense: Sense,
          deadline: float | None) -> Side | None:
    found = model.optimise(i, sense, deadline)
    if found is None:
        return None
    x, y = found
    system = model.system
    cell = system.cells[i]
    witness = {c: round(v) for c, v in zip(system.cells, x, strict=True)}
    multipliers: tuple[tuple[LineKey, Fraction], ...] = tuple(
        ((line.kind, line.index), value)
        for line, d in zip(system.lines, y, strict=True)
        if (value := Fraction(d).limit_denominator(1000)))
    certificate = Certificate(cell, sense, witness[cell], multipliers)
    if (check_certificate(table, config, certificate)
            or check_witness(table, config, cell, certificate.bound, witness)):
        return None
    return Side(certificate, witness)


def solve_bounds(table: Table, config: Config, deadline: float | None = None,
                 only: Collection[Cell] | None = None) -> Iterator[CellBounds]:
    """Yield results cell by cell. `deadline` is a time.monotonic() value."""
    system = build_system(table, config)
    if not system.cells:
        return
    if any(low > high for low, high in zip(system.lower, system.upper, strict=True)):
        raise InfeasibleError("The assumptions cannot all be true for these totals.")
    model = _Model(system)
    if model.feasible(deadline) is False:
        raise InfeasibleError("No table of whole numbers matches these totals and assumptions.")
    for i, cell in enumerate(system.cells):
        if only is not None and cell not in only:
            continue
        yield CellBounds(cell, _side(model, table, config, i, "lower", deadline),
                         _side(model, table, config, i, "upper", deadline))
