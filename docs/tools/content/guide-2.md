## 10. The mathematics

One table is used throughout, the reference sample:

| | C1 | C2 | C3 | C4 | Total |
|---|--:|--:|--:|--:|--:|
| R1 | $a$ | $b$ | $c$ | 12 | 29 |
| R2 | $d$ | $e$ | 11 | 14 | 39 |
| R3 | 15 | 13 | $f$ | $g$ | 39 |
| R4 | 10 | 16 | $h$ | $k$ | 40 |
| Total | 38 | 44 | 27 | 38 | 147 |

The nine unknowns satisfy:

$$\begin{aligned}
R1&: a+b+c = 17 & C1&: a+d = 13\\
R2&: d+e = 14 & C2&: b+e = 15\\
R3&: f+g = 11 & C3&: c+f+h = 16\\
R4&: h+k = 14 & C4&: g+k = 12
\end{aligned}$$

### 10.1 Linear systems and matrix form

**Simple explanation.** Every published total tells you what the blanks in that line add up to.

**Formal definition.** A system $Ax=b$ with $A \in \{0,1\}^{m\times n}$: $n$ hidden cells, $m$
lines that contain at least one of them. $A_{ij}=1$ if cell $j$ lies on line $i$.

**Formula.** $Ax=b,\qquad l \le x \le u,\qquad x \in \mathbb{Z}^n$

**Worked example.** Here $n=9$, $m=8$. The column of $A$ for $c$ has ones in rows $R1$ and $C3$ and
zeros elsewhere. Every column has exactly two ones.

**In CellGuard.** Margins become constraints in `build_system`, stored sparsely: each `Line` keeps
its right-hand side and the indices of its members.

**Code.** [[backend/cellguard/model/system.py#build_system]]

**Likely questions.** Why is the matrix sparse? Why do margins create constraints?

**Spoken answer.** "Each cell sits in one row and one column, so each column of A has exactly two
ones. For a 50 by 50 table that is at most 5,000 non-zeros in a 100 by 2,500 matrix, so I store only
the member lists."

**Common mistakes.** Writing equations for lines with no hidden cells; forgetting to subtract the
published cells from the total; thinking the grand total adds a new independent equation.

### 10.2 Rank, dependence and the null space

**Simple explanation.** Some equations repeat information, and some changes to the blanks are
invisible in the totals.

**Formal definition.** The rank of $A$ is the number of linearly independent rows. The null space is
$\{d : Ad = 0\}$. If $x$ solves $Ax=b$, so does $x+d$.

**Formula.** For the incidence matrix of a bipartite graph with $V$ used lines and $\kappa$
connected blocks, $\operatorname{rank}A = V-\kappa$, so $\dim \operatorname{null}(A) = n - V + \kappa$.

**Worked example.** Row equations add to $17+14+11+14=56$, and so do the column equations
$13+15+16+12=56$: one dependency. $\operatorname{rank}=8-1=7$, null dimension $9-7=2$. The two
directions are:

$$d_1:\ a{+}1,\ b{-}1,\ d{-}1,\ e{+}1 \qquad d_2:\ f{+}1,\ g{-}1,\ h{-}1,\ k{+}1$$

Neither touches $c$. So $c$ is the same in every solution: it is determined.

**In CellGuard.** The code does not compute a rank or a basis. The same fact appears as graph
structure: null-space directions are loops, and $c$ is a bridge.

**Code.** [[backend/cellguard/graph/analysis.py#find_bridges]]

**Likely questions.** How many solutions are there? What does a free variable mean here?

**Spoken answer.** "There are two degrees of freedom, one for each loop. The disclosed cell is in
neither, so every possible table gives it the same value."

**Common mistakes.** Saying "nine unknowns, eight equations, so one free variable": the equations
are not independent, so there are two. Forgetting that limits can remove freedom the null space
suggests.

### 10.3 Feasible solutions

**Simple explanation.** A feasible solution is one filling of the blanks that breaks no rule.

**Formal definition.** $P=\{x : Ax=b,\ l\le x\le u\}$; the integer points of $P$ are the possible
true tables.

**Formula.** A cell's interval is $\left[\min_{x\in P} x_i,\ \max_{x\in P} x_i\right]$.

**Worked example.** With $d_1$ moved by $s$ and $d_2$ by $t$ from the true table
$(a,b,c,d,e,f,g,h,k)=(8,6,3,5,9,7,4,6,8)$, every table is
$(8{+}s,\,6{-}s,\,3,\,5{-}s,\,9{+}s,\,7{+}t,\,4{-}t,\,6{-}t,\,8{+}t)$ with all entries non-negative:
$-8\le s\le 5$, $-7\le t\le 4$. So there are $14 \times 12 = 168$ possible tables, and $a$ ranges
over $0$ to $13$.

**In CellGuard.** The interval ends are proven; the tables that reach them are the witnesses. A
test checks the count of 168 by enumeration.

**Code.** [[backend/tests/oracle.py#enumerate_tables]]

**Likely questions.** Why not just list all solutions?

**Spoken answer.** "The number grows exponentially with the number of blanks. I only need the two
extremes of each cell, which optimisation gives directly. Listing everything is kept for tests."

**Common mistakes.** Presenting all 168 tables as equally likely: nothing says they are.

### 10.4 Linear programming

**Simple explanation.** Find the biggest or smallest value of one quantity while obeying all the
rules.

**Formal definition.** Optimise a linear objective over a region defined by linear equalities and
inequalities.

**Formula.** $\max\ \text{or}\ \min\ \ e_i^{\top}x \quad \text{subject to}\ Ax=b,\ \ l\le x\le u$

**Worked example.** $\max c$: from row R1, $c = 17-a-b$; from columns, $a = 13-d$ and $b = 15-e$; so
$c = 17-13-15+d+e = 3$ using $d+e=14$. Maximum and minimum are both 3.

**In CellGuard.** One HiGHS model. Columns have the limits, rows are equalities, the objective is
zero except $\pm1$ on the current cell. HiGHS minimises; for a maximum the cost is $-1$.

**Code.** [[backend/cellguard/solve/bounds.py#_Model]]

```python
self.highs.addCol(0.0, low, high, 0, [], [])          # one variable per hidden cell
self.highs.addRow(line.rhs, line.rhs, k, members, ones)  # equality: lower = upper
```

**Likely questions.** What is the objective? Where are the inequality constraints? How does the
solver behave?

**Spoken answer.** "The objective is just the one cell. The equalities are the totals and the only
inequalities are the limits on each cell. I use the simplex method, check the model status, and
treat anything other than optimal as no answer."

**Common mistakes.** Saying LP "finds the hidden values". It finds extremes. Also confusing
infeasible (no table fits) with unbounded (impossible here, since every cell has finite limits).

### 10.5 LP relaxation and integer programming

**Simple explanation.** Solving with fractions allowed is easier. Here it happens to give whole
numbers anyway.

**Formal definition.** The relaxation of an integer program drops $x\in\mathbb{Z}^n$. A matrix is
totally unimodular (TU) if every square submatrix has determinant $-1$, $0$ or $1$.

**Formula.** $A$ TU and $b,l,u$ integer $\Rightarrow$ every vertex of $P$ is integer $\Rightarrow
\min_{P}x_i = \min_{P\cap\mathbb{Z}^n}x_i$.

**Worked example.** The $2\times2$ loop block has $A$ with columns $(1,0,1,0)$, $(1,0,0,1)$,
$(0,1,1,0)$, $(0,1,0,1)$; rows 1 and 2 sum to rows 3 and 4, so the full determinant is $0$, and
every smaller square minor is $0$ or $\pm1$.

**In CellGuard.** No integer programming is used. Witnesses are still checked to be whole numbers.

**Code.** [MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md)

**Likely questions.** Why not ILP? When would this fail?

**Spoken answer.** "A two-way table is the incidence matrix of a bipartite graph, which is totally
unimodular, so the LP optimum is already integral. With three-way or linked tables that can fail and
I would need integer programming, which is NP-hard in general."

**Common mistakes.** Claiming LP always gives integer answers. It does here because of the
structure.

### 10.6 LP duality and certificates

**Simple explanation.** Instead of searching all tables, add up the equations cleverly to show that
a value cannot go past a limit.

**Formal definition.** Each equation gets a multiplier $y_j$ (a dual variable). Any choice gives a
valid bound.

**Formula.** With $r = e_i - A^{\top}y$:

$$x_i = y^{\top}b + r^{\top}x \ \le\ y^{\top}b + \sum_j \max(r_j l_j,\ r_j u_j)$$

The **primal** problem maximises $x_i$ over tables. The **dual** problem minimises the right-hand
side over $y$. **Weak duality:** every dual value is at least every primal value. **Strong duality:**
at the optimum they are equal.

**Worked example, a bound with a leftover.** Upper bound for $a$: take $y=1$ on column C1. Then
$y^{\top}b = 13$ and $r$ is $-1$ on $d$ only. So $a \le 13 + \max(-1\cdot0,\ -1\cdot13) = 13$.
Lower bound, same $y$: $a \ge 13 + \min(0,-13) = 0$.

**Worked example, the disclosure.** $y=+1$ on R1 and R2, $-1$ on C1 and C2. Then $r=0$ and
$y^{\top}b = 17+14-13-15 = 3$, so $3\le c\le 3$.

**A weak certificate.** $y=0$ gives $c \le \min(17,16) = 16$: true, but not sharp.

**In CellGuard.** HiGHS row duals become fractions; the certificate claims the witness value; the
checker recomputes the bound. Upper bound plus a witness reaching it is strong duality observed
for this instance.

**Code.** [[backend/cellguard/verify/checker.py#certified_bound]],
[[backend/cellguard/solve/bounds.py#_side]]

**Likely questions.** What are dual variables? Why is the solver's answer not enough? What if the
duals are wrong?

**Spoken answer.** "A dual value says how much of each equation to add. For any such combination I
can bound the cell with plain arithmetic, so a wrong dual can only give a weaker bound, never a
false one. I then require it to match an actual table."

**Common mistakes.** Saying the certificate proves the value is *reached*: that is the witness's
job. Forgetting the leftover term $r$.

### 10.7 Exact rational arithmetic

**Simple explanation.** Computers usually round. A proof must not.

**Formal definition.** A rational number is $p/q$ with integers $p$, $q\ne0$. Rational arithmetic on
arbitrary-size integers is exact.

**Formula.** $\frac{p}{q}+\frac{r}{s} = \frac{ps+rq}{qs}$, reduced by the greatest common divisor.

**Worked example.** In floating point $0.1+0.2 = 0.30000000000000004$. With fractions,
$\frac1{10}+\frac2{10}=\frac{3}{10}$. A solver might return a dual of $0.9999999999998$;
`Fraction(d).limit_denominator(1000)` gives exactly $1$.

**In CellGuard.** Multipliers, residuals and $y^{\top}b$ are `Fraction`; the final bound is floored
(upper) or ceiled (lower) because cells are integers. Bundle multipliers are strings such as `"-1"`.

**Code.** [[backend/cellguard/verify/checker.py#certified_bound]],
[[backend/cellguard/verify/bundle.py#_fraction]]

**Likely questions.** How do you reconstruct the proof? Why independent verification?

**Spoken answer.** "I reconstruct nothing from trust: the checker rebuilds the equations from the
published figures, applies the multipliers in exact fractions and compares with the claim. Because
it shares no solver or model code, one bug is unlikely to fool both."

**Common mistakes.** `Fraction(0.1)` is the exact binary value, not one tenth. Parsing untrusted
text straight into `Fraction`.

### 10.8 Bipartite graphs

**Simple explanation.** Draw rows as dots on the left, columns on the right, and a line for every
blank.

**Formal definition.** $G=(U\cup W, E)$ with every edge between $U$ (rows) and $W$ (columns).
$A$ is its vertex-edge incidence matrix.

**Formula.** $|U|+|W| \le 100$, $|E| = n \le 2500$.

**Worked example.** The sample has edges $R1{-}C1$, $R1{-}C2$, $R2{-}C1$, $R2{-}C2$, $R1{-}C3$,
$R3{-}C3$, $R3{-}C4$, $R4{-}C3$, $R4{-}C4$.

```mermaid
flowchart LR
  R1 ---|a| C1
  R1 ---|b| C2
  R2 ---|d| C1
  R2 ---|e| C2
  R1 ===|c bridge| C3
  R3 ---|f| C3
  R3 ---|g| C4
  R4 ---|h| C3
  R4 ---|k| C4
```

**In CellGuard.** Used for bridges, movement loops, repair and the on-screen graph.

**Code.** [[backend/cellguard/graph/analysis.py#_adjacency]]

**Likely questions.** Why is it bipartite? What does a path mean?

**Spoken answer.** "A cell joins exactly one row and one column, so edges only cross between the two
sides. Changing values while keeping totals means alternating plus and minus around a cycle."

**Common mistakes.** Making cells the vertices. Here cells are the edges.

### 10.9 Bridges, DFS and Tarjan's algorithm

**Simple explanation.** A bridge is a line whose removal splits the picture. A value on it cannot
change.

**Formal definition.** An edge is a bridge if it lies on no cycle.

**Formula.** In a depth-first tree, edge $(p,v)$ is a bridge iff $\text{low}(v) > \text{disc}(p)$.
Time $O(V+E)$.

**Worked example.** Start at $R1$. The search reaching $C3$ can get to $R3$, $C4$, $R4$, all of
which only return to $C3$, never to $R1$. So $\text{low}(C3) > \text{disc}(R1)$: $R1{-}C3$ is a
bridge. Every other edge is on a 4-cycle.

**In CellGuard.** Iterative version with a stack of (vertex, incoming edge, position). Bridge cells
get a ±1 certificate built from the two sides of the cut.

**Code.** [[backend/cellguard/graph/analysis.py#find_bridges]],
[[backend/cellguard/graph/analysis.py#bridge_multipliers]]

**Likely questions.** Recursive or iterative? Why? Complexity?

**Spoken answer.** "It is one depth-first search, linear in vertices plus edges. I wrote it with my
own stack so depth is not limited by Python's recursion limit, and I test it against NetworkX."

**Common mistakes.** Using $\ge$ instead of $>$ (that test is for articulation points). Assuming
"not a bridge" means "safe".

### 10.10 Cycles and residual movement

**Simple explanation.** A value can change only if there is a round trip where every step is still
allowed to go up or down.

**Formal definition.** In the residual graph, arc row→column exists if $x_j<u_j$ and column→row if
$x_j>l_j$. Cell $i$ can move iff a directed cycle uses it.

**Formula.** Shift by $\pm1$ alternately around the cycle: $Ad=0$.

**Worked example.** After also hiding $R4,C1$, a loop $R1{-}C3{-}R4{-}C1{-}R1$ exists:
$c{-}1,\ a{+}1,\ x_{R4C1}{-}1,\ h{+}1$. All four lines keep their totals, so $c$ is no longer fixed.

**In CellGuard.** Breadth-first search from the solver's witness. It supplies the highlighted loop.

**Code.** [[backend/cellguard/graph/analysis.py#shift_cycle]]

**Likely questions.** Can a cell on a cycle be fixed?

**Spoken answer.** "Yes. If each direction round the loop is blocked by a value at zero or at its
maximum, it cannot move. That is why I use a directed residual graph."

**Common mistakes.** Ignoring directions and limits.

### 10.11 Complementary suppression and repair

**Simple explanation.** To protect a secret blank, blank out a few more cells so it can no longer be
worked out.

**Formal definition.** Choose extra cells $S$ so that every sensitive cell $i$ has
$U_i(S)-L_i(S)\ge w$, ideally with small total cost.

**Formula.** Cost used: $\sum_{j\in S}(v_j+1)$.

**Worked example.** $c$ is exposed. Candidate loops through it need published cells. Hiding $R4,C1$
(value 10, cost 11) closes a loop with three already-hidden cells, and $c$ then ranges over $0$ to
$16$.

**In CellGuard.** Dijkstra for the cheapest loop per exposed cell, greedy over cells, then pruning,
then a fresh solve. Primary suppression is your marking; secondary suppression is what repair adds.

**Code.** [[backend/cellguard/repair/search.py#_cheapest_loop]],
[[backend/cellguard/repair/search.py#suggest]]

**Likely questions.** Is it optimal? How do you know it worked?

**Spoken answer.** "Not optimal: it is greedy, one cell at a time. I know it worked because the
result is solved and verified again; anything still narrow is reported as unresolved."

**Common mistakes.** Claiming minimality. Forgetting that repair cannot withdraw published figures.

### 10.12 Correctness: oracles, properties, invariants and golden tests

**Simple explanation.** Check the clever method against a slow, obvious one, and state things that
must always be true.

**Formal definitions.**
- **Oracle:** an independent source of the right answer.
- **Invariant:** a statement true for every input.
- **Golden test:** a fixed input with a recorded correct output.
- **Primal witness:** a feasible table reaching a value.
- **Dual certificate:** multipliers proving no table goes further.

**Formula.** Verified bound $\iff$ certificate$(y) = v$ **and** some feasible $x$ has $x_i=v$.

**Worked example.** Invariants asserted: the true value lies in $[L,U]$; hiding more never narrows;
swapping rows and columns only permutes results.

**In CellGuard.** Oracle enumeration, Hypothesis properties, golden 4×4 intervals
$(0,13)$, $(1,14)$, $(3,3)$, $(0,13)$, $(1,14)$, $(0,11)$, $(0,11)$, $(2,13)$, $(1,12)$, and a checker at run time.

**Code.** [[backend/tests/oracle.py#enumerate_tables]],
[[backend/tests/properties/test_bounds.py#test_bounds_match_enumeration_and_are_proven]],
[[backend/tests/fixtures_tables.py#reference]]

**Likely questions.** How do you test something with no known answer?

**Spoken answer.** "For small tables brute force is the known answer. For large ones every result
carries its own proof, so correctness is checked per run, not assumed from tests."

**Common mistakes.** Calling testing a proof. Tests sample inputs; the certificate proves one
particular result.
