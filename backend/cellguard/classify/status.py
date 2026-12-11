"""What an interval means."""

from enum import StrEnum


class Status(StrEnum):
    EXACT = "exact"  # the value can be calculated
    NARROW = "narrow"  # the interval is thinner than required
    NO_DISCLOSURE = "no_disclosure"  # wide enough under this model; not a privacy guarantee
    UNVERIFIED = "unverified"  # never a pass


def classify(lower: int | None, upper: int | None, required_width: int) -> Status:
    if lower is None or upper is None:
        return Status.UNVERIFIED
    if lower == upper:
        return Status.EXACT
    return Status.NARROW if upper - lower < required_width else Status.NO_DISCLOSURE
