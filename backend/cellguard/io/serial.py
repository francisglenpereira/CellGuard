"""Plain-dict forms of the domain objects, shared by the API and the exports."""

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

from cellguard.audit import CellReport
from cellguard.classify.explain import Explanation
from cellguard.domain.config import Config
from cellguard.domain.table import Cell, Table
from cellguard.model.system import hidden_cells
from cellguard.solve.bounds import Side


def published_view(table: Table, config: Config) -> Table:
    """What an outsider sees: every hidden value removed."""
    hidden = set(hidden_cells(table, config))
    return replace(table, values=tuple(
        tuple(None if (r, c) in hidden else v for c, v in enumerate(line))
        for r, line in enumerate(table.values)))


def table_dict(table: Table) -> dict[str, Any]:
    return {"row_labels": list(table.row_labels), "col_labels": list(table.col_labels),
            "values": [list(line) for line in table.values],
            "row_totals": list(table.row_totals), "col_totals": list(table.col_totals),
            "grand_total": table.grand_total}


def config_dict(config: Config) -> dict[str, Any]:
    return {"required_width": config.required_width, "threshold": config.threshold,
            "primary": sorted(map(list, config.primary)),
            "complementary": sorted(map(list, config.complementary)),
            "primary_at_most_threshold": config.primary_at_most_threshold,
            "primary_at_least_one": config.primary_at_least_one}


def _proof(side: Side | None, order: Sequence[Cell],
           witnesses: dict[tuple[int, ...], int]) -> dict[str, Any] | None:
    if side is None:
        return None
    filling = tuple(side.witness[c] for c in order)
    return {"bound": side.certificate.bound,
            "multipliers": [[kind, index, str(value)]
                            for (kind, index), value in side.certificate.multipliers],
            "witness": witnesses.setdefault(filling, len(witnesses))}


def _explanation(explanation: Explanation | None) -> dict[str, Any] | None:
    if explanation is None:
        return None
    return {"value": explanation.value, "arithmetic": explanation.arithmetic,
            "terms": [{"kind": t.line[0], "index": t.line[1], "coefficient": str(t.coefficient),
                       "total": t.total, "published": t.published, "hidden_sum": t.hidden_sum}
                      for t in explanation.terms],
            "adjustments": [{"cell": list(a.cell), "coefficient": str(a.coefficient),
                             "limit": a.limit, "contribution": str(a.contribution)}
                            for a in explanation.adjustments]}


class Encoder:
    """Encodes reports one at a time. Identical example tables are stored once."""

    def __init__(self, order: Sequence[Cell]) -> None:
        self.order = list(order)  # witness vectors list values in this cell order
        self._witnesses: dict[tuple[int, ...], int] = {}
        self._sent = 0

    def finding(self, report: CellReport) -> dict[str, Any]:
        bounds = report.bounds
        encoded = {
            "cell": list(report.cell), "status": str(report.status),
            "sensitive": report.sensitive, "known_small": report.known_small,
            "bridge": report.bridge,
            "cycle": [{"cell": list(c), "delta": d} for c, d in report.cycle]
            if report.cycle else None,
            "lower": _proof(bounds.lower, self.order, self._witnesses),
            "upper": _proof(bounds.upper, self.order, self._witnesses),
            "lower_explanation": _explanation(report.lower_explanation),
            "upper_explanation": _explanation(report.upper_explanation),
        }
        fresh = list(self._witnesses)[self._sent:]
        self._sent += len(fresh)
        encoded["new_witnesses"] = [list(w) for w in fresh]
        return encoded
