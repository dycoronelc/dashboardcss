"""Pruebas API dashboard (Fase 4)."""

import re

FORBIDDEN_PATIENT_KEYS = re.compile(
    r"patient_name|patient_id|cedula|identificacion|expediente",
    re.IGNORECASE,
)


def test_dashboard_requires_auth(client):
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code == 401


def test_dashboard_forbidden_filter(client, auth_headers):
    response = client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers,
        params={"patient_name": "test"},
    )
    assert response.status_code == 400


def test_dashboard_summary(client, auth_headers):
    response = client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers,
        params={"date_from": "2026-05-01", "date_to": "2026-05-18"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "performed_count" in data
    assert "sites" in data
    assert FORBIDDEN_PATIENT_KEYS.search(response.text) is None
    assert data["performed_count"] >= 0


def test_dashboard_filter_options(client, auth_headers):
    response = client.get("/api/v1/dashboard/filters/options", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "sites" in data
    assert "modalities" in data
    assert len(data["sites"]) >= 2


def test_dashboard_trends_daily(client, auth_headers):
    response = client.get(
        "/api/v1/dashboard/trends/daily",
        headers=auth_headers,
        params={"date_from": "2026-05-01", "date_to": "2026-05-18"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)
