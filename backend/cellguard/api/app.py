"""HTTP routes. The server keeps no state, writes nothing to disk and logs no request content."""

import json
import os
import time
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import aclosing
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from cellguard import __version__
from cellguard.api.schemas import ExportIn, Job, RepairIn, ValidateIn
from cellguard.api.worker import stream
from cellguard.domain.table import MAX_ROWS, Issue, Table
from cellguard.io.csv_parser import MAX_BYTES, ParseError, parse_csv
from cellguard.io.serial import table_dict
from cellguard.model.system import apply_threshold, build_system, hidden_cells, validate_config
from cellguard.solve.bounds import InfeasibleError, solve_bounds
from cellguard.validation.table_checks import validate_table
from cellguard.verify.bundle import verify_bundle

JSON_LIMIT = 2 * 1024 * 1024
BUNDLE_LIMIT = 20 * 1024 * 1024
ROOT = Path(__file__).resolve().parents[3]
SAMPLES = [
    ("reference_4x4", "4×4 reference table", "A published table that looks safe and is not.",
     "check"),
    ("clinic_visits", "Clinic visits (full counts)", "Choose what to hide before publishing.",
     "prepare"),
    ("lone_cell", "One hidden cell", "A single blank can always be recovered.", "check"),
]
EXPORTS = {"protected": ("text/csv", "protected_table.csv"),
           "findings": ("text/csv", "findings.csv"),
           "report": ("text/html", "audit_report.html"),
           "bundle": ("application/json", "proof_bundle.json")}
CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")


def _issues(issues: list[Issue], status: int = 422) -> JSONResponse:
    return JSONResponse({"issues": [vars(i) for i in issues]}, status_code=status)


class BodyLimit:
    """Count the bytes as they arrive, so a request without Content-Length cannot skip the cap."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        cap = {"/api/verify": BUNDLE_LIMIT, "/api/parse": MAX_BYTES}.get(path, JSON_LIMIT)
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] != "http.request":
                return None
            body += message.get("body", b"")
            more = message.get("more_body", False)
            if len(body) > cap:
                response = _issues([Issue(None, None, "The upload is too large.")], 413)
                return await response(scope, receive, send)
        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if replayed:
                return await receive()  # later messages are disconnect notices
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)


def create_app() -> FastAPI:
    max_side = int(os.environ.get("CELLGUARD_MAX_SIDE", MAX_ROWS))
    budget = float(os.environ.get("CELLGUARD_TIME_BUDGET", "60"))
    max_jobs = int(os.environ.get("CELLGUARD_MAX_JOBS", "2"))
    demo = os.environ.get("CELLGUARD_DEMO") == "1"
    samples_dir = Path(os.environ.get("CELLGUARD_SAMPLES", ROOT / "samples"))
    static_dir = Path(os.environ.get("CELLGUARD_STATIC", ROOT / "frontend" / "dist"))
    running = 0

    app = FastAPI(title="CellGuard", version=__version__, docs_url=None, redoc_url=None)

    @app.middleware("http")
    async def guard(request: Request,
                    call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, error: RequestValidationError) -> JSONResponse:
        where = sorted({".".join(map(str, e["loc"][1:])) for e in error.errors()})[:10]
        return _issues([Issue(None, None, f"Invalid request field: {w}") for w in where])

    def too_big(table: Table) -> list[Issue]:
        if max(table.shape) <= max_side:
            return []
        return [Issue(None, None, f"This server accepts at most {max_side} rows and columns.")]

    async def events(name: str, payload: dict[str, Any]) -> AsyncGenerator[dict[str, Any], None]:
        nonlocal running
        if running >= max_jobs:
            yield {"type": "error", "code": "busy",
                   "message": "The server is busy. Try again in a moment."}
            return
        running += 1
        try:
            async with aclosing(stream(name, payload, budget)) as run:
                async for event in run:
                    yield event
        finally:
            running -= 1

    async def result(name: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with aclosing(events(name, payload)) as run:
            async for event in run:
                return event
        return {"type": "error", "code": "failed", "message": "The calculation failed."}

    def failure(event: dict[str, Any]) -> JSONResponse:
        status = {"busy": 429, "timeout": 504, "failed": 500}.get(event["code"], 422)
        return _issues([Issue(None, None, event["message"])], status)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__, "demo": demo,
                "limits": {"max_side": max_side, "max_bytes": MAX_BYTES,
                           "time_budget_seconds": budget}}

    @app.get("/api/samples")
    def samples() -> dict[str, Any]:
        def read(name: str) -> str:
            return (samples_dir / f"{name}.csv").read_text(encoding="utf-8")

        return {"template": read("template"),
                "samples": [{"id": i, "name": n, "description": d, "mode": m, "csv": read(i)}
                            for i, n, d, m in SAMPLES]}

    @app.post("/api/parse")
    async def parse(request: Request) -> Response:
        data = await request.body()
        try:
            table = parse_csv(data)
        except ParseError as error:
            return _issues(error.issues)
        if issues := too_big(table):
            return _issues(issues)
        return JSONResponse({"table": table_dict(table)})

    @app.post("/api/validate")
    def validate(body: ValidateIn) -> Response:
        table = body.table.to_domain()
        try:
            config = body.config.to_domain()
        except ValueError as error:
            return _issues([Issue(None, None, str(error))])
        issues = too_big(table) or validate_table(table) or validate_config(table, config)
        hidden: list[list[int]] = []
        small: list[list[int]] = []
        if not issues:
            try:
                deadline = time.monotonic() + budget
                list(solve_bounds(table, config, deadline, only=()))  # feasibility only
            except InfeasibleError as error:
                issues = [Issue(None, None, str(error))]
            hidden = [list(c) for c in hidden_cells(table, config)]
            small = sorted(map(list, apply_threshold(table, config.threshold, body.include_zero)))
        sensitive = [] if issues else sorted(map(list, build_system(table, config).sensitive))
        build_system.cache_clear()  # the server keeps no table between requests
        return JSONResponse({"issues": [vars(i) for i in issues], "hidden": hidden,
                             "sensitive": sensitive, "small_cells": small})

    @app.post("/api/audit")
    async def run_audit(body: Job) -> Response:
        if issues := too_big(body.table.to_domain()):
            return _issues(issues)

        async def lines() -> AsyncGenerator[str, None]:
            async with aclosing(events("audit", body.model_dump())) as run:
                async for event in run:
                    yield json.dumps(event) + "\n"

        return StreamingResponse(lines(), media_type="application/x-ndjson")

    @app.post("/api/repair")
    async def repair(body: RepairIn) -> Response:
        if issues := too_big(body.table.to_domain()):
            return _issues(issues)
        event = await result("repair", body.model_dump())
        return failure(event) if event["type"] == "error" else JSONResponse(event["plan"])

    @app.post("/api/export/{kind}")
    async def export(kind: str, body: ExportIn) -> Response:
        if kind not in EXPORTS:
            return _issues([Issue(None, None, "Unknown export type.")])
        if issues := too_big(body.table.to_domain()):
            return _issues(issues)
        event = await result(f"export-{kind}", body.model_dump())
        if event["type"] == "error":
            return failure(event)
        media, filename = EXPORTS[kind]
        return Response(event["body"], media_type=media,
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    @app.post("/api/verify")
    async def verify(request: Request) -> Response:
        try:
            bundle = json.loads(await request.body())
        except (ValueError, RecursionError):
            return _issues([Issue(None, None, "The file is not valid JSON.")])
        if not isinstance(bundle, dict):
            return JSONResponse(verify_bundle(bundle))
        event = await result("verify", bundle)  # checking can be slow: same limits as an audit
        return failure(event) if event["type"] == "error" else JSONResponse(event["result"])

    app.add_middleware(BodyLimit)
    if static_dir.is_dir():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="web")
    return app
