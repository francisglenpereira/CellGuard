"""The audit: bounds, proofs, status and explanation for every hidden cell."""

from collections.abc import Iterator
from dataclasses import dataclass, replace

from cellguard.classify.explain import Explanation, explain, normalise
from cellguard.classify.status import Status, classify
from cellguard.domain.config import Config
from cellguard.domain.table import Cell, Table
from cellguard.model.system import System, build_system
from cellguard.solve.bounds import CellBounds, Side, solve_bounds


@dataclass(frozen=True)
class CellReport:
    cell: Cell
    status: Status
    sensitive: bool
    known_small: bool  # upper bound within the threshold: the count is known to be small
    bounds: CellBounds
    lower_explanation: Explanation | None
    upper_explanation: Explanation | None


def _tidy(system: System, side: Side | None) -> Side | None:
    return replace(side, certificate=normalise(system, side.certificate)) if side else None


def audit(table: Table, config: Config, deadline: float | None = None) -> Iterator[CellReport]:
    system = build_system(table, config)
    for found in solve_bounds(table, config, deadline):
        bounds = CellBounds(found.cell, _tidy(system, found.lower), _tidy(system, found.upper))
        lower, upper = (explain(table, config, s.certificate) if s else None
                        for s in (bounds.lower, bounds.upper))
        yield CellReport(
            cell=found.cell,
            status=classify(bounds.lower_bound, bounds.upper_bound, config.required_width),
            sensitive=found.cell in system.sensitive,
            known_small=bounds.upper_bound is not None and bounds.upper_bound <= config.threshold,
            bounds=bounds,
            lower_explanation=lower,
            upper_explanation=upper,
        )
