"""Re-check a downloaded proof bundle. Uses only the exact checker."""

import re
from fractions import Fraction
from typing import Any

from cellguard.domain.config import Config
from cellguard.domain.proof import Certificate
from cellguard.domain.table import Cell, Table
from cellguard.verify.checker import check_certificate, check_witness, hidden_bounds

_FRACTION = re.compile(r"-?[0-9]{1,9}(/[1-9][0-9]{0,8})?")


def _fraction(text: Any) -> Fraction:
    """Fraction() alone would accept "1e1000000000" and run out of memory building it."""
    if not isinstance(text, str) or not _FRACTION.fullmatch(text):
        raise ValueError("expected a small fraction")
    return Fraction(text)


def _int(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("expected a whole number")
    return value


def _cell(pair: Any) -> Cell:
    r, c = pair
    return _int(r), _int(c)


def _load(data: Any) -> tuple[Table, Config]:
    if data["format"] != "cellguard-proof-bundle" or data["version"] != 1:
        raise ValueError("not a CellGuard proof bundle")
    t, k = data["table"], data["config"]
    table = Table(
        tuple(t["row_labels"]), tuple(t["col_labels"]),
        tuple(tuple(None if v is None else _int(v) for v in line) for line in t["values"]),
        tuple(map(_int, t["row_totals"])), tuple(map(_int, t["col_totals"])),
        _int(t["grand_total"]))
    rows, cols = table.shape
    if (not 0 < rows <= 50 or not 0 < cols <= 50 or len(table.values) != rows
            or any(len(line) != cols for line in table.values)
            or len(table.row_totals) != rows or len(table.col_totals) != cols):
        raise ValueError("the table dimensions do not match")
    config = Config(_int(k["required_width"]), _int(k["threshold"]),
                    frozenset(map(_cell, k["primary"])),
                    frozenset(map(_cell, k["complementary"])),
                    bool(k["primary_at_most_threshold"]), bool(k["primary_at_least_one"]))
    return table, config


def verify_bundle(data: Any) -> dict[str, Any]:
    problems: list[str] = []
    checked = 0
    try:
        table, config = _load(data)
        order = [_cell(c) for c in data["cells"]]
        expected = set(hidden_bounds(table, config))
        for finding in data["findings"]:
            cell = _cell(finding["cell"])
            sound = True
            for sense in ("lower", "upper"):
                proof = finding[sense]
                if proof is None:
                    problems.append(f"Cell {list(cell)} has no {sense} proof.")
                    sound = False
                    continue
                multipliers = tuple(((str(kind), _int(i)), _fraction(v))
                                    for kind, i, v in proof["multipliers"])
                claim = _int(proof["bound"])
                filling = data["witnesses"][_int(proof["witness"])]
                witness = dict(zip(order, map(_int, filling), strict=True))
                failures = check_certificate(table, config,
                                             Certificate(cell, sense, claim, multipliers))
                failures += check_witness(table, config, cell, claim, witness)
                problems += [f"Cell {list(cell)}, {sense}: {f}" for f in failures]
                sound = sound and not failures
            checked += sound
            expected.discard(cell)
        if expected:
            problems.append(f"{len(expected)} hidden cells have no proof.")
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError, AttributeError):
        problems.append("The file is not a readable CellGuard proof bundle.")
    return {"valid": not problems and checked > 0, "checked": checked, "problems": problems[:50]}
