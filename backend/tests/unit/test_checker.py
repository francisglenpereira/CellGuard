"""F4: the checker accepts correct hand-written proofs and rejects altered ones."""

import ast
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from fixtures_tables import REFERENCE_HIDDEN, REFERENCE_TRUE, reference

import cellguard.verify
from cellguard.domain.config import Config
from cellguard.domain.proof import Certificate, LineKey
from cellguard.verify.checker import certified_bound, check_certificate, check_witness

ONE = Fraction(1)
R1C3: dict[LineKey, Fraction] = {("row", 0): ONE, ("row", 1): ONE,
                                 ("col", 0): -ONE, ("col", 1): -ONE}
TRUTH = {(r, c): REFERENCE_TRUE[r][c] for r, c in REFERENCE_HIDDEN}


def cert(cell: tuple[int, int], sense: str, bound: int,
         y: dict[LineKey, Fraction]) -> Certificate:
    return Certificate(cell, sense, bound, tuple(sorted(y.items())))  # type: ignore[arg-type]


@pytest.mark.parametrize("sense", ["upper", "lower"])
def test_hand_certificate_proves_the_exact_value(sense: str) -> None:
    assert check_certificate(reference(), Config(), cert((0, 2), sense, 3, R1C3)) == []


def test_interval_certificates_use_the_cell_bounds() -> None:
    upper = cert((0, 0), "upper", 13, {("col", 0): ONE})
    lower = cert((0, 0), "lower", 0, {})
    assert check_certificate(reference(), Config(), upper) == []
    assert check_certificate(reference(), Config(), lower) == []


@pytest.mark.parametrize(
    "bad",
    [
        cert((0, 2), "upper", 2, R1C3),  # claim changed
        cert((0, 2), "lower", 4, R1C3),
        cert((0, 2), "upper", 3, {**R1C3, ("row", 0): Fraction(1, 2)}),  # multiplier changed
        cert((0, 3), "upper", 3, R1C3),  # published cell
        cert((0, 2), "upper", 3, {**R1C3, ("row", 9): ONE}),  # equation that does not exist
        cert((0, 2), "sideways", 3, R1C3),
    ],
)
def test_altered_certificates_are_rejected(bad: Certificate) -> None:
    assert check_certificate(reference(), Config(), bad)


def test_a_poor_multiplier_gives_a_weaker_bound_never_a_false_one() -> None:
    assert certified_bound(reference(), Config(), (0, 2), "upper", {}) == 16
    assert certified_bound(reference(), Config(), (0, 2), "lower", {}) == 0


def test_witness_must_satisfy_every_equation_bound_and_claim() -> None:
    assert check_witness(reference(), Config(), (0, 2), 3, TRUTH) == []
    assert check_witness(reference(), Config(), (0, 2), 4, TRUTH)
    assert check_witness(reference(), Config(), (0, 2), 3, {**TRUTH, (0, 0): 9})
    shifted = {**TRUTH, (0, 0): -1, (0, 1): 15, (1, 0): 14, (1, 1): 0}  # sums hold, one negative
    assert check_witness(reference(), Config(), (0, 2), 3, shifted)
    assert check_witness(reference(), Config(), (0, 2), 3, {(0, 2): 3})  # incomplete
    capped = Config(primary=frozenset({(0, 0)}), threshold=4, primary_at_most_threshold=True)
    assert check_witness(reference(), capped, (0, 2), 3, TRUTH)  # 8 exceeds the cap


def test_checker_imports_only_the_standard_library_and_domain_types() -> None:
    allowed = set(sys.stdlib_module_names)
    for path in Path(cellguard.verify.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module or "."] if isinstance(node, ast.ImportFrom) else [])
            for name in names:
                assert (name.split(".")[0] in allowed
                        or name.startswith(("cellguard.domain", "cellguard.verify"))), (
                    f"{path.name} imports {name}")
