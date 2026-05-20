import os

import pytest
from fastapi.testclient import TestClient

# Asegurar entorno local para Swagger y tokens de reset en pruebas
os.environ.setdefault("APP_ENV", "local")

from app.core.config import get_settings
from app.main import app

get_settings.cache_clear()


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    from app.core.rate_limit import rate_limiter

    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_credentials():
    settings = get_settings()
    return {
        "email": settings.seed_admin_email,
        "password": settings.seed_admin_password,
    }


@pytest.fixture
def auth_headers(client, admin_credentials):
    login = client.post("/api/v1/auth/login", json=admin_credentials)
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
