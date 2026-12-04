import uuid

from fastapi.testclient import TestClient


def _create_entity(client: TestClient, name: str, domain_type: str = "politik") -> str:
    resp = client.post(
        "/api/entities",
        json={"name": name, "domain_type": domain_type},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_create_run_validates_period_and_returns_draft_status(client: TestClient):
    entity_id = _create_entity(client, "Prabowo Subianto")

    bad_period = client.post(
        "/api/runs",
        json={
            "entity_id": entity_id,
            "period_start": "2026-12-10",
            "period_end": "2026-12-01",
        },
    )
    assert bad_period.status_code == 422

    missing_entity = client.post(
        "/api/runs",
        json={
            "entity_id": str(uuid.uuid4()),
            "period_start": "2026-12-01",
            "period_end": "2026-12-07",
        },
    )
    assert missing_entity.status_code == 404

    created = client.post(
        "/api/runs",
        json={
            "entity_id": entity_id,
            "period_start": "2026-12-01",
            "period_end": "2026-12-07",
            "authority_check_enabled": True,
        },
    )
    assert created.status_code == 201
    run = created.json()
    assert run["status"] == "draft"
    assert run["progress_pct"] == 0

    status_resp = client.get(f"/api/runs/{run['id']}/status", params={"entity_id": entity_id})
    assert status_resp.status_code == 200
    assert status_resp.json()["entity_id"] == entity_id
    assert status_resp.json()["status"] == "draft"


def test_list_runs_requires_entity_id_scope(client: TestClient):
    resp = client.get("/api/runs")
    assert resp.status_code == 422
