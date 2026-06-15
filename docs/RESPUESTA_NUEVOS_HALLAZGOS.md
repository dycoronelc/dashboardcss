# Respuesta — Nuevos hallazgos de seguridad (15/06/2026)

Informe origen: `docs/NuevosHallazgos.pdf`

| ID | Severidad | Tema | Estado |
|----|-----------|------|--------|
| F-04 | Medio | Rate limiting en creación de usuarios | **Cumplido** |
| F-05 | Bajo | Manejo seguro de errores ETL | **Cumplido** |
| F-07 | Bajo | Rutas administrativas en bundle frontend | **Mitigado** |

---

## F-04 — Rate limiting en `POST /api/v1/users`

**Implementado:**

- Límite configurable: `USER_CREATE_RATE_LIMIT_PER_MINUTE=10` (default).
- Clave compuesta: IP del cliente + `user_id` del administrador autenticado.
- Respuesta **HTTP 429** con mensaje genérico.
- Evento de auditoría `user_create_rate_limited` para monitoreo de picos anómalos.

**Archivos:** `backend/app/users/router.py`, `backend/app/core/config.py`, `backend/app/core/deps.py`

**Prueba:** `test_user_create_rate_limit` en `backend/tests/test_nuevos_hallazgos.py`

---

## F-05 — Errores técnicos ETL expuestos al cliente

**Implementado:**

- Mensaje público estándar: *«Ocurrió un error al ejecutar el proceso ETL. Por favor, contacte a soporte.»*
- Detalle técnico (`DPY-6005`, `CONNECTION_ID`, etc.) solo en **logs** (`logger.exception`) y columna `error_message` en BD (uso interno).
- API (`GET /api/v1/etl/runs`, `POST /api/v1/etl/run`) sanitiza respuestas vía `public_etl_error_message()`.
- Frontend (`EtlPage`) muestra el mensaje genérico, no el error crudo.

**Archivos:** `backend/app/etl/public_errors.py`, `pipeline.py`, `schemas.py`, `router.py`, `frontend/src/pages/admin/EtlPage.tsx`

**Pruebas:** `test_public_etl_error_message_hides_technical_details`, `test_etl_run_response_sanitizes_error_message`

---

## F-07 — Rutas administrativas en bundle frontend

**Implementado / mitigado:**

- Módulos admin (`UsuariosPage`, `EtlPage`, `AuditoriaPage`) cargados con **`React.lazy`** + `Suspense` → chunk separado; usuarios `viewer`/`manager` no descargan ese código al entrar al dashboard.
- Sidebar ya ocultaba enlaces admin para no-`admin`.
- `RoleGuard` en rutas `/app/admin/*`.
- Backend: intentos no autorizados registrados en **`access_denied`** (auditoría) al fallar `require_roles`.

**Pendiente (roadmap):** ofuscación adicional o BFF no sustituye la autorización en servidor (ya aplicada).

**Archivos:** `frontend/src/App.tsx`, `backend/app/core/deps.py`

**Prueba:** `test_viewer_cannot_access_etl_runs`

---

## Verificación

```bash
cd backend
pytest tests/test_nuevos_hallazgos.py -q
```

```bash
cd frontend
pnpm run build
```

---

## Referencias

- `docs/RUTAS_ENDPOINTS.md` — inventario de endpoints
- `docs/SEGURIDAD.md` — normativas del proyecto
