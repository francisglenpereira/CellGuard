"""Files the user can take away. None of them contains a hidden value from the publisher."""

import csv
import io
from collections.abc import Sequence
from html import escape
from typing import Any

from cellguard.audit import CellReport
from cellguard.classify.status import Status
from cellguard.domain.config import Config
from cellguard.domain.table import Cell, Table
from cellguard.io.serial import Encoder, config_dict, published_view, table_dict
from cellguard.model.system import hidden_cells

LABELS = {Status.EXACT: "Exactly disclosed", Status.NARROW: "Narrow interval",
          Status.NO_DISCLOSURE: "No disclosure detected", Status.UNVERIFIED: "Unverified"}


def _safe(text: str) -> str:
    """Stop spreadsheets from running a label as a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def _csv(rows: Sequence[Sequence[object]]) -> str:
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def protected_csv(table: Table, config: Config) -> str:
    view = published_view(table, config)
    rows: list[list[object]] = [["Row", *map(_safe, view.col_labels), "Total"]]
    for label, line, total in zip(view.row_labels, view.values, view.row_totals, strict=True):
        rows.append([_safe(label), *("S" if v is None else v for v in line), total])
    rows.append(["Total", *view.col_totals, view.grand_total])
    return _csv(rows)


def findings_csv(table: Table, config: Config, reports: Sequence[CellReport]) -> str:
    rows: list[list[object]] = [["Row", "Column", "Status", "Lower", "Upper", "Sensitive"]]
    for report in reports:
        r, c = report.cell
        low, high = report.bounds.lower_bound, report.bounds.upper_bound
        rows.append([_safe(table.row_labels[r]), _safe(table.col_labels[c]), str(report.status),
                     "" if low is None else low, "" if high is None else high,
                     "yes" if report.sensitive else "no"])
    return _csv(rows)


def proof_bundle(name: str, table: Table, config: Config,
                 reports: Sequence[CellReport]) -> dict[str, Any]:
    order = hidden_cells(table, config)
    encoder = Encoder(order)
    findings: list[dict[str, Any]] = []
    witnesses: list[list[int]] = []
    for report in reports:
        encoded = encoder.finding(report)
        witnesses += encoded["new_witnesses"]
        findings.append({"cell": encoded["cell"], "lower": encoded["lower"],
                         "upper": encoded["upper"]})
    return {"format": "cellguard-proof-bundle", "version": 1, "name": name,
            "table": table_dict(published_view(table, config)), "config": config_dict(config),
            "cells": [list(c) for c in order], "witnesses": witnesses, "findings": findings}


_STYLE = """body{font:15px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;
color:#14181d}table{border-collapse:collapse;margin:1rem 0}th,td{border:1px solid #b9c0c8;
padding:.35rem .7rem;text-align:right}th{background:#eef1f4}.hidden{background:#fff4d6}
.exact,.narrow{background:#ffe1de;font-weight:600}.warn{border-left:4px solid #a4590b;
padding:.5rem 1rem;background:#fff4e5}code{font-size:1.05em}@media print{body{margin:0}}"""


def _name(table: Table, cell: Cell) -> str:
    return escape(f"{table.row_labels[cell[0]]} · {table.col_labels[cell[1]]}")


def html_report(name: str, description: str, table: Table, config: Config,
                reports: Sequence[CellReport], accepted: Sequence[Cell],
                rejected: Sequence[Cell]) -> str:
    view = published_view(table, config)
    by_cell = {report.cell: report for report in reports}
    head = "".join(f"<th>{escape(c)}</th>" for c in view.col_labels)
    body = []
    for r, line in enumerate(view.values):
        cells = []
        for c, value in enumerate(line):
            report = by_cell.get((r, c))
            if report is None:
                cells.append(f"<td>{value}</td>")
                continue
            low, high = report.bounds.lower_bound, report.bounds.upper_bound
            text = "unverified" if low is None or high is None else f"[{low}, {high}]"
            flagged = report.sensitive and report.status in (Status.EXACT, Status.NARROW)
            cells.append(f'<td class="{"exact" if flagged else "hidden"}">{text}</td>')
        body.append(f"<tr><th>{escape(view.row_labels[r])}</th>{''.join(cells)}"
                    f"<td>{view.row_totals[r]}</td></tr>")
    foot = "".join(f"<td>{t}</td>" for t in view.col_totals)

    details = []
    for report in reports:
        low, high = report.bounds.lower_bound, report.bounds.upper_bound
        item = [f"<h3>{_name(table, report.cell)} — {LABELS[report.status]}"
                f"{' (sensitive)' if report.sensitive else ''}</h3>"]
        if low is not None and high is not None:
            item.append(f"<p>Interval [{low}, {high}], verified in exact arithmetic.</p>")
        for title, explanation in (("Lowest", report.lower_explanation),
                                   ("Highest", report.upper_explanation)):
            if explanation:
                item.append(f"<p>{title} value: <code>{escape(explanation.arithmetic)}</code></p>")
        details.append("".join(item))

    def listing(cells: Sequence[Cell]) -> str:
        return ", ".join(_name(table, c) for c in cells) or "none"

    assumptions = ["figures, structure, and that counts are whole numbers of 0 or more"]
    if config.primary_at_most_threshold:
        assumptions.append(f"that primary suppressed cells are at most {config.threshold}")
    if config.primary_at_least_one:
        assumptions.append("that primary suppressed cells are at least 1")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>CellGuard audit: {escape(name)}</title><style>{_STYLE}</style></head><body>
<h1>CellGuard disclosure audit</h1><h2>{escape(name)}</h2><p>{escape(description)}</p>
<p class="warn">This report contains values derived from suppressed cells. An exact finding
<em>is</em> the sensitive value. Do not publish it.</p>
<table><tr><th></th>{head}<th>Total</th></tr>{''.join(body)}
<tr><th>Total</th>{foot}<td>{view.grand_total}</td></tr></table>
<h2>Threat model</h2><p>The attacker knows: {escape('; '.join(assumptions))}. Required
uncertainty width for sensitive cells: {config.required_width}.</p>
<h2>Repair decisions</h2><p>Cells added for protection: {listing(accepted)}.<br>
Suggestions rejected: {listing(rejected)}.</p>
<h2>Findings</h2>{''.join(details)}
<h2>Limits</h2><p>"No disclosure detected" holds only under the model above. It ignores other data
sources, other releases and knowledge of how cells were chosen. This is not differential privacy
and not a privacy guarantee. Repair suggestions are heuristic, not optimal.</p></body></html>"""
