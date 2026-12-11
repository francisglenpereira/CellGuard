"""The threat model and the publisher's protection requirement."""

from dataclasses import dataclass

from cellguard.domain.table import Cell


@dataclass(frozen=True)
class Config:
    required_width: int = 1  # a sensitive cell needs upper - lower >= this
    threshold: int = 4  # counts up to this are "small"
    primary: frozenset[Cell] = frozenset()  # hidden because sensitive
    complementary: frozenset[Cell] = frozenset()  # hidden to protect others
    primary_at_most_threshold: bool = False  # attacker knows the suppression rule
    primary_at_least_one: bool = False  # attacker knows zeros are not suppressed
