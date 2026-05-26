from fastapi import APIRouter, HTTPException, Request, status

from app.audit.service import log_event
from app.auth import schemas, service
from app.core.config import get_settings
from app.core.deps import BearerToken, CurrentUser, DbSession, get_client_ip, rate_limit_key
from app.core.exceptions import too_many_requests
from app.core.rate_limit import rate_limiter

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
settings = get_settings()

FORGOT_PASSWORD_MESSAGE = (
    "Si el correo está registrado, recibirá instrucciones para restablecer su contraseña."
)


@router.post("/login", response_model=schemas.TokenResponse)
def login(body: schemas.LoginRequest, request: Request, db: DbSession):
    ip = get_client_ip(request)
    key = rate_limit_key("login", request, body.email.lower())
    if not rate_limiter.check(key, max_calls=settings.login_rate_limit_per_minute):
        raise too_many_requests()

    try:
        token, expires_in, user = service.login_user(
            db,
            email=body.email.lower(),
            password=body.password,
            user_agent=request.headers.get("User-Agent"),
            ip_address=ip,
        )
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            log_event(
                db,
                event_type="login_failed",
                ip_address=ip,
                user_agent=request.headers.get("User-Agent"),
                details={"email": body.email.lower()},
            )
        raise

    log_event(
        db,
        event_type="login_success",
        user_id=user.user_id,
        ip_address=ip,
        user_agent=request.headers.get("User-Agent"),
    )
    return schemas.TokenResponse(
        access_token=token,
        expires_in=expires_in,
        must_change_password=user.must_change_password,
    )


@router.post("/logout", response_model=schemas.MessageResponse)
def logout(
    credentials: BearerToken,
    current_user: CurrentUser,
    request: Request,
    db: DbSession,
):
    if credentials is not None:
        service.logout_user(db, token=credentials.credentials)
    log_event(
        db,
        event_type="logout",
        user_id=current_user.user_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return schemas.MessageResponse(message="Sesión cerrada.")


@router.get("/me", response_model=schemas.UserPublic)
def me(current_user: CurrentUser):
    return schemas.UserPublic.model_validate(current_user)


@router.post("/forgot-password", response_model=schemas.ForgotPasswordResponse)
def forgot_password(body: schemas.ForgotPasswordRequest, request: Request, db: DbSession):
    key = rate_limit_key("forgot", request, body.email.lower())
    if not rate_limiter.check(key, max_calls=settings.forgot_password_rate_limit_per_minute):
        raise too_many_requests()

    service.request_password_reset(db, email=body.email.lower())
    return schemas.ForgotPasswordResponse(message=FORGOT_PASSWORD_MESSAGE)


@router.post("/change-password", response_model=schemas.MessageResponse)
def change_password(
    body: schemas.ChangePasswordRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    service.change_password(
        db,
        user=current_user,
        current_password=body.current_password,
        new_password=body.new_password,
        confirm_password=body.confirm_password,
    )
    return schemas.MessageResponse(
        message="Contraseña actualizada. Inicie sesión nuevamente."
    )


@router.post("/reset-password", response_model=schemas.MessageResponse)
def reset_password(body: schemas.ResetPasswordRequest, db: DbSession):
    service.reset_password(
        db,
        token=body.token,
        new_password=body.new_password,
        confirm_password=body.confirm_password,
    )
    return schemas.MessageResponse(message="Contraseña actualizada correctamente.")
