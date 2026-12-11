"""Complementary suppression: a heuristic, with no claim of optimality.

To widen an exposed cell we need a loop through it along which values can shift by one. Starting
from the solver's best witness, the cheapest such loop (Dijkstra; hidden cells are free, hiding a
published cell costs its value + 1) names the next cells to hide. This is the augmenting-path idea
from network flows, so if hiding everything would work, the search does not get stuck. A final pass
drops additions that turned out to be unnecessary.
"""

import heapq
from collections.abc import Mapping
from dataclasses import dataclass, replace

from cellguard.domain.config import Config
from cellguard.domain.proof import LineKey
from cellguard.domain.table import Cell, Table
from cellguard.graph.analysis import Cycle
from cellguard.model.system import build_system, hidden_cells
from cellguard.solve.bounds import CellBounds, solve_bounds


@dataclass(frozen=True)
class Step:
    target: Cell
    cycle: Cycle  # the loop that this step opened
    added: tuple[Cell, ...]


@dataclass(frozen=True)
class Plan:
    added: tuple[Cell, ...]
    steps: tuple[Step, ...]
    before: dict[Cell, tuple[int, int]]
    after: dict[Cell, tuple[int, int]]
    unresolved: dict[Cell, str]  # "unprotectable" | "unverified"


def _with(config: Config, cells: set[Cell]) -> Config:
    return replace(config, complementary=config.complementary | frozenset(cells))


def _bounds(table: Table, config: Config, cells: list[Cell],
            deadline: float | None) -> dict[Cell, CellBounds]:
    return {b.cell: b for b in solve_bounds(table, config, deadline, only=cells)}


def _width(bounds: CellBounds) -> int | None:
    if not bounds.verified:
        return None
    assert bounds.lower_bound is not None and bounds.upper_bound is not None
    return bounds.upper_bound - bounds.lower_bound


def _cheapest_loop(table: Table, config: Config, target: Cell, delta: int,
                   witness: Mapping[Cell, int],
                   rejected: frozenset[Cell]) -> tuple[int, Cycle] | None:
    """Cheapest loop that moves `target` by `delta`, possibly through published cells."""
    arcs: dict[LineKey, list[tuple[int, LineKey, Cell, int]]] = {}
    rows, cols = table.shape

    def limits(cell: Cell) -> tuple[bool, bool, int] | None:
        value = witness.get(cell)
        cost = 0
        if value is None:
            value = table.values[cell[0]][cell[1]]
            if value is None or cell in rejected:
                return None
            cost = value + 1
        primary = cell in config.primary
        top = config.threshold if primary and config.primary_at_most_threshold else None
        bottom = 1 if primary and config.primary_at_least_one else 0
        return top is None or value < top, value > bottom, cost

    for r in range(rows):
        for c in range(cols):
            found = limits((r, c))
            if (r, c) == target or found is None:
                continue
            up, down, cost = found
            if up:
                arcs.setdefault(("row", r), []).append((cost, ("col", c), (r, c), 1))
            if down:
                arcs.setdefault(("col", c), []).append((cost, ("row", r), (r, c), -1))

    own = limits(target)
    assert own is not None
    if not own[0 if delta > 0 else 1]:
        return None
    row: LineKey = ("row", target[0])
    col: LineKey = ("col", target[1])
    start, goal = (col, row) if delta > 0 else (row, col)
    best: dict[LineKey, int] = {start: 0}
    came: dict[LineKey, tuple[LineKey, Cell, int]] = {}
    queue: list[tuple[int, LineKey]] = [(0, start)]
    while queue:
        distance, node = heapq.heappop(queue)
        if node == goal:
            path: list[tuple[Cell, int]] = []
            while node != start:
                node, cell, step = came[node]
                path.append((cell, step))
            return distance, ((target, delta), *reversed(path))
        if distance > best[node]:
            continue
        for cost, neighbour, cell, step in arcs.get(node, []):
            if distance + cost < best.get(neighbour, distance + cost + 1):
                best[neighbour] = distance + cost
                came[neighbour] = (node, cell, step)
                heapq.heappush(queue, (distance + cost, neighbour))
    return None


def suggest(table: Table, config: Config, rejected: frozenset[Cell] = frozenset(),
            deadline: float | None = None) -> Plan:
    sensitive = sorted(build_system(table, config).sensitive)
    need = config.required_width
    start = _bounds(table, config, sensitive, deadline)
    unresolved = {c: "unverified" for c, b in start.items() if _width(b) is None}
    exposed = [c for c, b in start.items() if (w := _width(b)) is not None and w < need]
    before = {c: (start[c].lower_bound, start[c].upper_bound) for c in exposed}

    hidden = set(hidden_cells(table, config))
    rows, cols = table.shape
    available = {(r, c) for r in range(rows) for c in range(cols)} - hidden - rejected
    if exposed:  # can any choice work at all?
        best = _bounds(table, _with(config, available), exposed, deadline)
        for cell in exposed:
            width = _width(best[cell])
            if width is None or width < need:
                unresolved[cell] = "unverified" if width is None else "unprotectable"

    added: set[Cell] = set()
    steps: list[Step] = []
    targets = [c for c in exposed if c not in unresolved]
    for target in targets:
        while True:
            current = _bounds(table, _with(config, added), [target], deadline)[target]
            width = _width(current)
            if width is None:
                unresolved[target] = "unverified"
                break
            if width >= need:
                break
            assert current.lower is not None and current.upper is not None
            loops = [found for delta, side in ((1, current.upper), (-1, current.lower))
                     if (found := _cheapest_loop(table, _with(config, added), target, delta,
                                                 side.witness, rejected))]
            if not loops:
                unresolved[target] = "unprotectable"
                break
            _, cycle = min(loops, key=lambda item: (item[0], len(item[1])))
            new = tuple(sorted({c for c, _ in cycle} - hidden - added))
            if not new:
                unresolved[target] = "unverified"
                break
            added.update(new)
            steps.append(Step(target, cycle, new))

    protected = [c for c in targets if c not in unresolved]
    for cell in sorted(added, key=lambda c: -(table.values[c[0]][c[1]] or 0)):
        trial = _bounds(table, _with(config, added - {cell}), protected, deadline)
        if all((w := _width(b)) is not None and w >= need for b in trial.values()):
            added.discard(cell)

    final = _bounds(table, _with(config, added), exposed, deadline) if exposed else {}
    after = {c: (b.lower_bound, b.upper_bound) for c, b in final.items() if b.verified}
    steps = [Step(s.target, s.cycle, kept) for s in steps
             if (kept := tuple(c for c in s.added if c in added))]
    return Plan(tuple(sorted(added)), tuple(steps), before, after, unresolved)  # type: ignore[arg-type]
