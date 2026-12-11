"""Hidden cells as edges between row and column vertices."""

from collections import defaultdict, deque
from collections.abc import Iterable, Mapping
from fractions import Fraction

from cellguard.domain.proof import LineKey
from cellguard.domain.table import Cell
from cellguard.model.system import System

Cycle = tuple[tuple[Cell, int], ...]  # (cell, +1 or -1) around a loop


def _adjacency(cells: Iterable[Cell]) -> dict[LineKey, list[tuple[LineKey, Cell]]]:
    graph: dict[LineKey, list[tuple[LineKey, Cell]]] = defaultdict(list)
    for r, c in cells:
        graph[("row", r)].append((("col", c), (r, c)))
        graph[("col", c)].append((("row", r), (r, c)))
    return graph


def find_bridges(cells: Iterable[Cell]) -> set[Cell]:
    """Tarjan's low-link algorithm, written iteratively. Linear time."""
    graph = _adjacency(cells)
    order: dict[LineKey, int] = {}
    low: dict[LineKey, int] = {}
    bridges: set[Cell] = set()
    for root in graph:
        if root in order:
            continue
        order[root] = low[root] = len(order)
        stack: list[tuple[LineKey, Cell | None, int]] = [(root, None, 0)]
        while stack:
            node, via, position = stack.pop()
            if position < len(graph[node]):
                stack.append((node, via, position + 1))
                neighbour, edge = graph[node][position]
                if edge == via:
                    continue
                if neighbour in order:
                    low[node] = min(low[node], order[neighbour])
                else:
                    order[neighbour] = low[neighbour] = len(order)
                    stack.append((neighbour, edge, 0))
            elif via is not None:
                parent = stack[-1][0]
                low[parent] = min(low[parent], low[node])
                if low[node] > order[parent]:
                    bridges.add(via)
    return bridges


def shift_cycle(system: System, witness: Mapping[Cell, int], i: int) -> Cycle | None:
    """A loop through cell i along which values can move by 1 while all totals stay the same.

    Residual graph: row -> column means the cell can go up, column -> row means it can go down.
    No such loop exists exactly when the cell's value is fixed.
    """
    target = system.cells[i]
    arcs: dict[LineKey, list[tuple[LineKey, Cell, int]]] = defaultdict(list)
    limits = zip(system.cells, system.lower, system.upper, strict=True)
    for cell, lower, upper in limits:
        if cell == target:
            continue
        if witness[cell] < upper:
            arcs[("row", cell[0])].append((("col", cell[1]), cell, 1))
        if witness[cell] > lower:
            arcs[("col", cell[1])].append((("row", cell[0]), cell, -1))
    row: LineKey = ("row", target[0])
    col: LineKey = ("col", target[1])
    for delta, start, goal, room in ((1, col, row, witness[target] < system.upper[i]),
                                     (-1, row, col, witness[target] > system.lower[i])):
        if not room:
            continue
        came: dict[LineKey, tuple[LineKey, Cell, int] | None] = {start: None}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for neighbour, cell, step in arcs[node]:
                if neighbour not in came:
                    came[neighbour] = (node, cell, step)
                    queue.append(neighbour)
        if goal not in came:
            continue
        path: list[tuple[Cell, int]] = []
        node = goal
        while (link := came[node]) is not None:
            node, cell, step = link
            path.append((cell, step))
        return ((target, delta), *reversed(path))
    return None


def bridge_multipliers(system: System, cell: Cell) -> dict[LineKey, Fraction]:
    """For a bridge: y = +1 on one side's rows (or columns), -1 on the other kind.

    All other edges inside that side cancel, so A'y is exactly the unit vector of the bridge.
    """
    graph = _adjacency(c for c in system.cells if c != cell)

    def side(start: LineKey) -> set[LineKey]:
        seen, queue = {start}, [start]
        while queue:
            for neighbour, _ in graph.get(queue.pop(), []):
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append(neighbour)
        return seen

    row_side, col_side = side(("row", cell[0])), side(("col", cell[1]))
    chosen, positive = ((row_side, "row") if len(row_side) <= len(col_side) else (col_side, "col"))
    return {key: Fraction(1 if key[0] == positive else -1) for key in chosen}
