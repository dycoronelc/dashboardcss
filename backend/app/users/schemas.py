from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.auth.schemas import UserPublic, UserRole


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=10)
    role: UserRole = "viewer"


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    role: UserRole | None = None
    is_active: bool | None = None


class UserListResponse(BaseModel):
    items: list[UserPublic]
    total: int


class ForcePasswordResetResponse(BaseModel):
    message: str
    dev_reset_token: str | None = None


class SessionInfo(BaseModel):
    session_id: uuid.UUID
    issued_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    user_agent: str | None
    ip_address: str | None

    model_config = {"from_attributes": True}


class UserDetail(UserPublic):
    last_session: SessionInfo | None = None
