import asyncio

import pytest
from app.config import Settings
from app.db import Database, isoformat, utc_now
from app.main import create_app
from fastapi.testclient import TestClient


async def idle_scheduler(*args, **kwargs):
    await asyncio.Event().wait()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.main.scheduler_loop", idle_scheduler)
    settings = Settings(database_path=str(tmp_path / "netwatch.db"), api_token="test-api-token")
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_health_and_empty_target_list(client) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/targets").json() == []


def test_target_crud_and_history(client) -> None:
    payload = {
        "name": "Public status",
        "kind": "http",
        "address": "https://example.com/health",
        "interval_seconds": 60,
        "timeout_seconds": 3,
    }
    assert client.post("/api/targets", json=payload).status_code == 401
    created = client.post(
        "/api/targets", json=payload, headers={"Authorization": "Bearer test-api-token"}
    )
    assert created.status_code == 201
    target_id = created.json()["id"]
    assert created.json()["record_type"] is None
    assert created.json()["latest_result"] is None

    database = Database(client.app.state.settings.database_path)
    database.save_result(
        target_id,
        isoformat(utc_now()),
        "up",
        41.5,
        {"status_code": 200},
        None,
    )
    listed = client.get("/api/targets").json()
    assert listed[0]["latest_result"]["status"] == "up"
    history = client.get(f"/api/targets/{target_id}/history?limit=1").json()
    assert history[0]["duration_ms"] == 41.5

    removed = client.delete(
        f"/api/targets/{target_id}", headers={"Authorization": "Bearer test-api-token"}
    )
    assert removed.status_code == 204
    assert client.get(f"/api/targets/{target_id}/history").status_code == 404


def test_mutations_require_configured_token(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.main.scheduler_loop", idle_scheduler)
    app = create_app(Settings(database_path=str(tmp_path / "readonly.db"), api_token=""))
    with TestClient(app) as readonly_client:
        response = readonly_client.post(
            "/api/targets",
            json={"name": "Example", "kind": "dns", "address": "example.com"},
        )
    assert response.status_code == 503


@pytest.mark.parametrize(
    "address",
    [
        "http://127.0.0.1/",
        "http://10.0.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/",
    ],
)
def test_private_and_metadata_http_destinations_are_rejected(client, address) -> None:
    response = client.post(
        "/api/targets",
        json={"name": "Unsafe", "kind": "http", "address": address},
        headers={"Authorization": "Bearer test-api-token"},
    )
    assert response.status_code == 422


def test_dns_target_defaults_to_a_record(client) -> None:
    response = client.post(
        "/api/targets",
        json={"name": "DNS", "kind": "dns", "address": "example.com"},
        headers={"Authorization": "Bearer test-api-token"},
    )
    assert response.status_code == 201
    assert response.json()["record_type"] == "A"


def test_target_count_limit_is_enforced(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.main.scheduler_loop", idle_scheduler)
    app = create_app(
        Settings(
            database_path=str(tmp_path / "limited.db"), api_token="test-api-token", max_targets=1
        )
    )
    headers = {"Authorization": "Bearer test-api-token"}
    payload = {"name": "DNS", "kind": "dns", "address": "example.com"}
    with TestClient(app) as limited_client:
        assert limited_client.post("/api/targets", json=payload, headers=headers).status_code == 201
        assert limited_client.post("/api/targets", json=payload, headers=headers).status_code == 409


def test_history_limit_is_bounded(client) -> None:
    assert client.get("/api/targets/1/history?limit=1001").status_code == 422
