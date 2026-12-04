from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import MediaRegistry
from app.db.session import get_db
from app.schemas.media import MediaRegistryCreate, MediaRegistryRead

router = APIRouter(prefix="/api/media-registry", tags=["media-registry"])


@router.get("", response_model=list[MediaRegistryRead])
def list_media_registry(
    scope: str | None = Query(default=None),
    tier: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[MediaRegistry]:
    stmt = select(MediaRegistry).order_by(MediaRegistry.scope, MediaRegistry.media_tier)
    if scope is not None:
        stmt = stmt.where(MediaRegistry.scope == scope)
    if tier is not None:
        stmt = stmt.where(MediaRegistry.media_tier == tier)
    return list(db.scalars(stmt).all())


@router.post("", response_model=MediaRegistryRead, status_code=status.HTTP_201_CREATED)
def upsert_media_registry(
    payload: MediaRegistryCreate,
    db: Session = Depends(get_db),
) -> MediaRegistry:
    existing = db.scalar(select(MediaRegistry).where(MediaRegistry.domain == payload.domain))
    if existing is not None:
        existing.media_name = payload.media_name
        existing.media_tier = payload.media_tier
        existing.scope = payload.scope
        existing.is_verified = payload.is_verified
        db.commit()
        db.refresh(existing)
        return existing

    entry = MediaRegistry(
        domain=payload.domain,
        media_name=payload.media_name,
        media_tier=payload.media_tier,
        scope=payload.scope,
        is_verified=payload.is_verified,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
