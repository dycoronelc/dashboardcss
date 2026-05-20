from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import bad_request, unauthorized
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)
from app.models.auth import PasswordResetToken, User, UserSession


def _revoke_active_sessions(db: Session, user_id: uuid.UUID) -> None:
    now = datetime.now(UTC)
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active:
        raise unauthorized("Credenciales inválidas.")
    if not verify_password(password, user.password_hash):
        raise unauthorized("Credenciales inválidas.")
    return user


def login_user(
    db: Session,
    *,
    email: str,
    password: str,
    user_agent: str | None,
    ip_address: str | None,
    settings: Settings | None = None,
) -> tuple[str, int, User]:
    settings = settings or get_settings()
    user = authenticate_user(db, email, password)

    _revoke_active_sessions(db, user.user_id)

    session_id = uuid.uuid4()
    token, expires_at = create_access_token(
        user_id=user.user_id,
        role=user.role,
        session_id=session_id,
        settings=settings,
    )

    db.add(
        UserSession(
            session_id=session_id,
            user_id=user.user_id,
            token_hash=hash_token(token),
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(user)

    expires_in = settings.jwt_access_token_expire_minutes * 60
    return token, expires_in, user


def logout_user(db: Session, *, token: str) -> None:
    token_hash = hash_token(token)
    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
        )
    )
    if session is None:
        return
    session.revoked_at = datetime.now(UTC)
    db.commit()


def request_password_reset(
    db: Session,
    *,
    email: str,
    settings: Settings | None = None,
) -> str | None:
    """Crea token de reset si el usuario existe. Retorna token plano solo para dev local."""
    settings = settings or get_settings()
    user = db.scalar(select(User).where(User.email == email, User.is_active.is_(True)))
    if user is None:
        return None

    plain_token = generate_opaque_token()
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.password_reset_expire_minutes)

    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.user_id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=datetime.now(UTC))
    )

    db.add(
        PasswordResetToken(
            user_id=user.user_id,
            token_hash=hash_token(plain_token),
            expires_at=expires_at,
        )
    )
    db.commit()

    if settings.app_env == "local" and settings.password_reset_expose_token_in_local:
        return plain_token
    return None


def reset_password(
    db: Session,
    *,
    token: str,
    new_password: str,
    confirm_password: str,
    settings: Settings | None = None,
) -> None:
    settings = settings or get_settings()
    if new_password != confirm_password:
        raise bad_request("Las contraseñas no coinciden.")

    try:
        validate_password_strength(new_password, settings)
    except ValueError as exc:
        raise bad_request(str(exc)) from exc

    token_hash = hash_token(token)
    reset_row = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
        )
    )
    if reset_row is None:
        raise bad_request("Token de recuperación inválido o expirado.")

    if reset_row.expires_at < datetime.now(UTC):
        raise bad_request("Token de recuperación inválido o expirado.")

    user = db.get(User, reset_row.user_id)
    if user is None or not user.is_active:
        raise bad_request("Token de recuperación inválido o expirado.")

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    reset_row.used_at = datetime.now(UTC)
    _revoke_active_sessions(db, user.user_id)
    db.commit()
