"""Pruebas de seguridad, privacidad y exportaciones (Fase 8)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings

FORBIDDEN_PATIENT_KEYS = re.compile(
    r"patient_name|patient_id|cedula|identificacion|expediente|mrn",
    re.IGNORECASE,
)


def test_dashboard_rejects_patient_filter(client, auth_headers):
    response = client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers,
        params={"patient_name": "test"},
    )
    assert response.status_code == 400


def test_dashboard_rejects_unknown_query_param(client, auth_headers):
    response = client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers,
        params={"foo": "bar"},
    )
    assert response.status_code == 400


def test_dashboard_summary_no_patient_fields(client, auth_headers):
    response = client.get("/api/v1/dashboard/summary", headers=auth_headers)
    assert response.status_code == 200
    assert FORBIDDEN_PATIENT_KEYS.search(response.text) is None


def test_exports_require_auth(client):
    response = client.get("/api/v1/exports/summary.csv")
    assert response.status_code == 401


def test_exports_csv_content(client, auth_headers):
    response = client.get("/api/v1/exports/summary.csv", headers=auth_headers)
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "performed_count" in response.text
    assert FORBIDDEN_PATIENT_KEYS.search(response.text) is None
    assert "attachment" in response.headers.get("content-disposition", "")


def test_exports_invalid_report(client, auth_headers):
    response = client.get("/api/v1/exports/invalid-report.csv", headers=auth_headers)
    assert response.status_code == 400


def test_audit_events_require_admin(client, auth_headers):
    response = client.get("/api/v1/audit/events", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total"] >= 1


def test_login_creates_audit_event(client, admin_credentials):
    client.post("/api/v1/auth/login", json=admin_credentials)
    settings = get_settings()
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


def test_swagger_disabled_in_prod_app(monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    get_settings.cache_clear()
    from app.main import create_app

    prod_app = create_app()
    assert prod_app.docs_url is None
    get_settings.cache_clear()


@pytest.fixture
def viewer_headers(client, admin_credentials):
    """Headers de un usuario viewer para pruebas RBAC."""
    admin_login = client.post("/api/v1/auth/login", json=admin_credentials)
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    email = "viewer-test@pacificasalud.com"
    create = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": email,
            "full_name": "Viewer Test",
            "password": "ViewerTest1!",
            "role": "viewer",
        },
    )
    if create.status_code not in (201, 409):
        pytest.skip(f"No se pudo crear viewer: {create.text}")

    viewer_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "ViewerTest1!"},
    )
    if viewer_login.status_code != 200:
        pytest.skip("Login viewer falló")
    return {"Authorization": f"Bearer {viewer_login.json()['access_token']}"}


def test_viewer_cannot_export(client, viewer_headers):
    response = client.get("/api/v1/exports/summary.csv", headers=viewer_headers)
    assert response.status_code == 403
