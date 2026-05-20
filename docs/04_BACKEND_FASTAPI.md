# 04 — Backend FastAPI

## Objetivo
API segura para autenticación, administración de usuarios, consulta de dashboards agregados y monitoreo ETL.

## Dependencias sugeridas
```toml
fastapi
uvicorn[standard]
sqlalchemy
alembic
psycopg[binary]
oracledb
pydantic-settings
python-jose[cryptography]
passlib[bcrypt]
python-multipart
email-validator
apscheduler
structlog
```

## Estructura
```text
backend/
  app/
    main.py
    core/
      config.py
      database.py
      security.py
      deps.py
      exceptions.py
    auth/
      router.py
      service.py
      schemas.py
    users/
      router.py
      service.py
      schemas.py
    dashboard/
      router.py
      service.py
      schemas.py
      filters.py
    etl/
      router.py
      service.py
      oracle_client.py
      jobs.py
    models/
      auth.py
      analytics.py
  alembic/
  tests/
  pyproject.toml
```

## Seguridad de endpoints
Endpoints públicos:
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/forgot-password`
- `POST /api/v1/auth/reset-password`
- `GET /health`

Todo lo demás requiere usuario autenticado.

## JWT con sesión única
Reglas:
- Duración máxima: 60 minutos.
- Almacenar solo `sha256(token)` en `auth.user_sessions`.
- Un solo token activo por usuario.
- En logout, revocar sesión.
- En login nuevo, revocar sesiones activas previas del usuario.

Flujo:
```text
login -> validar password -> emitir JWT -> sha256(jwt) -> guardar sesión -> devolver token
request -> bearer token -> sha256(token) -> buscar sesión no revocada y no expirada -> autorizar
logout -> revocar sesión actual
```

## Filtros permitidos
Crear allowlist:
```python
ALLOWED_FILTERS = {
    'site_id', 'modality_id', 'patient_class_id', 'study_id',
    'equipment_id', 'radiologist_id', 'technologist_id',
    'date_from', 'date_to', 'status_group'
}
```

No permitir filtros por:
- Paciente.
- Identificación.
- Nombre.
- Expediente.
- Texto libre sobre pacientes.

## Endpoints de dashboard
```text
GET /api/v1/dashboard/summary
GET /api/v1/dashboard/trends/daily
GET /api/v1/dashboard/trends/monthly
GET /api/v1/dashboard/modalities
GET /api/v1/dashboard/sites
GET /api/v1/dashboard/timeliness
GET /api/v1/dashboard/sla-compliance
GET /api/v1/dashboard/productivity/radiologists
GET /api/v1/dashboard/productivity/technologists
GET /api/v1/dashboard/equipment-utilization
GET /api/v1/dashboard/addendums
GET /api/v1/dashboard/filters/options
```

## Ejemplo de respuesta summary
```json
{
  "date_from": "2026-04-01",
  "date_to": "2026-04-30",
  "performed_count": 12450,
  "reported_count": 11890,
  "scheduled_count": 13120,
  "avg_report_tat_hours": 21.4,
  "sla_compliance_pct": 87.3,
  "addendum_rate_pct": 1.8,
  "sites": [
    {"site_name":"Punta Pacífica","performed_count":9000},
    {"site_name":"Costa del Este","performed_count":3450}
  ]
}
```

## Control de umbral mínimo
Para reducir riesgo de reidentificación, aplicar `MIN_GROUP_SIZE`, recomendado 5:
```python
if row.count < settings.MIN_GROUP_SIZE:
    row.value = None
    row.suppressed = True
```

## Administración de usuarios
Endpoints admin:
```text
GET /api/v1/users
POST /api/v1/users
GET /api/v1/users/{user_id}
PATCH /api/v1/users/{user_id}
PATCH /api/v1/users/{user_id}/deactivate
PATCH /api/v1/users/{user_id}/activate
POST /api/v1/users/{user_id}/force-password-reset
```

## Swagger
- Habilitar solo si `APP_ENV=local` o `APP_ENV=dev`.
- En producción: `docs_url=None`, `redoc_url=None`, `openapi_url=None`.
- Si se requiere en dev remoto, restringir IP por middleware.

## CORS
Permitir solo dominios oficiales:
```python
ALLOWED_ORIGINS = [
  'https://dashboard.pacificasalud.com',
  'https://radiologia.pacificasalud.com'
]
```

## Logging
- No loguear tokens.
- No loguear passwords.
- No loguear datos de pacientes.
- Loguear `request_id`, usuario, endpoint, duración, status code.

## Tests mínimos
- Login válido e inválido.
- Un solo token activo por usuario.
- Logout revoca token.
- Endpoint protegido rechaza no autenticado.
- Filtros no permitidos devuelven 400.
- Dashboard nunca retorna campos de paciente.
- Swagger deshabilitado en producción.
