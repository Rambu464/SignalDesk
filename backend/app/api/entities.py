from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Entity
from app.db.scoping import get_entity_or_404
from app.db.session import get_db
from app.schemas.entity import EntityCreate, EntityRead, EntityUpdate

router = APIRouter(prefix="/api/entities", tags=["entities"])


@router.get("", response_model=list[EntityRead])
def list_entities(db: Session = Depends(get_db)) -> list[Entity]:
    stmt = select(Entity).order_by(Entity.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("", response_model=EntityRead, status_code=status.HTTP_201_CREATED)
def create_entity(payload: EntityCreate, db: Session = Depends(get_db)) -> Entity:
    entity = Entity(**payload.model_dump())
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity


@router.get("/{entity_id}", response_model=EntityRead)
def get_entity(entity_id: UUID, db: Session = Depends(get_db)) -> Entity:
    return get_entity_or_404(db, entity_id)


@router.put("/{entity_id}", response_model=EntityRead)
def update_entity(
    entity_id: UUID,
    payload: EntityUpdate,
    db: Session = Depends(get_db),
) -> Entity:
    entity = get_entity_or_404(db, entity_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(entity, field, value)
    db.commit()
    db.refresh(entity)
    return entity
