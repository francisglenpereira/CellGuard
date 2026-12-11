# Mathematical foundations

Everything here is small enough to redo on a whiteboard with the 4×4 sample.

## The model

Each hidden cell is an unknown non-negative integer `x`. Each row or column with a hidden cell
gives one equation:

> sum of the hidden cells in the line = printed total − sum of the published cells in the line

Together: `Ax = b`, `l ≤ x ≤ u`. The lower limit is 0 and the upper limit is the smaller of the two
line remainders. If the user states that the attacker knows sensitive cells are at least 1, or at
most the threshold `k`, those limits tighten.

For each hidden cell we want `min x_i` and `max x_i` over all integer solutions.

## Why a linear program gives integer answers

`A` is the incidence matrix of a bipartite graph (rows on one side, columns on the other, one edge
per hidden cell). Such matrices are *totally unimodular*: every square submatrix has determinant
−1, 0 or 1. With integer `b`, `l` and `u`, every vertex of the feasible region is then an integer
point. So the linear program's minimum and maximum are attained by real integer tables, and no
integer-programming search is needed.

## Certificates: why a bound cannot be beaten

Take any numbers `y`, one per equation, and set `r = e_i − Aᵀy`, where `e_i` picks out cell `i`.
For every feasible `x`:

```
x_i = (Aᵀy)·x + r·x = y·b + r·x
```

and `r·x` is at most the sum of `max(r_j·l_j, r_j·u_j)`. So

> `x_i ≤ y·b + Σ max(r_j l_j, r_j u_j)`

For the lower bound use `min` and reverse the inequality. This holds for **any** `y`, so the checker
does not have to trust the solver: it only does this arithmetic, with exact fractions, and compares.

## Witnesses: why a bound is reached

A witness is a complete integer filling of the hidden cells that satisfies every equation and
limit and gives cell `i` the claimed value. The checker tests it line by line.

A cell is **verified** only if both bounds have a certificate and a witness. Certificate means the
value cannot go further; witness means it can go that far. Together the interval is exact.

## Example

In the sample, the hidden cells of R1 and R2 and of C1 and C2 overlap except for R1,C3:

```
(R1 hidden + R2 hidden) − (C1 hidden + C2 hidden) = (17 + 14) − (13 + 15) = 3
```

The four cells in the overlap cancel and only R1,C3 remains, so it is 3.

## Status of a cell

With required width `w` and verified interval `[L, U]`:

| Status | Rule |
|---|---|
| Exactly disclosed | `L = U` |
| Narrow | `U − L < w` |
| No disclosure detected | `U − L ≥ w` |
| Unverified | a certificate or witness is missing |

## The graph view

Read each hidden cell as an edge between its row and its column. Changing values while keeping all
totals means adding and subtracting alternately around a closed loop.

- An edge on no loop is a **bridge**. Removing it splits the graph, and subtracting the equations of
  one side from each other fixes its value. Bridges are found with Tarjan's algorithm.
- The converse is not true: a cell on a loop can still be fixed, because every value around the loop
  may already be at a limit. So bridges are used to explain, never to declare a cell safe.

## Repair

An exposed cell becomes freer if there is a loop through it along which values can move by one.
Starting from a witness, Dijkstra's algorithm finds the cheapest such loop, where using a hidden
cell is free and hiding a published cell costs its value plus one. The new cells on the loop are
suggested for hiding, and this repeats until the width is reached. Unnecessary additions are then
removed. If hiding every remaining cell would not be enough, the cell is reported as unprotectable
without searching.

This is a heuristic. Finding the smallest set of extra suppressions is a hard optimisation problem
(Fischetti and Salazar, 2001) that CellGuard does not attempt.
