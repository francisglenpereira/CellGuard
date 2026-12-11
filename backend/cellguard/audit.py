"""The audit: bounds, proofs, status and explanation for every hidden cell."""

from collections.abc import Iterator
from dataclasses import dataclass, replace

from cellguard.classify.explain import Explanation, explain, normalise
from cellguard.classify.status import Status, classify
from cellguard.domain.config import Config
from cellguard.domain.table import Cell, Table
from cellguard.graph.analysis import Cycle, bridge_multipliers, find_bridges, shift_cycle
from cellguard.model.system import System, build_system
from cellguard.solve.bounds import CellBounds, Side, solve_bounds
from cellguard.verify.checker import check_certificate


@dataclass(frozen=True)
class CellReport:
    cell: Cell
    status: Status
    sensitive: bool
    known_small: bool  # upper bound within the threshold: the count is known to be small
    bounds: CellBounds
    lower_explanation: Explanation | None
    upper_explanation: Explanation | None
    bridge: bool  # the cell's edge is a bridge of the hidden-cell graph
    cycle: Cycle | None  # a loop along which the value can move


def _tidy(table: Table, config: Config, system: System, side: Side | None,
          bridge: bool) -> Side | None:
    if side is None:
        return None
    certificate = side.certificate
    if bridge:  # prefer the cut proof when it proves the same bound: it is pure add/subtract
        cut = replace(certificate, multipliers=tuple(sorted(
            bridge_multipliers(system, certificate.cell).items())))
        if not check_certificate(table, config, cut):
            return replace(side, certificate=cut)
    return replace(side, certificate=normalise(system, certificate))


def audit(table: Table, config: Config, deadline: float | None = None) -> Iterator[CellReport]:
    system = build_system(table, config)
    bridges = find_bridges(system.cells)
    witness: dict[Cell, int] | None = None
    for i, found in enumerate(solve_bounds(table, config, deadline)):
        bridge = found.cell in bridges
        bounds = CellBounds(found.cell, _tidy(table, config, system, found.lower, bridge),
                            _tidy(table, config, system, found.upper, bridge))
        side = found.lower or found.upper
        witness = witness or (side.witness if side else None)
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
            bridge=bridge,
            cycle=shift_cycle(system, witness, i) if witness else None,
        )
