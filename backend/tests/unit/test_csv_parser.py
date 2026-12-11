"""F1: CSV bytes become a Table, or a list of located errors. Nothing is guessed."""

from pathlib import Path

import pytest

from cellguard.io.csv_parser import MAX_BYTES, ParseError, parse_csv

SAMPLES = Path(__file__).resolve().parents[3] / "samples"

GOOD = b"Row,C1,C2,Total\nR1,S,2,5\nR2,0,s,4\nTotal,3,6,9\n"


def issues(data: bytes) -> list[tuple[int | None, int | None, str]]:
    with pytest.raises(ParseError) as caught:
        parse_csv(data)
    return [(i.row, i.col, i.message) for i in caught.value.issues]


def test_parses_labels_counts_suppressed_cells_and_totals() -> None:
    table = parse_csv(GOOD)
    assert table.row_labels == ("R1", "R2")
    assert table.col_labels == ("C1", "C2")
    assert table.values == ((None, 2), (0, None))
    assert table.row_totals == (5, 4)
    assert table.col_totals == (3, 6)
    assert table.grand_total == 9


def test_zero_is_a_count_not_a_suppression() -> None:
    assert parse_csv(GOOD).values[1][0] == 0


def test_accepts_bom_crlf_spaces_quoted_labels_and_trailing_blank_lines() -> None:
    data = b'\xef\xbb\xbfRow, "A, one" ,B,total\r\nx, 1 ,2,3\r\nTOTAL,1,2,3\r\n\r\n,,,\r\n'
    table = parse_csv(data)
    assert table.col_labels == ("A, one", "B")
    assert table.values == ((1, 2),)


@pytest.mark.parametrize(
    ("token", "fragment"),
    [("", "empty"), ("NA", "missing"), ("-1", "whole number"), ("1.5", "whole number"),
     ("abc", "whole number"), ("1e3", "whole number"), ("٣", "whole number"),
     ("1000000001", "larger than")],
)
def test_bad_cell_is_reported_at_its_position(token: str, fragment: str) -> None:
    data = f"Row,C1,C2,Total\nR1,1,2,3\nR2,{token},1,2\nTotal,2,3,5\n".encode()
    found = issues(data)
    assert [(r, c) for r, c, _ in found] == [(2, 1)]
    assert fragment in found[0][2]


def test_all_bad_cells_are_reported_together() -> None:
    found = issues(b"Row,C1,C2,Total\nR1,x,,3\nTotal,1,2,3\n")
    assert [(r, c) for r, c, _ in found] == [(1, 1), (1, 2)]


@pytest.mark.parametrize("token", ["S", ""])
def test_totals_must_be_published(token: str) -> None:
    found = issues(f"Row,C1,Total\nR1,1,{token}\nTotal,1,1\n".encode())
    assert "total" in found[0][2].lower()


@pytest.mark.parametrize(
    ("data", "fragment"),
    [
        (b"", "empty"),
        (b"Row,C1\nR1,1\n", "Total"),
        (b"Row,C1,Total\nR1,1,1\n", "Total"),
        (b"Row,Total\nTotal,1\n", "at least one"),
        (b"Row,C1,Total\nTotal,1,1\n", "at least one"),
        (b"Row,C1,Total\nR1,1\nTotal,1,1\n", "cells"),
        (b"Row,C1,Total\n,1,1\nTotal,1,1\n", "label"),
        (b"Row,C1,C1,Total\nR1,1,1,2\nTotal,1,1,2\n", "twice"),
        (b"Row,C1,Total\nR1,1,1\nR1,1,1\nTotal,2,2\n", "twice"),
        (b"\xff\xfe\x00", "UTF-8"),
    ],
)
def test_malformed_files_are_rejected(data: bytes, fragment: str) -> None:
    assert any(fragment in message for _, _, message in issues(data))


def test_size_row_column_and_label_limits() -> None:
    assert "too large" in issues(b"x" * (MAX_BYTES + 1))[0][2]
    header = "Row," + ",".join(f"C{i}" for i in range(51)) + ",Total"
    wide = header + "\nR1" + ",0" * 52 + "\nTotal" + ",0" * 52 + "\n"
    assert any("50" in m for *_, m in issues(wide.encode()))
    rows = "".join(f"R{i},1,1\n" for i in range(51))
    assert any("50" in m for *_, m in issues(f"Row,C1,Total\n{rows}Total,51,51\n".encode()))
    long = "x" * 101
    assert any("100" in m for *_, m in issues(f"Row,{long},Total\nR,1,1\nTotal,1,1\n".encode()))


def test_error_messages_do_not_echo_cell_contents() -> None:
    secret = "patient-name"
    found = issues(f"Row,C1,Total\nR1,{secret},1\nTotal,1,1\n".encode())
    assert all(secret not in message for *_, message in found)


def test_shipped_template_and_reference_sample_parse() -> None:
    template = parse_csv((SAMPLES / "template.csv").read_bytes())
    assert len(template.row_labels) == 3
    reference = parse_csv((SAMPLES / "reference_4x4.csv").read_bytes())
    assert sum(v is None for row in reference.values for v in row) == 9
    assert reference.grand_total == 147
