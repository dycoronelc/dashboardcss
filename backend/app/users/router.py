import uuid

from fastapi import APIRouter

from app.auth.schemas import UserPublic
from app.core.deps import AdminUser, DbSession
from app.users import schemas, service

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("", response_model=schemas.UserListResponse)
def list_users(_admin: AdminUser, db: DbSession):
    items, total = service.list_users(db)
    return schemas.UserListResponse(items=items, total=total)


@router.post("", response_model=UserPublic, status_code=201)
def create_user(body: schemas.UserCreate, admin: AdminUser, db: DbSession):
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
    dev_token = service.force_password_reset(db, user_id, actor_id=admin.user_id)
    return schemas.ForcePasswordResetResponse(
        message="Se solicitó el cambio de contraseña. Las sesiones activas fueron cerradas.",
        dev_reset_token=dev_token,
    )
