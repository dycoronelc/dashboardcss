import uuid

from fastapi import APIRouter, Request

from app.audit.service import log_event
from app.auth.schemas import UserPublic
from app.core.config import get_settings
from app.core.deps import AdminUser, DbSession, get_client_ip, rate_limit_key_for_user
from app.core.exceptions import too_many_requests
from app.core.rate_limit import rate_limiter
from app.users import schemas, service

router = APIRouter(prefix="/api/v1/users", tags=["users"])
settings = get_settings()


@router.get("", response_model=schemas.UserListResponse)
def list_users(_admin: AdminUser, db: DbSession):
    items, total = service.list_users(db)
    return schemas.UserListResponse(items=items, total=total)


@router.post("", response_model=UserPublic, status_code=201)
def create_user(
    body: schemas.UserCreate,
    admin: AdminUser,
    request: Request,
    db: DbSession,
):
    key = rate_limit_key_for_user("user_create", request, admin.user_id)
    if not rate_limiter.check(key, max_calls=settings.user_create_rate_limit_per_minute):
        log_event(
            db,
            event_type="user_create_rate_limited",
            user_id=admin.user_id,
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("User-Agent"),
            resource_type="users",
            details={"email": body.email.lower()},
        )
        raise too_many_requests(
            "Demasiadas creaciones de usuario. Intente nuevamente en un minuto."
        )
    return service.create_user(db, body, actor_id=admin.user_id)


@router.get("/{user_id}", response_model=schemas.UserDetail)
def get_user(user_id: uuid.UUID, _admin: AdminUser, db: DbSession):
    return service.get_user_detail(db, user_id)


@router.patch("/{user_id}", response_model=UserPublic)
def update_user(user_id: uuid.UUID, body: schemas.UserUpdate, admin: AdminUser, db: DbSession):
    return service.update_user(db, user_id, body, actor_id=admin.user_id)


@router.patch("/{user_id}/deactivate", response_model=UserPublic)
def deactivate_user(user_id: uuid.UUID, admin: AdminUser, db: DbSession):
    return service.set_user_active(db, user_id, active=False, actor_id=admin.user_id)


@router.patch("/{user_id}/activate", response_model=UserPublic)
def activate_user(user_id: uuid.UUID, admin: AdminUser, db: DbSession):
    return service.set_user_active(db, user_id, active=True, actor_id=admin.user_id)


@router.post("/{user_id}/force-password-reset", response_model=schemas.ForcePasswordResetResponse)
def force_password_reset(user_id: uuid.UUID, admin: AdminUser, db: DbSession):
    service.force_password_reset(db, user_id, actor_id=admin.user_id)
    return schemas.ForcePasswordResetResponse(
        message="Se solicitó el cambio de contraseña. Las sesiones activas fueron cerradas.",
    )
