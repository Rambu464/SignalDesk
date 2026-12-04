import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import MediaRegistry
from app.db.session import SessionLocal
from app.schemas.media import normalize_domain

SEED_FILE = Path(__file__).resolve().parents[1] / "data" / "media_registry.json"


def seed_media_registry(db: Session, seed_path: Path = SEED_FILE) -> int:
    entries = json.loads(seed_path.read_text(encoding="utf-8"))
    inserted = 0
    for item in entries:
        domain = normalize_domain(item["domain"])
        existing = db.scalar(select(MediaRegistry).where(MediaRegistry.domain == domain))
        if existing is None:
            db.add(
                MediaRegistry(
                    domain=domain,
                    media_name=item["media_name"],
                    media_tier=item["media_tier"],
                    scope=item["scope"],
                    is_verified=item.get("is_verified", True),
                )
            )
            inserted += 1
    db.commit()
    return inserted


def main() -> None:
    with SessionLocal() as db:
        count = seed_media_registry(db)
        print(f"Seeded media_registry: {count} new entries inserted.")


if __name__ == "__main__":
    main()
