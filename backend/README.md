# Backend — Dashboard Radiología

## Comandos habituales

```powershell
# Activar entorno
.\.venv\Scripts\Activate.ps1

# Migraciones
alembic upgrade head
alembic revision --autogenerate -m "descripcion"   # fases posteriores

# Seed (sedes ya en migración; admin y SLA aquí)
python -m scripts.seed

# Servidor de desarrollo
uvicorn app.main:app --reload --port 8000

# Pruebas (Fase 2)
pytest tests/ -v
```

## API Fase 2 — Autenticación

| Método | Ruta | Acceso |
|--------|------|--------|
| POST | `/api/v1/auth/login` | Público |
| POST | `/api/v1/auth/logout` | Bearer token |
| GET | `/api/v1/auth/me` | Autenticado |
| POST | `/api/v1/auth/forgot-password` | Público |
| POST | `/api/v1/auth/reset-password` | Público |
| GET | `/api/v1/users` | Solo `admin` |
| POST | `/api/v1/users` | Solo `admin` |
| GET/PATCH | `/api/v1/users/{id}` | Solo `admin` |
| PATCH | `/api/v1/users/{id}/activate` \| `deactivate` | Solo `admin` |
| POST | `/api/v1/users/{id}/force-password-reset` | Solo `admin` |

En Swagger: **Authorize** → `Bearer <token>` tras hacer login.

En `APP_ENV=local`, `forgot-password` y `force-password-reset` devuelven `dev_reset_token` para pruebas sin correo.

## API Dashboard (Fase 4)

Todos requieren `Authorization: Bearer <token>`.

| GET | Descripción |
|-----|-------------|
| `/api/v1/dashboard/filters/options` | Catálogos de filtros + última corrida ETL |
| `/api/v1/dashboard/summary` | KPIs ejecutivos |
| `/api/v1/dashboard/trends/daily` | Serie diaria |
| `/api/v1/dashboard/trends/monthly` | Serie mensual |
| `/api/v1/dashboard/modalities` | Por modalidad |
| `/api/v1/dashboard/sites` | Por sede |
| `/api/v1/dashboard/timeliness` | Tiempos y percentiles |
| `/api/v1/dashboard/sla-compliance` | Cumplimiento SLA |
| `/api/v1/dashboard/productivity/radiologists` | Ranking radiólogos |
| `/api/v1/dashboard/productivity/technologists` | Ranking técnicos |
| `/api/v1/dashboard/equipment-utilization` | Por equipo |
| `/api/v1/dashboard/addendums` | Adendas |

Filtros permitidos (query): `date_from`, `date_to`, `site_id`, `modality_id`, `patient_class_id`, `study_id`, `equipment_id`, `radiologist_id`, `technologist_id`, `status_group`.

## ETL Fase 3 — Oracle → PostgreSQL

```powershell
# Probar conexión Oracle
python -m app.etl.jobs ping-oracle

# Carga nocturna (ventana = ETL_LOOKBACK_DAYS del .env)
python -m app.etl.jobs nightly

# Ventana personalizada
python -m app.etl.jobs nightly --days 7
```

Variables relevantes en `.env`:
- `ORACLE_*` — conexión RIS
- `ORACLE_REPORTING_TIME_VIEW` — vista de tiempos (`VWREPORTINGTIME2` en este hospital)
- `ETL_LOOKBACK_DAYS`, `ETL_EXCLUDED_MODALITIES`
- `ETL_PATIENT_CLASS_KEYS` — vacío = todos los tipos de paciente
- `STAFF_HASH_SALT`, `ANONYMIZE_STAFF`

### `STAFF_HASH_SALT`

Sal secreta para hashear `person_key` de Oracle antes de guardarlo en `dim_staff` (SHA-256 de `salt + person_key`). **No es una contraseña de usuario.**

Generar una vez (PowerShell):

```powershell
[Convert]::ToHexString((1..32 | ForEach-Object { Get-Random -Max 256 }))
```

O con Python: `python -c "import secrets; print(secrets.token_hex(32))"`

Reglas:
- Mínimo 32 caracteres aleatorios; distinta de `JWT_SECRET`.
- Misma en todos los servidores que ejecuten el ETL en el mismo entorno.
- **No cambiarla** después de cargar radiólogos/técnicos (generaría hashes nuevos y duplicaría filas).
- Dev y producción deben usar valores distintos.
- Dejar vacío solo en desarrollo local descartable; en producción es obligatoria.

API admin (requiere login):
- `GET /api/v1/etl/runs`
- `POST /api/v1/etl/run?lookback_days=45`
```
