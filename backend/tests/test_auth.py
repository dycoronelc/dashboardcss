"""Pruebas de autenticación y autorización (Fase 2)."""

import re

from app.core.config import get_settings
from app.core.security import hash_token

FORBIDDEN_PATIENT_KEYS = re.compile(
    r"patient_name|patient_id|cedula|identificacion|expediente",
    re.IGNORECASE,
)


def test_health_public(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ("ok", "degraded")


def test_me_requires_auth(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_login_invalid_credentials(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "noexiste@pacificasalud.com", "password": "WrongPass1!"},
    )
    assert response.status_code == 401


def test_login_success_and_me(client, admin_credentials):
    login = client.post("/api/v1/auth/login", json=admin_credentials)
    assert login.status_code == 200
    body = login.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["expires_in"] <= 3600
    assert FORBIDDEN_PATIENT_KEYS.search(login.text) is None

    token = body["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    user = me.json()
    assert user["email"] == admin_credentials["email"]
    assert user["role"] == "admin"
    assert FORBIDDEN_PATIENT_KEYS.search(me.text) is None


def test_single_active_session(client, admin_credentials):
    first = client.post("/api/v1/auth/login", json=admin_credentials).json()["access_token"]
    second = client.post("/api/v1/auth/login", json=admin_credentials).json()["access_token"]

    old_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {first}"})
    assert old_me.status_code == 401

    new_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {second}"})
    assert new_me.status_code == 200


def test_logout_revokes_token(client, admin_credentials):
    login = client.post("/api/v1/auth/login", json=admin_credentials)
    token = login.json()["access_token"]

    logout = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout.status_code == 200

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 401


def test_users_list_requires_admin(client, admin_credentials):
    login = client.post("/api/v1/auth/login", json=admin_credentials)
    token = login.json()["access_token"]
    response = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert FORBIDDEN_PATIENT_KEYS.search(response.text) is None


def test_session_stores_token_hash_not_plain(client, admin_credentials):
    from sqlalchemy import select

    from app.core.database import SessionLocal
    from app.models.auth import UserSession

    login = client.post("/api/v1/auth/login", json=admin_credentials)
    token = login.json()["access_token"]
    expected_hash = hash_token(token)

    db = SessionLocal()
    try:
        session = db.scalar(
            select(UserSession).where(UserSession.token_hash == expected_hash)
        )
        assert session is not None
        assert session.token_hash != token
        assert len(session.token_hash) == 64
    finally:
        db.close()


def test_forgot_password_generic_message(client, admin_credentials):
    settings = get_settings()
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": admin_credentials["email"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert "correo" in data["message"].lower() or "registrado" in data["message"].lower()
    if settings.app_env == "local":
        assert data.get("dev_reset_token")


def test_swagger_disabled_in_prod(monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    get_settings.cache_clear()
    prod_settings = get_settings()
    assert prod_settings.swagger_enabled is False

    from app.main import create_app

    prod_app = create_app()
    assert prod_app.docs_url is None
    assert prod_app.openapi_url is None
    get_settings.cache_clear()
