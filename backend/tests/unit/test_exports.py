"""F9: exports never carry hidden values, escape their text, and bundles re-verify."""

import csv
import io
import json
from dataclasses import replace

import pytest
from fixtures_tables import REFERENCE_HIDDEN, REFERENCE_TRUE, reference, table_from

from cellguard.audit import audit
from cellguard.domain.config import Config
from cellguard.io.csv_parser import parse_csv
from cellguard.io.exports import findings_csv, html_report, proof_bundle, protected_csv
from cellguard.verify.bundle import verify_bundle

PUBLISHER = Config(complementary=frozenset(REFERENCE_HIDDEN))  # full counts, cells chosen to hide


def full():  # type: ignore[no-untyped-def]
    return replace(table_from([list(r) for r in REFERENCE_TRUE]),
                   row_labels=("R1", "R2", "R3", "R4"), col_labels=("C1", "C2", "C3", "C4"))


def test_protected_csv_blanks_every_hidden_value_and_parses_back() -> None:
    text = protected_csv(full(), PUBLISHER)
    again = parse_csv(text.encode())
    assert again == reference()


def test_formula_like_labels_are_neutralised_in_both_csv_files() -> None:
    table = replace(reference(), row_labels=("=1+1", "+x", "-y", "@z"))
    for text in (protected_csv(table, Config()),
                 findings_csv(table, Config(), list(audit(table, Config())))):
        cells = [c for row in csv.reader(io.StringIO(text)) for c in row]
        assert not any(c.startswith(("=", "+", "-", "@", "\t", "\r")) for c in cells)


def test_findings_csv_lists_every_hidden_cell() -> None:
    rows = list(csv.DictReader(io.StringIO(
        findings_csv(reference(), Config(), list(audit(reference(), Config()))))))
    assert len(rows) == 9
    exposed = next(r for r in rows if r["Status"] == "exact")
    assert (exposed["Row"], exposed["Column"], exposed["Lower"], exposed["Upper"]) == (
        "R1", "C3", "3", "3")


def test_report_escapes_text_and_states_its_limits() -> None:
    table = replace(reference(), row_labels=("<script>alert(1)</script>", "R2", "R3", "R4"))
    page = html_report("<b>name</b>", "a & b", table, Config(),
                       list(audit(table, Config())), accepted=[(3, 0)], rejected=[])
    assert "<script>" not in page and "<b>name</b>" not in page
    assert "&lt;script&gt;" in page and "(17 + 14) − (13 + 15) = 3" in page
    assert "not differential privacy" in page and "src=" not in page and "http" not in page


def test_bundle_verifies_offline_and_contains_no_hidden_value() -> None:
    bundle = proof_bundle("demo", full(), PUBLISHER, list(audit(full(), PUBLISHER)))
    data = json.loads(json.dumps(bundle))
    assert [data["table"]["values"][r][c] for r, c in REFERENCE_HIDDEN] == [None] * 9
    assert verify_bundle(data) == {"valid": True, "checked": 9, "problems": []}


def test_changed_or_broken_bundles_are_rejected() -> None:
    good = proof_bundle("demo", reference(), Config(), list(audit(reference(), Config())))
    claim = json.loads(json.dumps(good))
    claim["findings"][2]["upper"]["bound"] = 2
    total = json.loads(json.dumps(good))
    total["table"]["row_totals"][0] = 30
    missing = json.loads(json.dumps(good))
    missing["findings"].pop()
    witness = json.loads(json.dumps(good))
    witness["witnesses"][0][0] += 1
    for bad in (claim, total, missing, witness, {}, {"format": "cellguard-proof-bundle"},
                [], {**good, "findings": [{"cell": "x"}]}):
        assert verify_bundle(bad)["valid"] is False


@pytest.mark.parametrize("number", ["1e1000000000", "1.5", "9" * 5000, "1/0", " 1"])
def test_only_small_plain_fractions_are_read_from_a_bundle(number: str) -> None:
    bundle = proof_bundle("demo", reference(), Config(), list(audit(reference(), Config())))
    bundle = json.loads(json.dumps(bundle))
    bundle["findings"][2]["upper"]["multipliers"][0][2] = number
    assert verify_bundle(bundle)["valid"] is False
