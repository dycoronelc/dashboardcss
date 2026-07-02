from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_REPO_ROOT = _BACKEND_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            _BACKEND_ROOT / ".env",
            _REPO_ROOT / ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["local", "dev", "prod"] = "prod"
    app_name: str = "Informe integral de Imagenología — CSS"

    database_url: str = ""

    jwt_secret: str = ""
    jwt_access_token_expire_minutes: int = 60
    jwt_algorithm: str = "HS256"

    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Swagger deshabilitado por defecto en todos los entornos (auditoría / Git).
    # Solo activar en .env local del desarrollador: SWAGGER_ENABLED=true
    swagger_enabled: bool = False
    swagger_allowed_ips: str = "127.0.0.1,::1,testclient"

    # En prod se fuerza True; en local/dev por defecto False (tests y uvicorn HTTP)
    enforce_https: bool = False

    etl_lookback_days: int = 45
    etl_timezone: str = "America/Panama"
    etl_excluded_modalities: str = "IO,PX"
    etl_batch_size: int = 500
    # Lock y logs del job nocturno (vacío = backend/tmp y backend/logs)
    etl_lock_path: str = ""
    etl_log_dir: str = ""
    # Día semanal para sync-ue (0=lunes … 6=domingo). -1 = cada noche.
    etl_sync_ue_weekday: int = 6
    staff_hash_salt: str = ""
    # Vacío = sin filtrar por tipo de paciente (recomendado hasta validar claves locales)
    etl_patient_class_keys: str = ""

    oracle_host: str = ""
    oracle_port: int = 1521
    oracle_service_name: str = ""
    oracle_user: str = ""
    oracle_password: str = ""

    # Vista de tiempos de informe (varía por instalación RIS)
    oracle_reporting_time_view: str = "VWREPORTINGTIME2"

    min_group_size: int = 5

    @property
    def oracle_reporting_view_safe(self) -> str:
        allowed = {"VWREPORTINGTIME1", "VWREPORTINGTIME2", "VWREPORTINGTIME3"}
        name = self.oracle_reporting_time_view.upper().strip()
        if name not in allowed:
            return "VWREPORTINGTIME2"
        return name
    anonymize_staff: bool = False

    @property
    def excluded_modality_codes(self) -> set[str]:
        return {c.strip().upper() for c in self.etl_excluded_modalities.split(",") if c.strip()}

    @property
    def patient_class_keys(self) -> list[int] | None:
        raw = self.etl_patient_class_keys.strip()
        if not raw:
            return None
        return [int(x.strip()) for x in raw.split(",") if x.strip()]

    @property
    def oracle_dsn(self) -> str:
        return f"{self.oracle_host}:{self.oracle_port}/{self.oracle_service_name}"

    # Sin valores por defecto en código; definir en .env (ver .env.example)
    seed_admin_email: str = ""
    seed_admin_password: str = ""
    seed_admin_full_name: str = "Administrador Radiología"

    password_reset_expire_minutes: int = 60
    password_min_length: int = 10
    login_rate_limit_per_minute: int = 10
    forgot_password_rate_limit_per_minute: int = 5
    user_create_rate_limit_per_minute: int = 10
    # Nunca exponer token de reset en respuestas HTTP (solo logs internos si aplica)
    password_reset_expose_token_in_local: bool = False

    # IPs de proxy inversos confiables (coma-separadas) para honrar X-Forwarded-For
    trusted_proxy_ips: str = "127.0.0.1,::1"

    @property
    def is_production(self) -> bool:
        return self.app_env == "prod"

    @property
    def swagger_allowed_ip_set(self) -> frozenset[str]:
        return frozenset(ip.strip() for ip in self.swagger_allowed_ips.split(",") if ip.strip())

    @property
    def trusted_proxy_ip_set(self) -> frozenset[str]:
        return frozenset(ip.strip() for ip in self.trusted_proxy_ips.split(",") if ip.strip())

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @field_validator("jwt_access_token_expire_minutes")
    @classmethod
    def cap_jwt_expiry(cls, value: int) -> int:
        return min(value, 60)

    @model_validator(mode="after")
    def production_hardening(self) -> Self:
        if self.app_env == "prod":
            object.__setattr__(self, "password_reset_expose_token_in_local", False)
            object.__setattr__(self, "enforce_https", True)
            object.__setattr__(self, "swagger_enabled", False)
        if self.app_env == "local":
            object.__setattr__(self, "enforce_https", False)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
