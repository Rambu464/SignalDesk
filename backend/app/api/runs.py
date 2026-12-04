from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AnalysisRun
from app.db.scoping import get_entity_or_404, get_run_scoped_or_404
from app.db.session import get_db
from app.schemas.run import AnalysisRunCreate, AnalysisRunRead, AnalysisRunStatusRead

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.post("", response_model=AnalysisRunRead, status_code=status.HTTP_201_CREATED)
def create_run(payload: AnalysisRunCreate, db: Session = Depends(get_db)) -> AnalysisRun:
    get_entity_or_404(db, payload.entity_id)
    run = AnalysisRun(
        entity_id=payload.entity_id,
        period_start=payload.period_start,
        period_end=payload.period_end,
        authority_check_enabled=payload.authority_check_enabled,
        status="draft",
        progress_pct=0,
        current_step="",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


@router.get("", response_model=list[AnalysisRunRead])
def list_runs_for_entity(
    entity_id: UUID = Query(..., description="Required entity scope for isolation"),
    db: Session = Depends(get_db),
) -> list[AnalysisRun]:
    get_entity_or_404(db, entity_id)
    stmt = (
        select(AnalysisRun)
        .where(AnalysisRun.entity_id == entity_id)
        .order_by(AnalysisRun.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/{run_id}", response_model=AnalysisRunRead)
def get_run(
    run_id: UUID,
    entity_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AnalysisRun:
    return get_run_scoped_or_404(db, run_id, entity_id=entity_id)


@router.get("/{run_id}/status", response_model=AnalysisRunStatusRead)
def get_run_status(
    run_id: UUID,
    entity_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AnalysisRun:
    return get_run_scoped_or_404(db, run_id, entity_id=entity_id)
