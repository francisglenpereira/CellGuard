"""Turn a certificate into "add these hidden sums, subtract those"."""

from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction

from cellguard.domain.config import Config
from cellguard.domain.proof import Certificate, LineKey
from cellguard.domain.table import Cell, Table
from cellguard.model.system import System, build_system


@dataclass(frozen=True)
class Term:
    line: LineKey
    coefficient: Fraction
    total: int  # published total of the line
    published: int  # sum of the published cells in the line
    hidden_sum: int  # total - published


@dataclass(frozen=True)
class Adjustment:
    """A cell the sums do not cancel; its own limit is used instead."""

    cell: Cell
    coefficient: Fraction
    limit: int
    contribution: Fraction


@dataclass(frozen=True)
class Explanation:
    terms: tuple[Term, ...]
    adjustments: tuple[Adjustment, ...]
    value: int
    arithmetic: str


def _components(system: System) -> list[list[LineKey]]:
    lines_of: dict[int, list[LineKey]] = defaultdict(list)
    for line in system.lines:
        for member in line.members:
            lines_of[member].append((line.kind, line.index))
    parent: dict[LineKey, LineKey] = {(x.kind, x.index): (x.kind, x.index) for x in system.lines}

    def find(key: LineKey) -> LineKey:
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    for first, second in lines_of.values():
        parent[find(first)] = find(second)
    groups: dict[LineKey, list[LineKey]] = defaultdict(list)
    for key in parent:
        groups[find(key)].append(key)
    return list(groups.values())


def normalise(system: System, certificate: Certificate) -> Certificate:
    """Pick the simplest equivalent y.

    Adding t to every row multiplier of a connected block and subtracting t from every column
    multiplier changes neither A'y nor y.b, so the proven bound is the same.
    """
    y = dict(certificate.multipliers)
    for block in _components(system):
        def shifted(t: Fraction, block: list[LineKey] = block) -> dict[LineKey, Fraction]:
            return {k: y.get(k, Fraction(0)) + (t if k[0] == "row" else -t) for k in block}

        candidates = {Fraction(0)}
        candidates |= {-y.get(k, Fraction(0)) if k[0] == "row" else y.get(k, Fraction(0))
                       for k in block}

        def cost(t: Fraction) -> tuple[int, int, int, Fraction]:
            values = shifted(t)
            return (sum(v != 0 for v in values.values()), sum(v < 0 for v in values.values()),
                    -sum(v > 0 for k, v in values.items() if k[0] == "row"), abs(t))

        y.update(shifted(min(candidates, key=cost)))
    return replace(certificate,
                   multipliers=tuple(sorted((k, v) for k, v in y.items() if v)))


def _text(value: Fraction | int) -> str:
    return str(value).replace("-", "−")


def _sum(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else f"({' + '.join(parts)})"


def _arithmetic(terms: list[Term], adjustments: list[Adjustment], value: int) -> str:
    def piece(coefficient: Fraction, number: int) -> str:
        size = abs(coefficient)
        return _text(number) if size == 1 else f"{size}×{number}"

    plus = [piece(t.coefficient, t.hidden_sum) for t in terms if t.coefficient > 0]
    minus = [piece(t.coefficient, t.hidden_sum) for t in terms if t.coefficient < 0]
    plus += [piece(a.coefficient, a.limit) for a in adjustments if a.contribution > 0]
    minus += [piece(a.coefficient, a.limit) for a in adjustments if a.contribution < 0]
    left = _sum(plus) if plus else "0"
    if minus:
        left += f" − {_sum(minus)}"
    return f"{left} = {_text(value)}"


def explain(table: Table, config: Config, certificate: Certificate) -> Explanation:
    system = build_system(table, config)
    y = dict(certificate.multipliers)
    residual: dict[int, Fraction] = defaultdict(Fraction)
    residual[system.cells.index(certificate.cell)] = Fraction(1)
    terms: list[Term] = []
    for line in system.lines:
        key: LineKey = (line.kind, line.index)
        if not y.get(key):
            continue
        for member in line.members:
            residual[member] -= y[key]
        total = (table.row_totals if line.kind == "row" else table.col_totals)[line.index]
        terms.append(Term(key, y[key], total, total - line.rhs, line.rhs))
    terms.sort(key=lambda t: (t.coefficient < 0, t.line[0] != "row", t.line[1]))
    adjustments: list[Adjustment] = []
    for i, r in sorted(residual.items()):
        if not r:
            continue
        low, high = system.lower[i], system.upper[i]
        use_high = (r > 0) == (certificate.sense == "upper")
        limit = high if use_high else low
        adjustments.append(Adjustment(system.cells[i], r, limit, r * limit))
    return Explanation(tuple(terms), tuple(adjustments), certificate.bound,
                       _arithmetic(terms, adjustments, certificate.bound))
