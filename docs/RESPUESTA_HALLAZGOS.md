# Respuesta a hallazgos de seguridad (informe formal)

Documento de cierre alineado con **`docs/Hallazgos.md`** (revisión del 20 de mayo de 2026).

**Alcance de esta respuesta:** cambios en código y configuración del repositorio. No sustituye prueba de intrusión ni hardening de infraestructura (TLS, firewall, Redis, SMTP).

---

## Resumen ejecutivo

| ID | Severidad | Tema | Estado |
|----|-----------|------|--------|
| F-01 | Crítico | Defaults fail-open y token de reset en API | **Cumplido** |
| F-02 | Alto | SQL dinámico con nombre de vista Oracle | **Cumplido** (allowlist) |
| F-03 | Alto | `must_change_password` no aplicado | **Cumplido** |
| F-04 | Alto | RBAC/privacidad de staff solo en UI | **Cumplido** |
| F-05 | Medio | Parámetros SQL ETL no combinados | **Cumplido** (ya en extractors) |
| F-06 | Medio | Rate limit / X-Forwarded-For | **Parcial** |
| F-07 | Medio | Tokens en URL y localStorage | **Parcial** |
| F-08 | Medio | CSV injection | **Cumplido** |
| F-09 | Bajo | `.format()` en SQL ETL | **Mitigado** (allowlist + documentación) |
| F-10 | Bajo | `/health`, auditoría de filtros, timing login | **Cumplido** |
| F-11 | Bajo | `STAFF_HASH_SALT` y `strict-ssl` | **Parcial** |
| — | — | Vulnerabilidades Zod (Aikido) | **Cumplido** |
| — | — | Contraseñas en código de tests | **Cumplido** |

---

## F-01 — Defaults fail-open y exposición de token de reset

**Estado: Cumplido**

**Acciones:**

- `APP_ENV` por defecto en código: `prod` (desarrollo local debe fijar `APP_ENV=local` en `.env` no versionado).
- `JWT_SECRET`, `STAFF_HASH_SALT` y `SEED_ADMIN_*` sin valores por defecto inseguros en código.
- `validate_settings()` en arranque (`app/core/startup.py`) — falla en `dev`/`prod` si secretos son débiles o vacíos.
- Eliminado `dev_reset_token` de respuestas HTTP (`forgot-password`, `force-password-reset`).
- Token de reset solo se registra en **logs** internos si `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=true` y `APP_ENV=local`.
- `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false` por defecto; forzado `false` en `prod`.
- Swagger deshabilitado por defecto (`SWAGGER_ENABLED=false`); opt-in solo en `.env` local.

**Archivos:** `config.py`, `startup.py`, `auth/router.py`, `auth/schemas.py`, `users/router.py`, `.env.example`

---

## F-02 — Inserción dinámica de vista Oracle en SQL

**Estado: Cumplido**

**Acciones:**

- `oracle_reporting_view_safe` en `config.py` restringe a `VWREPORTINGTIME1|2|3`.
- ETL usa solo ese valor validado; no hay input de usuario en el identificador.

**Archivos:** `app/core/config.py`, `app/etl/extractors.py`, `app/etl/queries.py`

---

## F-03 — Obligatoriedad de `must_change_password`

**Estado: Cumplido**

**Acciones:**

- Nuevo `POST /api/v1/auth/change-password` (contraseña actual + nueva).
- Dependencia `PasswordChangedUser` bloquea el resto de la API si `must_change_password=true`.
- Tras cambio: revocación de sesiones; el usuario debe volver a iniciar sesión.
- Frontend: `ChangePasswordPage`, `ChangePasswordRoute`, redirección desde login y `ProtectedRoute`.

**Archivos:** `auth/service.py`, `auth/router.py`, `deps.py`, `frontend/src/pages/auth/ChangePasswordPage.tsx`, etc.

---

## F-04 — Privacidad y RBAC de staff en backend

**Estado: Cumplido**

**Acciones:**

- `get_filter_options()` devuelve listas de radiólogos/técnicos **vacías** para rol `viewer`.
- `get_dashboard_filters()` rechaza `radiologist_id` / `technologist_id` si el rol no es `admin` ni `radiologia_manager`.
- Supresión por `min_group_size` ya existía en productividad; política documentada en `06_SEGURIDAD`.

**Prueba:** `test_viewer_cannot_use_staff_filter`

**Archivos:** `dashboard/service.py`, `dashboard/filters.py`, `deps.py`

---

## F-05 — Parámetros SQL de filtros ETL

**Estado: Cumplido**

**Evidencia:** `StudyExtractor._base_params()` ya fusiona los diccionarios de `build_modality_filter` y `build_patient_class_filter` con `window_start` / `window_end` antes de `fetch_all()`. Las funciones `build_*_sql` descartan el dict en el retorno de la plantilla, pero el ejecutor ETL sí pasa todos los parámetros.

---

## F-06 — Rate limiting y X-Forwarded-For

**Estado: Parcial**

**Acciones realizadas:**

- `TRUSTED_PROXY_IPS`: solo se usa `X-Forwarded-For` si `request.client.host` está en la allowlist.
- Claves de rate limit: `login:{ip}:{hash_email}` y `forgot:{ip}:{hash_email}`.

**Pendiente (infraestructura):**

- Store compartido (Redis) para múltiples workers.
- TTL/evicción explícita del diccionario en memoria (mejora futura en `rate_limit.py`).

---

## F-07 — Exposición de tokens en frontend

**Estado: Parcial**

**Acciones realizadas:**

- Bearer en **sessionStorage** (no localStorage).
- Reset de contraseña: ruta `/reset-password` con token en **fragmento** `#token=...` (no en path).
- Eliminado enlace con token en `ForgotPasswordPage`.
- `Referrer-Policy: no-referrer` en `index.html`.

**Pendiente (ideal):**

- Cookies `HttpOnly` + `SameSite` + anti-CSRF (refactor mayor de auth).

---

## F-08 — CSV injection

**Estado: Cumplido**

**Acciones:**

- `sanitize_csv_cell()` en `exports/csv_utils.py` antepone `'` a celdas que empiezan por `=`, `+`, `-`, `@`, etc.
- **Prueba:** `test_csv_formula_neutralized`

---

## F-09 — Uso de `.format()` en SQL ETL

**Estado: Mitigado**

- Vista Oracle acotada por allowlist (F-02).
- Fragmentos `modality_filter` / `patient_class_filter` generados solo en código con parámetros enlazados.
- Recomendación de code review documentada en `06_SEGURIDAD_CUMPLIMIENTO.md`.

---

## F-10 — `/health`, auditoría y timing de login

**Estado: Cumplido**

**Acciones:**

- En `APP_ENV=prod`, `GET /health` devuelve solo `{"status": "ok|degraded"}`.
- `DashboardFilters.audit_payload()` usado en auditoría de exportaciones CSV.
- Verificación bcrypt con hash dummy cuando el usuario no existe (mitiga enumeración por tiempo).

---

## F-11 — `STAFF_HASH_SALT` y `strict-ssl`

**Estado: Parcial**

**Acciones:**

- `STAFF_HASH_SALT` obligatorio (validación en arranque en `dev`/`prod`).
- Comentario en `frontend/.npmrc` indicando usar `cafile` corporativo en CI en lugar de desactivar TLS.

**Pendiente:**

- Distribuir CA corporativa y quitar `strict-ssl=false` en entornos controlados.

---

## Vulnerabilidades Zod (informe Aikido)

**Estado: Cumplido**

- `zod` actualizado a **^4.4.0** (resuelto **4.4.3** en lockfile).
- `@hookform/resolvers` actualizado a **^5.4.0** (compatible con Zod v4).
- Esquemas de auth (`LoginPage`, `ForgotPasswordPage`, `ResetPasswordPage`, `ChangePasswordPage`) sin cambios de API; `pnpm run build` OK.
- `pnpm audit`: sin vulnerabilidades conocidas (may 2026).

**Despliegue:** en el servidor de frontend, `pnpm install`, `pnpm run build` y publicar `frontend/dist/`.

---

## Contraseñas en código de tests (hallazgo adicional)

**Estado: Cumplido**

- Eliminado `ViewerTest1!` y defaults `ChangeMe!2026` en código de aplicación.
- Tests generan secretos en runtime (`conftest.py`).
- `.env.example` solo muestra placeholders; el `.env` real no se versiona.

---

## Verificación

```bash
cd backend
pytest tests/ -q
# 30 passed (mar 2026)
```

```powershell
.\scripts\security-audit.ps1
```

```bash
cd frontend
pnpm install
pnpm run build
pnpm audit
```

---

## Configuración mínima para despliegue seguro

```env
APP_ENV=prod
JWT_SECRET=<openssl rand -hex 32>
STAFF_HASH_SALT=<openssl rand -hex 16>
SEED_ADMIN_EMAIL=...
SEED_ADMIN_PASSWORD=...
ALLOWED_ORIGINS=https://su-dominio
SWAGGER_ENABLED=false
PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false
TRUSTED_PROXY_IPS=<ip-del-proxy-inverso>
```

---

## Referencias

- Normativas reutilizables (Cursor / todos los proyectos): `docs/SEGURIDAD.md`
- Plan de acciones, pendientes y redespliegue Debian: `docs/ACCIONES_HALLAZGOS.md`
- Informe origen: `docs/Hallazgos.md`
- Política interna: `docs/06_SEGURIDAD_CUMPLIMIENTO.md`
- Despliegue: `docs/Deploy_Debian.md`
