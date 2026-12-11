# References

Background for the method and related tools.

- A. Schrijver, *Theory of Linear and Integer Programming*, Wiley, 1986 (duality, total unimodularity).
- R. Tarjan, "A note on finding the bridges of a graph", *Information Processing Letters*, 1974.
- M. Fischetti and J. J. Salazar-González, "Solving the cell suppression problem on tabular data
  with linear constraints", *Management Science* 47(7), 2001.
- [HiGHS](https://highs.dev/), the linear-programming solver used.
- [τ-ARGUS manual](https://research.cbs.nl/casc/Software/TauManualV4.1.pdf), agency-grade tabular
  protection.
- [sdcTable](https://cran.r-project.org/web/packages/sdcTable/sdcTable.pdf) and
  [GaussSuppression](https://cran.r-project.org/web/packages/GaussSuppression/refman/GaussSuppression.html),
  R packages for secondary suppression.

CellGuard is not a new method. Interval auditing of suppressed tables is established; this project
adds per-result proofs that are checked independently, plain explanations and a web interface.
It is unrelated to the iOS security app that is also called CellGuard.
