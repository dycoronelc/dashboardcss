"""Validación de configuración al arranque (fail-fast)."""

from __future__ import annotations

from app.core.config import Settings

_INSECURE_JWT = frozenset({"", "change-me", "changeme", "secret", "jwt-secret"})
_INSECURE_SALT = frozenset({"", "change-me-staff-salt", "changeme"})


def validate_settings(settings: Settings) -> None:
    errors: list[str] = []

    if settings.app_env in ("dev", "prod"):
        if settings.jwt_secret.strip().lower() in _INSECURE_JWT or len(settings.jwt_secret) < 32:
            errors.append("JWT_SECRET debe tener al menos 32 caracteres y no ser un valor por defecto.")
        if settings.staff_hash_salt.strip().lower() in _INSECURE_SALT or len(settings.staff_hash_salt) < 16:
            errors.append("STAFF_HASH_SALT debe ser aleatorio, no vacío y >= 16 caracteres.")

    if settings.app_env == "prod":
        if not settings.database_url or "postgres" not in settings.database_url:
            errors.append("DATABASE_URL es obligatoria en producción.")

    if errors:
        joined = " ".join(errors)
        raise RuntimeError(f"Configuración insegura ({settings.app_env}): {joined}")
