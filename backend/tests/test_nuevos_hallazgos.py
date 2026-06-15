"""Pruebas para hallazgos NuevosHallazgos.pdf (15/06/2026)."""

import uuid

import pytest

from app.core.config import get_settings
from app.etl.public_errors import ETL_PUBLIC_ERROR_MESSAGE, public_etl_error_message
from app.etl.schemas import EtlRunResponse


def _strong_password() -> str:
    import secrets

    return f"{secrets.token_urlsafe(16)}Aa1!"


def test_public_etl_error_message_hides_technical_details():
    public = public_etl_error_message(
        "FAILED",
        "DPY-6005: cannot connect to database (CONNECTION_ID=abc)",
    )
    assert public == ETL_PUBLIC_ERROR_MESSAGE
    assert "DPY" not in public
    assert "CONNECTION_ID" not in public


def test_etl_run_response_sanitizes_error_message():
    class FakeRun:
        run_id = uuid.uuid4()
        job_name = "nightly"
        status = "FAILED"
        started_at = __import__("datetime").datetime.now(__import__("datetime").UTC)
        finished_at = started_at
        window_start = None
        window_end = None
        extracted_count = 0
        inserted_count = 0
        updated_count = 0
        skipped_count = 0
        error_message = "DPY-6005: timed out"
        metadata_ = {}

    response = EtlRunResponse.from_run(FakeRun())
    assert response.error_message == ETL_PUBLIC_ERROR_MESSAGE


def test_user_create_rate_limit(client, auth_headers, monkeypatch):
    monkeypatch.setenv("USER_CREATE_RATE_LIMIT_PER_MINUTE", "2")
    get_settings.cache_clear()

    payload_base = {
        "full_name": "Rate Limit Test",
        "password": _strong_password(),
        "role": "viewer",
    }
    for i in range(2):
        response = client.post(
            "/api/v1/users",
            headers=auth_headers,
            json={**payload_base, "email": f"ratelimit-{uuid.uuid4().hex[:8]}@test.invalid"},
        )
        assert response.status_code == 201, response.text

    blocked = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={**payload_base, "email": f"ratelimit-{uuid.uuid4().hex[:8]}@test.invalid"},
    )
    assert blocked.status_code == 429
    get_settings.cache_clear()


def test_viewer_cannot_access_etl_runs(client, viewer_headers):
    response = client.get("/api/v1/etl/runs", headers=viewer_headers)
    assert response.status_code == 403
