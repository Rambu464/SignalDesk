import uuid

from fastapi.testclient import TestClient


def test_entity_crud_supports_politik_and_brand(client: TestClient):
    create_politik = client.post(
        "/api/entities",
        json={
            "name": "Prabowo Subianto",
            "domain_type": "politik",
            "role_description": "Presiden RI",
            "priority_agendas": ["MBG", "Stabilitas Ekonomi"],
            "ecosystem_context": {"koalisi": ["KIM Plus"], "oposisi": ["PDIP"]},
        },
    )
    assert create_politik.status_code == 201
    politik = create_politik.json()
    assert politik["domain_type"] == "politik"
    assert politik["priority_agendas"] == ["MBG", "Stabilitas Ekonomi"]

    create_brand = client.post(
        "/api/entities",
        json={
            "name": "Bank Nusantara",
            "domain_type": "brand",
            "role_description": "Bank ritel nasional",
            "priority_agendas": ["Keamanan Mobile Banking"],
        },
    )
    assert create_brand.status_code == 201
    assert create_brand.json()["domain_type"] == "brand"

    get_resp = client.get(f"/api/entities/{politik['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Prabowo Subianto"

    update_resp = client.put(
        f"/api/entities/{politik['id']}",
        json={"priority_agendas": ["MBG", "Kedaulatan Pangan"]},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["priority_agendas"] == ["MBG", "Kedaulatan Pangan"]


def test_entity_rejects_invalid_domain_type_and_unknown_uuid(client: TestClient):
    invalid = client.post(
        "/api/entities",
        json={"name": "Invalid", "domain_type": "invalid_mode"},
    )
    assert invalid.status_code == 422

    missing = client.get(f"/api/entities/{uuid.uuid4()}")
    assert missing.status_code == 404


def test_runs_are_strictly_isolated_across_entities(client: TestClient):
    entity_a = client.post(
        "/api/entities",
        json={"name": "Entity Alpha", "domain_type": "politik"},
    ).json()["id"]
    entity_b = client.post(
        "/api/entities",
        json={"name": "Entity Beta", "domain_type": "brand"},
    ).json()["id"]

    run_a = client.post(
        "/api/runs",
        json={
            "entity_id": entity_a,
            "period_start": "2026-12-01",
            "period_end": "2026-12-07",
        },
    ).json()["id"]
    run_b = client.post(
        "/api/runs",
        json={
            "entity_id": entity_b,
            "period_start": "2026-12-01",
            "period_end": "2026-12-07",
        },
    ).json()["id"]

    runs_for_a = client.get("/api/runs", params={"entity_id": entity_a}).json()
    assert [r["id"] for r in runs_for_a] == [run_a]

    cross_access = client.get(f"/api/runs/{run_b}", params={"entity_id": entity_a})
    assert cross_access.status_code == 404

    cross_status = client.get(f"/api/runs/{run_b}/status", params={"entity_id": entity_a})
    assert cross_status.status_code == 404
