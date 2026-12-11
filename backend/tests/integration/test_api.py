"""F10: the whole path over HTTP, with the real solver process."""

import asyncio
import json
import logging
import multiprocessing

import pytest
from fastapi.testclient import TestClient
from fixtures_tables import REFERENCE_CSV, REFERENCE_INTERVALS

from cellguard.api.app import create_app
from cellguard.api.worker import stream

CSV = REFERENCE_CSV.read_bytes()
CONFIG = {"required_width": 5, "threshold": 4, "primary": [], "complementary": [],
          "primary_at_most_threshold": False, "primary_at_least_one": False}


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app())


def table(client: TestClient) -> dict:  # type: ignore[type-arg]
    response = client.post("/api/parse", content=CSV, headers={"content-type": "text/csv"})
    assert response.status_code == 200
    return response.json()["table"]  # type: ignore[no-any-return]


def events(client: TestClient, payload: dict) -> list[dict]:  # type: ignore[type-arg]
    response = client.post("/api/audit", json=payload)
    assert response.status_code == 200
    return [json.loads(line) for line in response.text.splitlines()]


def test_health_and_samples(client: TestClient) -> None:
    health = client.get("/api/health").json()
    assert health["status"] == "ok" and health["limits"]["max_side"] == 50
    samples = client.get("/api/samples").json()
    assert samples["template"].startswith("Row,")
    for sample in samples["samples"]:
        parsed = client.post("/api/parse", content=sample["csv"].encode())
        assert parsed.status_code == 200, sample["id"]


def test_upload_audit_repair_reaudit_export_and_reverify(client: TestClient) -> None:
    payload = {"table": table(client), "config": CONFIG}
    checked = client.post("/api/validate", json=payload).json()
    assert checked["issues"] == [] and len(checked["hidden"]) == 9

    got = events(client, payload)
    assert got[0]["type"] == "start" and got[-1] == {"type": "done", "complete": True}
    findings = [e["finding"] for e in got if e["type"] == "finding"]
    assert [(f["lower"]["bound"], f["upper"]["bound"]) for f in findings] == REFERENCE_INTERVALS
    witnesses = [w for e in got if e["type"] == "finding" for w in e["finding"]["new_witnesses"]]
    assert all(f["upper"]["witness"] < len(witnesses) for f in findings)

    plan = client.post("/api/repair", json={**payload, "rejected": []}).json()
    assert plan["added"] == [[3, 0]] and plan["unresolved"] == []
    repaired = {**payload, "config": {**CONFIG, "complementary": plan["added"]}}
    after = [e["finding"] for e in events(client, repaired) if e["type"] == "finding"]
    assert next(f for f in after if f["cell"] == [0, 2])["status"] == "no_disclosure"

    export = {**repaired, "name": "demo", "description": "", "accepted": plan["added"],
              "rejected": []}
    protected = client.post("/api/export/protected", json=export)
    assert "attachment" in protected.headers["content-disposition"]
    assert "R4,S,16" in protected.text
    assert "R1,C3,no_disclosure" in client.post("/api/export/findings", json=export).text
    assert "<table>" in client.post("/api/export/report", json=export).text
    bundle = client.post("/api/export/bundle", json=export).json()
    assert client.post("/api/verify", json=bundle).json()["valid"] is True
    assert client.post("/api/export/exe", json=export).status_code == 422


def test_bad_files_return_located_errors_without_echoing(client: TestClient) -> None:
    response = client.post("/api/parse", content=b"Row,C1,Total\nR1,secret,1\nTotal,1,1\n")
    assert response.status_code == 422 and response.json()["issues"][0]["row"] == 1
    assert "secret" not in response.text


def test_bad_json_is_rejected_without_echoing(client: TestClient) -> None:
    bad = {"table": {**table(client), "row_totals": ["hunter2", 1, 1, 1]}, "config": CONFIG}
    response = client.post("/api/audit", json=bad)
    assert response.status_code == 422 and "hunter2" not in response.text


def test_contradictory_and_infeasible_input(client: TestClient) -> None:
    broken = table(client)
    broken["row_totals"][0] = 5
    issues = client.post("/api/validate", json={"table": broken, "config": CONFIG}).json()
    assert issues["issues"]
    assert events(client, {"table": broken, "config": CONFIG})[-1]["code"] == "invalid"
    impossible = {"row_labels": ["a", "b"], "col_labels": ["x", "y"],
                  "values": [[None, None], [3, 3]], "row_totals": [1, 6], "col_totals": [4, 3],
                  "grand_total": 7}
    config = {**CONFIG, "primary": [[0, 0], [0, 1]], "primary_at_least_one": True}
    assert events(client, {"table": impossible, "config": config})[-1]["code"] == "infeasible"


def test_size_limits(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert client.post("/api/parse", content=b"x" * 300_000).status_code == 413
    monkeypatch.setenv("CELLGUARD_MAX_SIDE", "3")
    small = TestClient(create_app())
    response = small.post("/api/parse", content=CSV)
    assert response.status_code == 422 and "3" in response.json()["issues"][0]["message"]
    assert small.post("/api/audit", json={"table": table(client), "config": CONFIG}
                      ).status_code == 422


def test_expired_time_budget_is_reported_as_incomplete(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CELLGUARD_TIME_BUDGET", "0")
    client = TestClient(create_app())
    got = events(client, {"table": table(client), "config": CONFIG})
    assert got[-1] != {"type": "done", "complete": True}
    assert not any(e["type"] == "finding" and e["finding"]["status"] != "unverified" for e in got)


def test_cancelling_a_run_stops_the_solver_process(client: TestClient) -> None:
    payload = {"table": table(client), "config": CONFIG}

    async def start_then_cancel() -> None:
        run = stream("audit", payload, budget=30)
        await anext(run)
        await run.aclose()

    asyncio.run(start_then_cancel())
    assert multiprocessing.active_children() == []


def test_nothing_from_the_table_is_logged(client: TestClient,
                                          caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    data = CSV.replace(b"R1", b"Sensitive-Ward")
    parsed = client.post("/api/parse", content=data).json()["table"]
    events(client, {"table": parsed, "config": CONFIG})
    assert "Sensitive-Ward" not in caplog.text


def test_security_headers(client: TestClient) -> None:
    headers = client.get("/api/health").headers
    assert headers["x-content-type-options"] == "nosniff"
    assert "default-src 'self'" in headers["content-security-policy"]
    assert headers["cache-control"] == "no-store"
