"""Pruebas unitarias de validación de configuración (sin dependencia de PostgreSQL)."""

import pytest

from app.core.config import Settings
from app.core.startup import database_url_validation_error, validate_settings


def test_database_url_rejects_postgres_postgres_placeholder():
    err = database_url_validation_error(
        "postgresql+psycopg://postgres:postgres@localhost:5432/pacifica_radiologia",
        required=True,
    )
    assert err is not None
    assert "postgres/postgres" in err


def test_database_url_required_when_flag_set():
    err = database_url_validation_error("", required=True)
    assert err == "DATABASE_URL es obligatoria."


def test_database_url_accepts_app_user():
    err = database_url_validation_error(
        "postgresql+psycopg://dashboard_app:Str0ngP@ssw0rd!@localhost:5432/pacifica_radiologia",
        required=True,
    )
    assert err is None


def test_validate_settings_rejects_prod_postgres_postgres(monkeypatch):
    monkeypatch.delenv("PYTEST_RUNNING", raising=False)
    settings = Settings(
        app_env="prod",
        database_url="postgresql+psycopg://postgres:postgres@localhost:5432/pacifica_radiologia",
        jwt_secret="a" * 32,
        staff_hash_salt="b" * 16,
    )
    with pytest.raises(RuntimeError, match="postgres/postgres"):
        validate_settings(settings)


def test_validate_settings_requires_database_url_in_dev(monkeypatch):
    monkeypatch.delenv("PYTEST_RUNNING", raising=False)
    settings = Settings(
        app_env="dev",
        database_url="",
        jwt_secret="a" * 32,
        staff_hash_salt="b" * 16,
    )
    with pytest.raises(RuntimeError, match="DATABASE_URL es obligatoria"):
        validate_settings(settings)
