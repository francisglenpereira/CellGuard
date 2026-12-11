"""Strict request shapes. Numbers must be real integers; nothing is coerced."""

from pydantic import BaseModel, ConfigDict, Field

from cellguard.domain.config import Config
from cellguard.domain.table import MAX_COLS, MAX_LABEL, MAX_ROWS, MAX_VALUE, Table


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


Label = str
Count = int
Pair = list[int]


class TableIn(Strict):
    row_labels: list[Label] = Field(max_length=MAX_ROWS)
    col_labels: list[Label] = Field(max_length=MAX_COLS)
    values: list[list[Count | None]] = Field(max_length=MAX_ROWS)
    row_totals: list[Count] = Field(max_length=MAX_ROWS)
    col_totals: list[Count] = Field(max_length=MAX_COLS)
    grand_total: Count

    def to_domain(self) -> Table:
        return Table(tuple(self.row_labels), tuple(self.col_labels),
                     tuple(map(tuple, self.values)), tuple(self.row_totals),
                     tuple(self.col_totals), self.grand_total)


def _cells(pairs: list[Pair]) -> frozenset[tuple[int, int]]:
    return frozenset((p[0], p[1]) for p in pairs)


class ConfigIn(Strict):
    required_width: int = Field(1, ge=1, le=MAX_VALUE)
    threshold: int = Field(4, ge=1, le=MAX_VALUE)
    primary: list[list[int]] = Field(default_factory=list, max_length=MAX_ROWS * MAX_COLS)
    complementary: list[list[int]] = Field(default_factory=list, max_length=MAX_ROWS * MAX_COLS)
    primary_at_most_threshold: bool = False
    primary_at_least_one: bool = False

    def to_domain(self) -> Config:
        if any(len(p) != 2 for p in (*self.primary, *self.complementary)):
            raise ValueError("A cell is a [row, column] pair.")
        return Config(self.required_width, self.threshold, _cells(self.primary),
                      _cells(self.complementary), self.primary_at_most_threshold,
                      self.primary_at_least_one)


class Job(Strict):
    table: TableIn
    config: ConfigIn


class ValidateIn(Job):
    include_zero: bool = False


class RepairIn(Job):
    rejected: list[list[int]] = Field(default_factory=list, max_length=MAX_ROWS * MAX_COLS)


class ExportIn(Job):
    name: str = Field("Audit", max_length=MAX_LABEL)
    description: str = Field("", max_length=2000)
    accepted: list[list[int]] = Field(default_factory=list, max_length=MAX_ROWS * MAX_COLS)
    rejected: list[list[int]] = Field(default_factory=list, max_length=MAX_ROWS * MAX_COLS)
