from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator


class AnalysisRunCreate(BaseModel):
    entity_id: UUID
    period_start: date
    period_end: date
    authority_check_enabled: bool = True

    @model_validator(mode="after")
    def _validate_period(self) -> "AnalysisRunCreate":
        if self.period_end < self.period_start:
            raise ValueError("period_end must be greater than or equal to period_start")
        return self


class AnalysisRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_id: UUID
    period_start: date
    period_end: date
    authority_check_enabled: bool
    executed_queries: list[dict[str, Any]]
    status: str
    progress_pct: int
    current_step: str
    stats: dict[str, Any]
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class AnalysisRunStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_id: UUID
    status: str
    progress_pct: int
    current_step: str
    stats: dict[str, Any]
    error_message: str | None
    updated_at: datetime
