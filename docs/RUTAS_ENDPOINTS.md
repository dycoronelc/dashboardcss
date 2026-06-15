# Rutas y endpoints — Dashboard Radiología Pacífica Salud

Inventario de **API REST** (FastAPI) y **rutas del frontend** (React SPA).  
Base URL de la API en producción (con nginx): `https://<dominio>/api/v1/...`

**Roles del sistema**

| Rol | Descripción |
|-----|-------------|
| `admin` | Administración completa (usuarios, ETL, auditoría) |
| `radiologia_manager` | Dashboards, exportaciones CSV, sin administración |
| `viewer` | Dashboards de solo lectura; sin filtros de staff ni exportaciones |

**Leyenda — columna Auth**

| Valor | Significado |
|-------|-------------|
| Público | Sin `Authorization` (acceso anónimo) |
| JWT | Requiere `Authorization: Bearer <token>` |

**Leyenda — columna Permiso**

| Valor | Significado |
|-------|-------------|
| — | Sin restricción de rol (solo aplica a rutas públicas) |
| `cualquier rol` | Cualquier usuario autenticado (`admin`, `radiologia_manager`, `viewer`) |
| `admin` | Solo rol administrador |
| `admin`, `radiologia_manager` | Administrador o jefe de radiología |
| `admin`, `radiologia_manager`, `viewer` | Cualquiera de los tres roles (con RBAC adicional en filtros staff para `viewer`) |

---

## Tabla resumen — API

| Módulo | Método | Ruta | Auth | Permiso |
|--------|--------|------|------|---------|
| Sistema | GET | `/health` | Público | — |
| Auth | POST | `/api/v1/auth/login` | Público | — |
| Auth | POST | `/api/v1/auth/forgot-password` | Público | — |
| Auth | POST | `/api/v1/auth/reset-password` | Público | — |
| Auth | POST | `/api/v1/auth/logout` | JWT | cualquier rol |
| Auth | GET | `/api/v1/auth/me` | JWT | cualquier rol |
| Auth | POST | `/api/v1/auth/change-password` | JWT | cualquier rol |
| Usuarios | GET | `/api/v1/users` | JWT | admin |
| Usuarios | POST | `/api/v1/users` | JWT | admin |
| Usuarios | GET | `/api/v1/users/{user_id}` | JWT | admin |
| Usuarios | PATCH | `/api/v1/users/{user_id}` | JWT | admin |
| Usuarios | PATCH | `/api/v1/users/{user_id}/deactivate` | JWT | admin |
| Usuarios | PATCH | `/api/v1/users/{user_id}/activate` | JWT | admin |
| Usuarios | POST | `/api/v1/users/{user_id}/force-password-reset` | JWT | admin |
| Dashboard | GET | `/api/v1/dashboard/filters/options` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/summary` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/trends/daily` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/trends/monthly` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/modalities` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/sites` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/timeliness` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/sla-compliance` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/productivity/radiologists` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/productivity/technologists` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/equipment-utilization` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/api/v1/dashboard/addendums` | JWT | admin, radiologia_manager, viewer |
| Exportaciones | GET | `/api/v1/exports/summary.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/trends-daily.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/trends-monthly.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/modalities.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/sites.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/timeliness.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/sla-compliance.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/productivity-radiologists.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/productivity-technologists.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/equipment-utilization.csv` | JWT | admin, radiologia_manager |
| Exportaciones | GET | `/api/v1/exports/addendums.csv` | JWT | admin, radiologia_manager |
| ETL | GET | `/api/v1/etl/runs` | JWT | admin |
| ETL | GET | `/api/v1/etl/runs/{run_id}` | JWT | admin |
| ETL | POST | `/api/v1/etl/run` | JWT | admin |
| Auditoría | GET | `/api/v1/audit/events` | JWT | admin |
| OpenAPI | GET | `/docs` | Público | IP allowlist (solo dev) |
| OpenAPI | GET | `/redoc` | Público | IP allowlist (solo dev) |
| OpenAPI | GET | `/openapi.json` | Público | IP allowlist (solo dev) |

> Rutas JWT con rol distinto de «cualquier rol» exigen además `must_change_password=false` (excepto `/auth/me`, `/auth/logout`, `/auth/change-password`).

---

## Tabla resumen — Frontend (SPA)

| Módulo | Método | Ruta | Auth | Permiso |
|--------|--------|------|------|---------|
| Auth | GET | `/login` | Público | — |
| Auth | GET | `/forgot-password` | Público | — |
| Auth | GET | `/reset-password` | Público | — |
| Auth | GET | `/change-password` | JWT | cualquier rol |
| Dashboard | GET | `/app/dashboard/ejecutivo` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/app/dashboard/operativo` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/app/dashboard/tiempos` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/app/dashboard/productividad` | JWT | admin, radiologia_manager, viewer |
| Dashboard | GET | `/app/dashboard/utilizacion` | JWT | admin, radiologia_manager, viewer |
| Admin | GET | `/app/admin/usuarios` | JWT | admin |
| Admin | GET | `/app/admin/etl` | JWT | admin |
| Admin | GET | `/app/admin/auditoria` | JWT | admin |
| Navegación | GET | `/` | Público | — |
| Navegación | GET | `/app` | JWT | admin, radiologia_manager, viewer |

---

## Detalle por módulo

Las secciones siguientes amplían notas técnicas (rate limit, RBAC de filtros, parámetros, etc.).

**Leyenda detallada (secciones inferiores)**

| Valor | Significado |
|-------|-------------|
| No | Endpoint público (sin `Authorization`) |
| Sí | Requiere `Authorization: Bearer <JWT>` |
| Sí* | Requiere JWT aunque `must_change_password=true` (solo auth/recuperación) |

---

## 1. API — Sistema

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Sistema | GET | `/health` | No | Público |

> En `APP_ENV=prod` la respuesta es mínima (`{"status":"ok"}`). No requiere HTTPS en middleware (exento).

---

## 2. API — Autenticación (`/api/v1/auth`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Autenticación | POST | `/api/v1/auth/login` | No | Público (rate limit) |
| Autenticación | POST | `/api/v1/auth/forgot-password` | No | Público (rate limit) |
| Autenticación | POST | `/api/v1/auth/reset-password` | No | Público (token de reset en body) |
| Autenticación | POST | `/api/v1/auth/logout` | Sí* | Cualquier usuario autenticado |
| Autenticación | GET | `/api/v1/auth/me` | Sí* | Cualquier usuario autenticado |
| Autenticación | POST | `/api/v1/auth/change-password` | Sí* | Cualquier usuario autenticado (típico: `must_change_password=true`) |

---

## 3. API — Usuarios (`/api/v1/users`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Usuarios | GET | `/api/v1/users` | Sí | `admin` |
| Usuarios | POST | `/api/v1/users` | Sí | `admin` |
| Usuarios | GET | `/api/v1/users/{user_id}` | Sí | `admin` |
| Usuarios | PATCH | `/api/v1/users/{user_id}` | Sí | `admin` |
| Usuarios | PATCH | `/api/v1/users/{user_id}/deactivate` | Sí | `admin` |
| Usuarios | PATCH | `/api/v1/users/{user_id}/activate` | Sí | `admin` |
| Usuarios | POST | `/api/v1/users/{user_id}/force-password-reset` | Sí | `admin` |

> Requiere contraseña ya cambiada (`must_change_password=false`).

---

## 4. API — Dashboard analítico (`/api/v1/dashboard`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Dashboard | GET | `/api/v1/dashboard/filters/options` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/summary` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/trends/daily` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/trends/monthly` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/modalities` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/sites` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/timeliness` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/sla-compliance` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/productivity/radiologists` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/productivity/technologists` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/equipment-utilization` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard | GET | `/api/v1/dashboard/addendums` | Sí | `admin`, `radiologia_manager`, `viewer` |

> Requiere `must_change_password=false`.  
> **RBAC adicional:** `viewer` no puede usar filtros `radiologist_id` / `technologist_id`; las listas de staff en `/filters/options` le llegan vacías.

---

## 5. API — Exportaciones CSV (`/api/v1/exports`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Exportaciones | GET | `/api/v1/exports/summary.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/trends-daily.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/trends-monthly.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/modalities.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/sites.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/timeliness.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/sla-compliance.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/productivity-radiologists.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/productivity-technologists.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/equipment-utilization.csv` | Sí | `admin`, `radiologia_manager` |
| Exportaciones | GET | `/api/v1/exports/addendums.csv` | Sí | `admin`, `radiologia_manager` |

> Patrón genérico: `GET /api/v1/exports/{report}.csv` donde `{report}` es uno de los nombres anteriores (sin `.csv` duplicado).  
> Requiere `must_change_password=false`. `viewer` recibe **403**.

---

## 6. API — ETL (`/api/v1/etl`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| ETL | GET | `/api/v1/etl/runs` | Sí | `admin` |
| ETL | GET | `/api/v1/etl/runs/{run_id}` | Sí | `admin` |
| ETL | POST | `/api/v1/etl/run` | Sí | `admin` |

> Requiere `must_change_password=false`.

---

## 7. API — Auditoría (`/api/v1/audit`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Auditoría | GET | `/api/v1/audit/events` | Sí | `admin` |

> Requiere `must_change_password=false`. Parámetros opcionales: `limit`, `offset`, `event_type`.

---

## 8. API — Documentación OpenAPI (solo si `SWAGGER_ENABLED=true`)

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| OpenAPI | GET | `/docs` | No* | Restringido por IP (`SWAGGER_ALLOWED_IPS`) |
| OpenAPI | GET | `/redoc` | No* | Restringido por IP |
| OpenAPI | GET | `/openapi.json` | No* | Restringido por IP |

> **Prohibido en producción** (`APP_ENV=prod` fuerza Swagger deshabilitado).

---

## 9. Frontend — Rutas SPA (React)

Rutas servidas por nginx desde `frontend/dist/`. El método HTTP visible al usuario es siempre **GET** (navegación); la autorización es **en cliente + API**.

| Módulo | Método | Ruta | Auth | Permiso de usuario |
|--------|--------|------|------|-------------------|
| Auth (UI) | GET | `/login` | No | Público |
| Auth (UI) | GET | `/forgot-password` | No | Público |
| Auth (UI) | GET | `/reset-password` | No | Público (token en fragmento `#token=...`) |
| Auth (UI) | GET | `/change-password` | Sí* | Autenticado con `must_change_password=true` |
| Dashboard (UI) | GET | `/app/dashboard/ejecutivo` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard (UI) | GET | `/app/dashboard/operativo` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard (UI) | GET | `/app/dashboard/tiempos` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard (UI) | GET | `/app/dashboard/productividad` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Dashboard (UI) | GET | `/app/dashboard/utilizacion` | Sí | `admin`, `radiologia_manager`, `viewer` |
| Admin (UI) | GET | `/app/admin/usuarios` | Sí | `admin` |
| Admin (UI) | GET | `/app/admin/etl` | Sí | `admin` |
| Admin (UI) | GET | `/app/admin/auditoria` | Sí | `admin` |
| Navegación | GET | `/` | — | Redirige a `/app/dashboard/ejecutivo` |
| Navegación | GET | `/app` | Sí | Redirige a `/app/dashboard/ejecutivo` |

> Rutas bajo `/app/*` exigen sesión JWT válida y `must_change_password=false` (salvo `/change-password`).  
> `/app/admin/*` aplica además `RoleGuard` solo para `admin`.

---

## Resumen por permiso (API)

| Permiso | Cantidad de endpoints |
|---------|----------------------|
| Público | 4 (+ `/health`, + 3 auth públicos) |
| Cualquier autenticado (auth*) | 3 |
| `admin`, `radiologia_manager`, `viewer` | 12 (dashboard) |
| `admin`, `radiologia_manager` | 11 (export CSV) |
| `admin` | 10 (usuarios + ETL + auditoría) |

**Total endpoints API documentados:** 43 (incl. 11 variantes CSV, 3 OpenAPI opcionales, 1 health).

---

## Referencias en código

| Área | Archivo |
|------|---------|
| Auth | `backend/app/auth/router.py` |
| Usuarios | `backend/app/users/router.py` |
| Dashboard | `backend/app/dashboard/router.py` |
| Exportaciones | `backend/app/exports/router.py` |
| ETL | `backend/app/etl/router.py` |
| Auditoría | `backend/app/audit/router.py` |
| Health | `backend/app/main.py` |
| Middleware auth | `backend/app/core/middleware.py` |
| Dependencias RBAC | `backend/app/core/deps.py` |
| Rutas SPA | `frontend/src/App.tsx` |

*Generado a partir del código fuente del repositorio.*
