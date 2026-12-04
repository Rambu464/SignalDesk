from datetime import datetime
from typing import Literal
from urllib.parse import urlparse
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalize_domain(raw: str) -> str:
    value = raw.strip().lower()
    if "://" in value:
        parsed = urlparse(value)
        value = parsed.netloc or parsed.path
    value = value.split("/")[0].split(":")[0]
    if value.startswith("www."):
        value = value[4:]
    if not value or "." not in value:
        raise ValueError("Invalid domain format")
    return value


class MediaRegistryCreate(BaseModel):
    domain: str = Field(..., min_length=3, max_length=255)
    media_name: str = Field(..., min_length=1, max_length=255)
    media_tier: Literal["Tier 1", "Tier 2", "Tier 3"]
    scope: Literal["Nasional", "Internasional"]
    is_verified: bool = True

    @field_validator("domain")
    @classmethod
    def _clean_domain(cls, v: str) -> str:
        return normalize_domain(v)


class MediaRegistryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain: str
    media_name: str
    media_tier: str
    scope: str
    is_verified: bool
    created_at: datetime
