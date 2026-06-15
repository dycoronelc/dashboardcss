from __future__ import annotations

import hashlib
import ipaddress
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import forbidden, unauthorized
from app.core.security import decode_access_token, hash_token
from app.models.auth import User, UserSession

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
BearerToken = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]

STAFF_FILTER_ROLES = frozenset({"admin", "radiologia_manager"})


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


def require_password_changed(user: CurrentUser) -> User:
    if user.must_change_password:
        raise forbidden("Debe cambiar la contraseña antes de continuar.")
    return user


PasswordChangedUser = Annotated[User, Depends(require_password_changed)]


def require_roles(*roles: str) -> Callable[..., User]:
    allowed = frozenset(roles)

    def _checker(user: PasswordChangedUser, request: Request, db: DbSession) -> User:
        if user.role not in allowed:
            from app.audit.service import log_event

            log_event(
                db,
                event_type="access_denied",
                user_id=user.user_id,
                ip_address=get_client_ip(request),
                user_agent=request.headers.get("User-Agent"),
                resource_type="api",
                resource_id=request.url.path,
                details={"required_roles": sorted(allowed), "user_role": user.role},
            )
            raise forbidden()
        return user

    return _checker


def can_use_staff_filters(user: User) -> bool:
    return user.role in STAFF_FILTER_ROLES


AdminUser = Annotated[User, Depends(require_roles("admin"))]

ExportUser = Annotated[User, Depends(require_roles("admin", "radiologia_manager"))]


def get_client_ip(request: Request) -> str | None:
    settings = get_settings()
    trusted = settings.trusted_proxy_ip_set
    peer = request.client.host if request.client else None

    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded and peer and peer in trusted:
        candidate = forwarded.split(",")[0].strip()
    else:
        candidate = peer

    if not candidate:
        return None
    try:
        ipaddress.ip_address(candidate)
    except ValueError:
        return None
    return candidate


def rate_limit_key(prefix: str, request: Request, email: str | None = None) -> str:
    ip = get_client_ip(request) or "unknown"
    if email:
        digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()[:16]
        return f"{prefix}:{ip}:{digest}"
    return f"{prefix}:{ip}"


def rate_limit_key_for_user(prefix: str, request: Request, user_id) -> str:
    ip = get_client_ip(request) or "unknown"
    return f"{prefix}:{ip}:{user_id}"
