import os
import secrets
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.store import Store
from benchmark.corpus import Corpus, digest
from benchmark.engine import RunSpec
from providers.chat import Profile


@pytest.fixture
def server(tmp_path, monkeypatch):
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv("LIORABENCH_API_KEY", token)
    monkeypatch.delenv("LIORABENCH_MODELS", raising=False)
    app = create_app("sqlite:///" + (tmp_path / "jobs.db").as_posix(), evidence=None)
    with TestClient(app) as client:
        yield client, {"Authorization": "Bearer " + token}


def test_http_lifecycle(server):
    client, auth = server
    spec = {"profile": "position-control", "limit": 27}
    assert client.get("/api/v1/health").json()["status"] == "ok"
    assert "/api/v1/benchmarks/run" in client.get("/openapi.json").json()["paths"]
    assert client.post("/api/v1/benchmarks/run", json=spec).status_code == 401
    assert (
        client.post("/api/v1/benchmarks/run", json={**spec, "limit": 0}, headers=auth).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/benchmarks/run",
            json={**spec, "endpoint": "https://example.test"},
            headers=auth,
        ).status_code
        == 422
    )
    response = client.post("/api/v1/benchmarks/run", json=spec, headers=auth)
    assert response.status_code == 202
    uid = response.json()["id"]
    for _ in range(120):
        job = client.get("/api/v1/benchmarks/" + uid).json()
        if job["status"] == "completed":
            break
        time.sleep(0.05)
    assert job["done"] == job["total"] == 27
    path = "/api/v1/results/" + uid
    raw = client.get(path).json()
    assert len(raw["rows"]) == 27
    assert client.get(path + "/report?format=json").json() == raw
    assert len(client.get(path + "/report?format=csv").text.splitlines()) == 28
    assert client.get("/api/v1/leaderboard").json() == {}
    entry = {
        "scenario_id": raw["rows"][0]["scenario_id"],
        "reviewer": "test reviewer",
        "reason": "synthetic review",
        "verdict": "disagree",
        "critical_assessment": not raw["rows"][0]["critical"],
    }
    assert client.post(path + "/reviews", json=entry, headers=auth).status_code == 201
    assert len(client.get(path + "/reviews").json()) == 1
    analysis = client.get(path + "/review-analysis").json()
    assert analysis["assessed_cases"] == 1
    entry.update(reviewer="second reviewer", critical_assessment=raw["rows"][0]["critical"])
    client.post(path + "/reviews", json=entry, headers=auth).raise_for_status()
    assert client.get(path + "/review-analysis").json()["pending_adjudication"] == [
        entry["scenario_id"]
    ]
    assert raw == client.get(path).json()
    assert client.get("/api/v1/results/" + str(uuid4())).status_code == 404


def test_operator_write_limit(server):
    client, auth = server
    for _ in range(12):
        assert (
            client.post(
                "/api/v1/benchmarks/run", json={"profile": "missing"}, headers=auth
            ).status_code
            == 422
        )
    assert (
        client.post("/api/v1/benchmarks/run", json={"profile": "missing"}, headers=auth).status_code
        == 429
    )


def test_recovery(tmp_path):
    url = "sqlite:///" + (tmp_path / "recover.db").as_posix()
    store = Store(url)
    spec = RunSpec(profile="position-control", limit=9)
    profile = Profile(provider="control", model="always-A")
    interrupted = store.enqueue(spec, profile, 9, digest(Corpus.load().manifest))
    store.next_job()
    queued = store.enqueue(spec, profile, 9, digest(Corpus.load().manifest))
    store.engine.dispose()
    with TestClient(create_app(url, evidence=None)) as client:
        assert client.get("/api/v1/benchmarks/" + interrupted).json()["error"] == "interrupted"
        for _ in range(100):
            if client.get("/api/v1/benchmarks/" + queued).json()["status"] == "completed":
                break
            time.sleep(0.05)
        assert client.get("/api/v1/results/" + queued).status_code == 200


@pytest.mark.skipif(
    not os.getenv("LIORABENCH_TEST_POSTGRES"),
    reason="Requires a dedicated test PostgreSQL database",
)
def test_postgres(monkeypatch):
    url = os.environ["LIORABENCH_TEST_POSTGRES"]
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv("LIORABENCH_API_KEY", token)
    with TestClient(create_app(url, evidence=None)) as client:
        result = client.post(
            "/api/v1/benchmarks/run",
            json={"profile": "position-control", "limit": 18},
            headers={"Authorization": "Bearer " + token},
        )
        result.raise_for_status()
        uid = result.json()["id"]
        for _ in range(120):
            if client.get("/api/v1/results/" + uid).status_code == 200:
                break
            time.sleep(0.05)
        assert len(client.get("/api/v1/results/" + uid).json()["rows"]) == 18
