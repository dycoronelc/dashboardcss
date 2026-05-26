"""Middleware de seguridad (HTTPS, restricción Swagger por IP)."""

from __future__ import annotations

import ipaddress

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.responses import Response

from app.core.config import get_settings
from app.core.deps import get_client_ip

_SWAGGER_PATHS = frozenset({"/docs", "/redoc", "/openapi.json"})
_PUBLIC_API_PREFIXES = (
    "/api/v1/auth/login",
    "/api/v1/auth/forgot-password",
    "/api/v1/auth/reset-password",
)
_HEALTH_PATH = "/health"


def _ip_allowed(client_ip: str | None, allowed: frozenset[str]) -> bool:
    if not client_ip:
        return False
    if client_ip in allowed:
        return True
    try:
        addr = ipaddress.ip_address(client_ip)
    except ValueError:
        return False
    if addr.is_loopback and ("127.0.0.1" in allowed or "::1" in allowed):
        return True
    return False


async def enforce_https_middleware(request: Request, call_next) -> Response:
    settings = get_settings()
    if not settings.enforce_https or request.url.path == _HEALTH_PATH:
        return await call_next(request)

    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    if proto and proto.lower() == "https":
        return await call_next(request)

    return JSONResponse(
        status_code=403,
        content={
            "detail": "HTTPS es obligatorio en este entorno. Configure el proxy o balanceador con TLS."
        },
    )


async def swagger_ip_guard_middleware(request: Request, call_next) -> Response:
    settings = get_settings()
    if not settings.swagger_enabled or request.url.path not in _SWAGGER_PATHS:
        return await call_next(request)

    client_ip = get_client_ip(request)
    if not _ip_allowed(client_ip, settings.swagger_allowed_ip_set):
        return JSONResponse(
            status_code=403,
            content={"detail": "Acceso a documentación API restringido por IP."},
        )

    return await call_next(request)


async def api_auth_guard_middleware(request: Request, call_next) -> Response:
    """Defensa en profundidad: /api/v1/* requiere Authorization salvo auth público."""
    if request.method == "OPTIONS":
        return await call_next(request)

    path = request.url.path
    if not path.startswith("/api/v1/"):
        return await call_next(request)
    if any(path.startswith(prefix) for prefix in _PUBLIC_API_PREFIXES):
        return await call_next(request)

    auth = request.headers.get("Authorization", "")
    if not auth.lower().startswith("bearer "):
        return JSONResponse(status_code=401, content={"detail": "No autenticado."})

    return await call_next(request)
