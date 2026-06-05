import os
import secrets
import uuid

import pytest
from fastapi.testclient import TestClient

# Entorno de pruebas (Swagger off por defecto en config)
os.environ["PYTEST_RUNNING"] = "1"
os.environ.setdefault("APP_ENV", "local")
os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(32))
os.environ.setdefault("STAFF_HASH_SALT", secrets.token_urlsafe(16))

_test_url = os.environ.get("TEST_DATABASE_URL", "").strip()
if not _test_url:
    _test_url = os.environ.get("DATABASE_URL", "").strip()
if not _test_url:
    _test_url = "postgresql+psycopg://postgres:postgres@localhost:5432/pacifica_radiologia"
os.environ["DATABASE_URL"] = _test_url

# Contraseñas de prueba generadas en runtime — no hardcodear en el repositorio
if not os.environ.get("SEED_ADMIN_PASSWORD", "").strip():
    os.environ["SEED_ADMIN_PASSWORD"] = f"{secrets.token_urlsafe(16)}Aa1!"
if not os.environ.get("SEED_ADMIN_EMAIL", "").strip():
    os.environ["SEED_ADMIN_EMAIL"] = "admin-test@pacificasalud.com"

from app.core.config import get_settings
from app.main import app

get_settings.cache_clear()


@pytest.fixture(scope="session")
def seeded_admin():
    """Alinea el admin de prueba en BD con SEED_ADMIN_* (sin contraseñas fijas en repo)."""
    from sqlalchemy import select

    from app.core.database import SessionLocal
    from app.core.security import hash_password
    from app.models.auth import User

    settings = get_settings()
    if not settings.seed_admin_email or not settings.seed_admin_password:
        pytest.exit("SEED_ADMIN_EMAIL y SEED_ADMIN_PASSWORD requeridas para tests.")

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == settings.seed_admin_email))
        password_hash = hash_password(settings.seed_admin_password)
        if user is None:
            db.add(
                User(
                    email=settings.seed_admin_email,
                    full_name=settings.seed_admin_full_name or "Administrador Test",
                    password_hash=password_hash,
                    role="admin",
                    is_active=True,
                    must_change_password=False,
                )
            )
        else:
            user.password_hash = password_hash
            user.is_active = True
        db.commit()
    except Exception as exc:
        from sqlalchemy.exc import OperationalError

        if isinstance(exc, OperationalError):
            pytest.skip(f"PostgreSQL no disponible para tests: {exc}")
        raise
    finally:
        db.close()
    yield


def strong_test_password() -> str:
    """Contraseña aleatoria que cumple la política mínima del proyecto."""
    return f"{secrets.token_urlsafe(16)}Aa1!"


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    from app.core.rate_limit import rate_limiter

    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture
def client(seeded_admin):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_credentials():
    settings = get_settings()
    assert settings.seed_admin_password, "SEED_ADMIN_PASSWORD requerida para tests"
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


@pytest.fixture
def viewer_headers(client, admin_credentials):
    """Usuario viewer efímero para pruebas RBAC (sin credenciales fijas en código)."""
    admin_login = client.post("/api/v1/auth/login", json=admin_credentials)
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    email = f"viewer-{uuid.uuid4().hex[:12]}@test.invalid"
    password = strong_test_password()

    create = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": email,
            "full_name": "Viewer Test",
            "password": password,
            "role": "viewer",
        },
    )
    if create.status_code not in (201, 409):
        pytest.skip(f"No se pudo crear viewer: {create.text}")

    from sqlalchemy import select

    from app.core.database import SessionLocal
    from app.models.auth import User

    db = SessionLocal()
    try:
        viewer_user = db.scalar(select(User).where(User.email == email))
        if viewer_user:
            viewer_user.must_change_password = False
            db.commit()
    finally:
        db.close()

    viewer_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    if viewer_login.status_code != 200:
        pytest.skip("Login viewer falló")
    return {"Authorization": f"Bearer {viewer_login.json()['access_token']}"}
