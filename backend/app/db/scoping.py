from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AnalysisRun, Entity


def get_entity_or_404(db: Session, entity_id: UUID) -> Entity:
    entity = db.get(Entity, entity_id)
    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entity not found.",
        )
    return entity


def get_run_scoped_or_404(
    db: Session,
    run_id: UUID,
    entity_id: UUID | None = None,
) -> AnalysisRun:
    stmt = select(AnalysisRun).where(AnalysisRun.id == run_id)
    if entity_id is not None:
        stmt = stmt.where(AnalysisRun.entity_id == entity_id)
    run = db.scalar(stmt)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis run not found for the requested scope.",
        )
    return run
