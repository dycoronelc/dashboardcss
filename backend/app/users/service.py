from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.audit.service import log_event
from app.auth.schemas import UserPublic
from app.core.config import Settings, get_settings
from app.core.exceptions import bad_request, conflict, not_found
from app.core.security import (
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_password_strength,
)
from app.models.auth import PasswordResetToken, User, UserSession
from app.users.schemas import SessionInfo, UserCreate, UserDetail, UserUpdate


def list_users(db: Session) -> tuple[list[UserPublic], int]:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    items = [UserPublic.model_validate(u) for u in users]
    return items, len(items)


def get_user_detail(db: Session, user_id: uuid.UUID) -> UserDetail:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Usuario no encontrado.")

    last_session = db.scalar(
        select(UserSession)
        .where(UserSession.user_id == user_id)
        .order_by(UserSession.issued_at.desc())
        .limit(1)
    )
    detail = UserDetail.model_validate(user)
    if last_session:
        detail.last_session = SessionInfo.model_validate(last_session)
    return detail


def create_user(
    db: Session,
    data: UserCreate,
    settings: Settings | None = None,
    *,
    actor_id: uuid.UUID | None = None,
) -> UserPublic:
    settings = settings or get_settings()
    email = data.email.lower()

    if db.scalar(select(User).where(User.email == email)):
        raise conflict("Ya existe un usuario con ese correo.")

    try:
        validate_password_strength(data.password, settings)
    except ValueError as exc:
        raise bad_request(str(exc)) from exc

    user = User(
        email=email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role,
        is_active=True,
        must_change_password=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_event(
        db,
        event_type="user_created",
        user_id=actor_id,
        resource_type="user",
        resource_id=str(user.user_id),
        details={"email": user.email, "role": user.role},
    )
    return UserPublic.model_validate(user)


def update_user(
    db: Session,
    user_id: uuid.UUID,
    data: UserUpdate,
    *,
    actor_id: uuid.UUID | None = None,
) -> UserPublic:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Usuario no encontrado.")

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active

    db.commit()
    db.refresh(user)
    log_event(
        db,
        event_type="user_updated",
        user_id=actor_id,
        resource_type="user",
        resource_id=str(user.user_id),
        details=data.model_dump(exclude_unset=True),
    )
    return UserPublic.model_validate(user)


def set_user_active(
    db: Session,
    user_id: uuid.UUID,
    *,
    active: bool,
    actor_id: uuid.UUID | None = None,
) -> UserPublic:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Usuario no encontrado.")

    user.is_active = active
    if not active:
        now = datetime.now(UTC)
        db.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
    db.commit()
    db.refresh(user)
    log_event(
        db,
        event_type="user_activated" if active else "user_deactivated",
        user_id=actor_id,
        resource_type="user",
        resource_id=str(user.user_id),
    )
    return UserPublic.model_validate(user)


def force_password_reset(
    db: Session,
    user_id: uuid.UUID,
    settings: Settings | None = None,
    *,
    actor_id: uuid.UUID | None = None,
) -> str | None:
    settings = settings or get_settings()
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Usuario no encontrado.")

    plain_token = generate_opaque_token()
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.password_reset_expire_minutes)

    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=datetime.now(UTC))
    )

    db.add(
        PasswordResetToken(
            user_id=user_id,
            token_hash=hash_token(plain_token),
            expires_at=expires_at,
        )
    )
    user.must_change_password = True
    now = datetime.now(UTC)
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()
    log_event(
        db,
        event_type="user_password_reset_forced",
        user_id=actor_id,
        resource_type="user",
        resource_id=str(user_id),
    )

    if settings.password_reset_expose_token_in_local and settings.app_env == "local":
        import structlog

        structlog.get_logger().info(
            "password_reset_token_dev_only",
            user_id=str(user_id),
            token=plain_token,
        )
    return None
