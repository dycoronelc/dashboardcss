"""Pruebas de seguridad, privacidad e informe CSS."""

import re

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings

FORBIDDEN_PATIENT_KEYS = re.compile(
    r"patient_name|patient_id|cedula|identificacion|expediente|mrn",
    re.IGNORECASE,
)


def test_informe_rejects_patient_filter(client, auth_headers):
    response = client.get(
        "/api/v1/informe/productividad-puntos/summary",
        headers=auth_headers,
        params={"patient_name": "test"},
    )
    assert response.status_code == 400


def test_informe_rejects_unknown_query_param(client, auth_headers):
    response = client.get(
        "/api/v1/informe/turnos/summary",
        headers=auth_headers,
        params={"foo": "bar"},
    )
    assert response.status_code == 400


def test_informe_summary_no_patient_fields(client, auth_headers):
    response = client.get(
        "/api/v1/informe/productividad-puntos/summary",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert FORBIDDEN_PATIENT_KEYS.search(response.text) is None


def test_informe_requires_auth(client):
    response = client.get("/api/v1/informe/rfm/summary")
    assert response.status_code == 401


def test_capacity_requires_auth(client):
    response = client.get("/api/v1/capacity/summary")
    assert response.status_code == 401


def test_audit_events_require_admin(client, auth_headers):
    response = client.get("/api/v1/audit/events", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total"] >= 1


def test_login_creates_audit_event(client, admin_credentials):
    client.post("/api/v1/auth/login", json=admin_credentials)
    login = client.post("/api/v1/auth/login", json=admin_credentials)
    token = login.json()["access_token"]
    events = client.get(
        "/api/v1/audit/events",
        headers={"Authorization": f"Bearer {token}"},
        params={"event_type": "login_success", "limit": 5},
    )
    assert events.status_code == 200
    types = {e["event_type"] for e in events.json()["items"]}
    assert "login_success" in types


def test_security_headers_present(client):
    response = client.get("/health")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"


def test_swagger_disabled_by_default(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.delenv("SWAGGER_ENABLED", raising=False)
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    assert app.docs_url is None
    assert app.openapi_url is None
    get_settings.cache_clear()


def test_viewer_cannot_access_audit(client, viewer_headers):
    response = client.get("/api/v1/audit/events", headers=viewer_headers)
    assert response.status_code == 403


def test_https_required_in_production(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    get_settings.cache_clear()
    from app.main import create_app

    prod = create_app()
    with TestClient(prod, base_url="http://test") as prod_client:
        response = prod_client.get("/api/v1/auth/me", headers={"Authorization": "Bearer x"})
        assert response.status_code == 403
        health = prod_client.get("/health")
        assert health.status_code == 200
    get_settings.cache_clear()
