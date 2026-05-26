from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.audit.router import router as audit_router
from app.auth.router import router as auth_router
from app.core.config import get_settings
from app.core.startup import validate_settings
from app.core.database import check_database_connection
from app.core.middleware import (
    api_auth_guard_middleware,
    enforce_https_middleware,
    swagger_ip_guard_middleware,
)
from app.dashboard.router import router as dashboard_router
from app.etl.router import router as etl_router
from app.exports.router import router as exports_router
from app.users.router import router as users_router

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    validate_settings(settings)
    logger.info("starting", app=settings.app_name, env=settings.app_env)
    yield
    logger.info("shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    docs_url = "/docs" if settings.swagger_enabled else None
    redoc_url = "/redoc" if settings.swagger_enabled else None
    openapi_url = "/openapi.json" if settings.swagger_enabled else None

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    @application.middleware("http")
    async def https_guard(request, call_next):
        return await enforce_https_middleware(request, call_next)

    @application.middleware("http")
    async def swagger_guard(request, call_next):
        return await swagger_ip_guard_middleware(request, call_next)

    @application.middleware("http")
    async def api_auth_guard(request, call_next):
        return await api_auth_guard_middleware(request, call_next)

    @application.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Cache-Control"] = "no-store"
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

    @application.middleware("http")
    async def request_logging(request, call_next):
        import time

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        if not request.url.path.startswith("/health"):
            logger.info(
                "http_request",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_ms=duration_ms,
            )
        return response

    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(etl_router)
    application.include_router(dashboard_router)
    application.include_router(exports_router)
    application.include_router(audit_router)

    @application.get("/health")
    def health():
        settings = get_settings()
        db_ok = False
        db_error: str | None = None
        try:
            db_ok = check_database_connection()
        except Exception as exc:  # noqa: BLE001
            db_error = str(exc)

        status = "ok" if db_ok else "degraded"
        if settings.is_production:
            return {"status": status}
        return {
            "status": status,
            "app_env": settings.app_env,
            "database": "connected" if db_ok else "disconnected",
            "database_error": db_error,
        }

    return application


app = create_app()
