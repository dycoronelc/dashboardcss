from __future__ import annotations

import ipaddress
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import forbidden, unauthorized
from app.core.security import decode_access_token, hash_token
from app.models.auth import User, UserSession

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
BearerToken = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


def get_current_user(
    db: DbSession,
    credentials: BearerToken,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise unauthorized(str(exc)) from exc

    token_hash = hash_token(token)
    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
        )
    )
    if session is None:
        raise unauthorized("Sesión inválida o cerrada.")

    if session.expires_at < datetime.now(UTC):
        raise unauthorized("Sesión expirada.")

    if str(session.session_id) != payload.get("sid"):
        raise unauthorized("Sesión no coincide con el token.")

    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise unauthorized("Usuario inactivo.")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: str) -> Callable[[User], User]:
    def _checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return _checker


AdminUser = Annotated[User, Depends(require_roles("admin"))]

ExportUser = Annotated[User, Depends(require_roles("admin", "radiologia_manager"))]


def get_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    candidate = forwarded.split(",")[0].strip() if forwarded else None
    if not candidate and request.client:
        candidate = request.client.host
    if not candidate:
        return None
    try:
        ipaddress.ip_address(candidate)
    except ValueError:
        return None
    return candidate
