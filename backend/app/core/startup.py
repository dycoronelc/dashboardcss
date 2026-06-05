"""Validación de configuración al arranque (fail-fast)."""

from __future__ import annotations

import os

from sqlalchemy.engine import make_url

from app.core.config import Settings

_INSECURE_JWT = frozenset({"", "change-me", "changeme", "secret", "jwt-secret"})
_INSECURE_SALT = frozenset({"", "change-me-staff-salt", "changeme"})
_INSECURE_DB_PASSWORDS = frozenset(
    {
        "",
        "postgres",
        "cambiar",
        "changeme",
        "password",
        "admin",
        "change-me",
        "change_me",
    }
)


def database_url_validation_error(database_url: str, *, required: bool) -> str | None:
    """Devuelve mensaje de error si DATABASE_URL falta o usa credenciales placeholder."""
    stripped = database_url.strip()
    if not stripped:
        return "DATABASE_URL es obligatoria." if required else None

    lowered = stripped.lower()
    if "postgresql" not in lowered and "postgres" not in lowered:
        return "DATABASE_URL debe apuntar a PostgreSQL."

    try:
        parsed = make_url(stripped)
    except Exception:
        return "DATABASE_URL no es una URL válida."

    user = (parsed.username or "").strip().lower()
    password = (parsed.password or "").strip().lower()

    if user == "postgres" and password == "postgres":
        return (
            "DATABASE_URL no puede usar credenciales placeholder postgres/postgres; "
            "defina un usuario de aplicación dedicado en .env."
        )

    if user == "postgres" and password in _INSECURE_DB_PASSWORDS:
        return (
            "DATABASE_URL no puede usar el superusuario postgres con contraseña "
            "placeholder; use un usuario de aplicación con contraseña fuerte."
        )

    if password in _INSECURE_DB_PASSWORDS:
        return "DATABASE_URL no puede usar contraseñas placeholder o vacías."

    return None


def validate_settings(settings: Settings) -> None:
    errors: list[str] = []

    if settings.app_env in ("dev", "prod"):
        if settings.jwt_secret.strip().lower() in _INSECURE_JWT or len(settings.jwt_secret) < 32:
            errors.append("JWT_SECRET debe tener al menos 32 caracteres y no ser un valor por defecto.")
        if settings.staff_hash_salt.strip().lower() in _INSECURE_SALT or len(settings.staff_hash_salt) < 16:
            errors.append("STAFF_HASH_SALT debe ser aleatorio, no vacío y >= 16 caracteres.")

    db_required = settings.app_env in ("dev", "prod")
    db_error = database_url_validation_error(settings.database_url, required=db_required)
    if db_error:
        errors.append(db_error)
    elif settings.app_env == "local" and settings.database_url.strip():
        # En pytest se permite URL legacy solo vía TEST_DATABASE_URL / conftest
        if os.environ.get("PYTEST_RUNNING") != "1":
            local_db_error = database_url_validation_error(settings.database_url, required=True)
            if local_db_error:
                errors.append(local_db_error)

    if errors:
        joined = " ".join(errors)
        raise RuntimeError(f"Configuración insegura ({settings.app_env}): {joined}")
