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


def test_swagger_disabled_by_default(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.delenv("SWAGGER_ENABLED", raising=False)
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    assert app.docs_url is None
    assert app.openapi_url is None
    get_settings.cache_clear()


def test_swagger_disabled_in_prod_even_if_env_true(monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("SWAGGER_ENABLED", "true")
    get_settings.cache_clear()
    from app.main import create_app

    prod_app = create_app()
    assert prod_app.docs_url is None
    get_settings.cache_clear()


def test_viewer_cannot_access_productivity_radiologists(client, viewer_headers):
    response = client.get(
        "/api/v1/dashboard/productivity/radiologists",
        headers=viewer_headers,
    )
    assert response.status_code == 403


def test_viewer_cannot_access_productivity_technologists(client, viewer_headers):
    response = client.get(
        "/api/v1/dashboard/productivity/technologists",
        headers=viewer_headers,
    )
    assert response.status_code == 403


def test_viewer_cannot_export_productivity_radiologists(client, viewer_headers):
    response = client.get(
        "/api/v1/exports/productivity-radiologists.csv",
        headers=viewer_headers,
    )
    assert response.status_code == 403


def test_viewer_cannot_export_productivity_technologists(client, viewer_headers):
    response = client.get(
        "/api/v1/exports/productivity-technologists.csv",
        headers=viewer_headers,
    )
    assert response.status_code == 403


def test_viewer_cannot_use_staff_filter(client, viewer_headers):
    response = client.get(
        "/api/v1/dashboard/summary",
        headers=viewer_headers,
        params={"radiologist_id": 1},
    )
    assert response.status_code == 400


def test_csv_formula_neutralized():
    from app.exports.csv_utils import sanitize_csv_cell, to_csv

    assert sanitize_csv_cell("=cmd()") == "'=cmd()"
    csv_text = to_csv(["name"], [["=1+1"]])
    assert "'=1+1" in csv_text


def test_viewer_cannot_export(client, viewer_headers):
    response = client.get("/api/v1/exports/summary.csv", headers=viewer_headers)
    assert response.status_code == 403


def test_dashboard_requires_auth(client):
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code == 401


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


def test_swagger_ip_restriction_when_explicitly_enabled(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("SWAGGER_ENABLED", "true")
    monkeypatch.setenv("SWAGGER_ALLOWED_IPS", "203.0.113.1")
    get_settings.cache_clear()
    from app.main import create_app

    dev_app = create_app()
    with TestClient(dev_app) as dev_client:
        blocked = dev_client.get("/openapi.json")
        assert blocked.status_code == 403
    get_settings.cache_clear()
