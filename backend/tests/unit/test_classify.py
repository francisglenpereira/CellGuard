"""F6: statuses at their boundaries, and explanations that add up."""

from fractions import Fraction

import pytest
from fixtures_tables import random_cases, reference, suppressed
from hypothesis import given, settings

from cellguard.audit import audit
from cellguard.classify.explain import explain, normalise
from cellguard.classify.status import Status, classify
from cellguard.domain.config import Config
from cellguard.domain.proof import Certificate
from cellguard.model.system import build_system
from cellguard.solve.bounds import solve_bounds
from cellguard.verify.checker import check_certificate

ONE = Fraction(1)


@pytest.mark.parametrize(
    ("lower", "upper", "width", "expected"),
    [(3, 3, 1, Status.EXACT), (3, 7, 5, Status.NARROW), (3, 8, 5, Status.NO_DISCLOSURE),
     (0, 1, 1, Status.NO_DISCLOSURE), (None, 4, 1, Status.UNVERIFIED),
     (4, None, 1, Status.UNVERIFIED)],
)
def test_status_boundaries(lower, upper, width, expected) -> None:  # type: ignore[no-untyped-def]
    assert classify(lower, upper, width) == expected


def test_hand_certificate_reads_as_addition_and_subtraction() -> None:
    y = ((("col", 0), -ONE), (("col", 1), -ONE), (("row", 0), ONE), (("row", 1), ONE))
    explanation = explain(reference(), Config(), Certificate((0, 2), "upper", 3, y))
    assert explanation.arithmetic == "(17 + 14) − (13 + 15) = 3"
    assert [(t.line, t.hidden_sum, t.published) for t in explanation.terms] == [
        (("row", 0), 17, 12), (("row", 1), 14, 25), (("col", 0), 13, 25), (("col", 1), 15, 29)]
    assert explanation.adjustments == ()


def test_a_cell_limit_appears_as_its_own_term() -> None:
    explanation = explain(reference(), Config(), Certificate((0, 2), "upper", 16, ()))
    assert explanation.terms == ()
    assert explanation.adjustments[0].cell == (0, 2)
    assert explanation.arithmetic == "16 = 16"


def test_normalising_removes_a_uniform_shift() -> None:
    # the same proof with +5 on every row and -5 on every column
    shifted = {("row", r): Fraction(5) for r in range(4)}
    shifted |= {("col", c): Fraction(-5) for c in range(4)}
    for key in (("row", 0), ("row", 1), ("col", 0), ("col", 1)):
        shifted[key] += ONE if key[0] == "row" else -ONE
    original = Certificate((0, 2), "upper", 3, tuple(sorted(shifted.items())))
    tidy = normalise(build_system(reference(), Config()), original)
    assert dict(tidy.multipliers) == {("row", 0): ONE, ("row", 1): ONE,
                                      ("col", 0): -ONE, ("col", 1): -ONE}
    assert check_certificate(reference(), Config(), tidy) == []


def test_audit_reports_the_one_exposed_cell() -> None:
    reports = list(audit(reference(), Config()))
    assert [r.status for r in reports].count(Status.EXACT) == 1
    assert [r.status for r in reports].count(Status.NO_DISCLOSURE) == 8
    exposed = next(r for r in reports if r.status == Status.EXACT)
    assert exposed.cell == (0, 2) and exposed.sensitive and exposed.known_small


@settings(max_examples=100, deadline=None)
@given(random_cases())
def test_every_explanation_comes_from_a_valid_certificate(case) -> None:  # type: ignore[no-untyped-def]
    full, hidden = case
    table = suppressed(full, hidden)
    system = build_system(table, Config())
    for result in solve_bounds(table, Config()):
        for side in (result.lower, result.upper):
            assert side is not None
            tidy = normalise(system, side.certificate)
            assert tidy.bound == side.certificate.bound
            assert check_certificate(table, Config(), tidy) == []
            explanation = explain(table, Config(), tidy)
            total = sum(t.coefficient * t.hidden_sum for t in explanation.terms)
            total += sum(a.contribution for a in explanation.adjustments)
            assert explanation.value == tidy.bound
            assert (total <= tidy.bound + Fraction(999, 1000) if tidy.sense == "upper"
                    else total >= tidy.bound - Fraction(999, 1000))
