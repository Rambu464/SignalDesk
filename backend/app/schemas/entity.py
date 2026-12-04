from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EntityCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    domain_type: Literal["politik", "brand"]
    role_description: str = ""
    priority_agendas: list[str] = Field(default_factory=list)
    ecosystem_context: dict[str, Any] = Field(default_factory=dict)
    accent_color: str = Field(default="#8B1E24", max_length=16)


class EntityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    domain_type: Literal["politik", "brand"] | None = None
    role_description: str | None = None
    priority_agendas: list[str] | None = None
    ecosystem_context: dict[str, Any] | None = None
    accent_color: str | None = Field(default=None, max_length=16)


class EntityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    domain_type: str
    role_description: str
    priority_agendas: list[str]
    ecosystem_context: dict[str, Any]
    accent_color: str
    created_at: datetime
    updated_at: datetime
