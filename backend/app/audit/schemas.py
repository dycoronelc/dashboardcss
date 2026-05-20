from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class AuditEventResponse(BaseModel):
    event_id: uuid.UUID
    event_type: str
    user_id: uuid.UUID | None
    ip_address: str | None
    user_agent: str | None
    resource_type: str | None
    resource_id: str | None
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("ip_address", mode="before")
    @classmethod
    def coerce_ip_address(cls, value: object) -> str | None:
        if value is None:
            return None
        return str(value)


class AuditEventListResponse(BaseModel):
    items: list[AuditEventResponse]
    total: int
