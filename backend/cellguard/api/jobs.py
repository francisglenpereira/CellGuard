"""Work done inside the solver process. Each job yields JSON-ready events."""

import json
import time
from collections.abc import Iterator
from typing import Any

from cellguard.api.schemas import ExportIn, Job, RepairIn
from cellguard.audit import audit
from cellguard.io import exports
from cellguard.io.serial import Encoder
from cellguard.model.system import hidden_cells, validate_config
from cellguard.repair.search import suggest
from cellguard.solve.bounds import InfeasibleError
from cellguard.validation.table_checks import validate_table
from cellguard.verify.bundle import verify_bundle

Event = dict[str, Any]


def _error(code: str, message: str, **extra: Any) -> Event:
    return {"type": "error", "code": code, "message": message, **extra}


def _pairs(pairs: list[list[int]]) -> list[tuple[int, int]]:
    return [(p[0], p[1]) for p in pairs]


def run(name: str, payload: dict[str, Any], budget: float) -> Iterator[Event]:
    if name == "verify":
        yield {"type": "result", "result": verify_bundle(payload)}
        return
    deadline = time.monotonic() + budget
    model = {"audit": Job, "repair": RepairIn}.get(name, ExportIn)
    request = model.model_validate(payload)
    try:
        table, config = request.table.to_domain(), request.config.to_domain()
    except ValueError as error:
        yield _error("invalid", str(error))
        return
    issues = validate_table(table) or validate_config(table, config)
    if issues:
        yield _error("invalid", " ".join(i.message for i in issues[:5]))
        return
    try:
        if isinstance(request, RepairIn):
            plan = suggest(table, config, frozenset(_pairs(request.rejected)), deadline)

            def intervals(found: dict[tuple[int, int], tuple[int, int]]) -> list[Any]:
                return [{"cell": list(c), "lower": v[0], "upper": v[1]} for c, v in found.items()]

            yield {"type": "result", "plan": {
                "added": [list(c) for c in plan.added],
                "steps": [{"target": list(s.target), "added": [list(c) for c in s.added],
                           "cycle": [{"cell": list(c), "delta": d} for c, d in s.cycle]}
                          for s in plan.steps],
                "before": intervals(plan.before), "after": intervals(plan.after),
                "unresolved": [{"cell": list(c), "reason": r}
                               for c, r in plan.unresolved.items()]}}
        elif isinstance(request, ExportIn):
            reports = list(audit(table, config, deadline))
            kind = name.removeprefix("export-")
            if kind == "protected":
                body = exports.protected_csv(table, config)
            elif kind == "findings":
                body = exports.findings_csv(table, config, reports)
            elif kind == "report":
                body = exports.html_report(
                    request.name, request.description, table, config, reports,
                    _pairs(request.accepted), _pairs(request.rejected))
            else:
                body = json.dumps(exports.proof_bundle(request.name, table, config, reports))
            yield {"type": "result", "body": body}
        else:
            order = hidden_cells(table, config)
            encoder = Encoder(order)
            yield {"type": "start", "cells": [list(c) for c in order]}
            complete = True
            for report in audit(table, config, deadline):
                complete = complete and report.bounds.verified
                yield {"type": "finding", "finding": encoder.finding(report)}
            yield {"type": "done", "complete": complete}
    except InfeasibleError as error:
        yield _error("infeasible", str(error))
