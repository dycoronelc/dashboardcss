"""Hashing de contraseñas, JWT y tokens opacos."""

from __future__ import annotations

import hashlib
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
from jose import JWTError, jwt

from app.core.config import Settings, get_settings

BCRYPT_MAX_PASSWORD_BYTES = 72
UserRole = str  # admin | radiologia_manager | viewer

_PASSWORD_HAS_UPPER = re.compile(r"[A-Z]")
_PASSWORD_HAS_LOWER = re.compile(r"[a-z]")
_PASSWORD_HAS_DIGIT = re.compile(r"\d")
_PASSWORD_HAS_SYMBOL = re.compile(r"[^A-Za-z0-9]")


def hash_password(plain: str) -> str:
    raw = plain.encode("utf-8")
    if len(raw) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError(
            f"La contraseña supera {BCRYPT_MAX_PASSWORD_BYTES} bytes; use una más corta."
        )
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    raw = plain.encode("utf-8")
    if len(raw) > BCRYPT_MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(raw, hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def validate_password_strength(plain: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    if len(plain) < settings.password_min_length:
        raise ValueError(
            f"La contraseña debe tener al menos {settings.password_min_length} caracteres."
        )
    if not _PASSWORD_HAS_UPPER.search(plain):
        raise ValueError("La contraseña debe incluir al menos una mayúscula.")
    if not _PASSWORD_HAS_LOWER.search(plain):
        raise ValueError("La contraseña debe incluir al menos una minúscula.")
    if not _PASSWORD_HAS_DIGIT.search(plain):
        raise ValueError("La contraseña debe incluir al menos un número.")
    if not _PASSWORD_HAS_SYMBOL.search(plain):
        raise ValueError("La contraseña debe incluir al menos un símbolo.")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(
    *,
    user_id: uuid.UUID,
    role: str,
    session_id: uuid.UUID,
    settings: Settings | None = None,
) -> tuple[str, datetime]:
    settings = settings or get_settings()
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "sid": str(session_id),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise ValueError("Token inválido o expirado.") from exc
