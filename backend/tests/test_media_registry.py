from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed_media_registry import seed_media_registry


def test_seed_media_registry_is_idempotent(db_session: Session):
    first_inserted = seed_media_registry(db_session)
    second_inserted = seed_media_registry(db_session)

    assert first_inserted >= 50 or second_inserted == 0
    assert second_inserted == 0


def test_post_media_registry_normalizes_domain_and_filters(client: TestClient):
    create_resp = client.post(
        "/api/media-registry",
        json={
            "domain": "https://www.ExampleNews.co.id/artikel/123",
            "media_name": "Example News",
            "media_tier": "Tier 2",
            "scope": "Nasional",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["domain"] == "examplenews.co.id"
    assert created["media_name"] == "Example News"

    list_resp = client.get("/api/media-registry", params={"scope": "Nasional", "tier": "Tier 2"})
    assert list_resp.status_code == 200
    domains = [item["domain"] for item in list_resp.json()]
    assert "examplenews.co.id" in domains
