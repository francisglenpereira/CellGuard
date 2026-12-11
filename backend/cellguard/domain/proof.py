"""Proof objects. A certificate proves a bound; a witness shows the bound is reached."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from cellguard.domain.table import Cell

LineKey = tuple[str, int]  # ("row" | "col", index)
Sense = Literal["lower", "upper"]


@dataclass(frozen=True)
class Certificate:
    cell: Cell
    sense: Sense
    bound: int
    multipliers: tuple[tuple[LineKey, Fraction], ...]  # the rational vector y, sparse
