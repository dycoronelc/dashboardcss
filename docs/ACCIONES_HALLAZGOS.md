# Acciones realizadas — Hallazgos de seguridad

**Informe origen:** [`docs/Hallazgos.md`](Hallazgos.md) (revisión del 20 de mayo de 2026, Aikido / revisión estática).

**Documentos relacionados:**

| Documento | Contenido |
|-----------|-----------|
| [`RESPUESTA_HALLAZGOS.md`](RESPUESTA_HALLAZGOS.md) | Respuesta técnica por hallazgo (estado y archivos) |
| [`Deploy_Debian.md`](Deploy_Debian.md) | Instalación completa en Debian 12 + PostgreSQL 15 |
| [`06_SEGURIDAD_CUMPLIMIENTO.md`](06_SEGURIDAD_CUMPLIMIENTO.md) | Políticas internas del proyecto |

**Alcance de las correcciones en código:** backend FastAPI, frontend React/Vite, exportaciones CSV, auth y dashboard. **No incluye** hardening de red, WAF, pentest dinámico ni configuración de Redis/SMTP (quedan como tareas de infraestructura).

---

## Resumen de estado

| ID | Severidad | Tema | Estado | Pendiente principal |
|----|-----------|------|--------|---------------------|
| F-01 | Crítico | Defaults fail-open y token de reset en API | **Cumplido** | Verificar `.env` en servidor |
| F-02 | Alto | SQL dinámico (vista Oracle) | **Cumplido** | — |
| F-03 | Alto | `must_change_password` | **Cumplido** | Cambiar contraseña admin tras primer login |
| F-04 | Alto | RBAC/privacidad staff en API | **Cumplido** | Evaluar `ANONYMIZE_STAFF=true` (negocio) |
| F-05 | Medio | Parámetros SQL ETL | **Cumplido** | — |
| F-06 | Medio | Rate limit / X-Forwarded-For | **Parcial** | Redis + `TRUSTED_PROXY_IPS` en prod |
| F-07 | Medio | Tokens en frontend/URL | **Parcial** | Cookies HttpOnly (refactor mayor) |
| F-08 | Medio | CSV injection | **Cumplido** | — |
| F-09 | Bajo | `.format()` en SQL ETL | **Mitigado** | Disciplina en code review |
| F-10 | Bajo | `/health`, auditoría, timing login | **Cumplido** | — |
| F-11 | Bajo | `STAFF_HASH_SALT` / `strict-ssl` | **Parcial** | CA corporativa en `frontend/.npmrc` |
| — | — | Zod (CVE Aikido) | **Cumplido** | Redesplegar build frontend |
| — | — | Contraseñas en tests | **Cumplido** | — |

---

## Detalle por hallazgo

### F-01 — Defaults fail-open y exposición de token de reset (Crítico)

**Riesgo original:** Despliegue sin endurecer variables permitía obtener tokens de reset en respuestas HTTP y mantener Swagger abierto.

**Qué se hizo:**

| Acción | Detalle |
|--------|---------|
| Default `APP_ENV` | `prod` en código; desarrollo local usa `APP_ENV=local` en `.env` no versionado |
| Validación al arranque | `validate_settings()` en `backend/app/core/startup.py` — la API **no arranca** en `dev`/`prod` si `JWT_SECRET`, `STAFF_HASH_SALT` o `SEED_ADMIN_PASSWORD` son débiles o vacíos |
| Token de reset | Eliminado `dev_reset_token` de `forgot-password` y `force-password-reset` |
| Exposición local | `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false` por defecto; en `prod` siempre `false`; solo logs internos en `local` si se activa explícitamente |
| Swagger | Deshabilitado por defecto (`SWAGGER_ENABLED=false`); en `prod` ignorado y siempre off |
| Secretos en código | Sin `change-me` ni contraseñas por defecto inseguras en `config.py` |

**Archivos principales:** `backend/app/core/config.py`, `startup.py`, `auth/router.py`, `auth/schemas.py`, `users/router.py`, `.env.example`

**Pendiente:** Ninguno en código. En **servidor**, confirmar que el `.env` de producción cumple la sección [Configuración obligatoria en Debian](#configuración-obligatoria-en-debian).

---

### F-02 — Inserción dinámica de vista Oracle en SQL (Alto)

**Riesgo original:** `reporting_view` interpolado con `.format()` podía permitir manipular la consulta.

**Qué se hizo:**

- Allowlist en configuración: solo `VWREPORTINGTIME1`, `VWREPORTINGTIME2`, `VWREPORTINGTIME3` (`oracle_reporting_view_safe` en `config.py`).
- ETL usa únicamente el valor validado; no hay input de usuario en el identificador SQL.

**Pendiente:** Ninguno. Mantener `ORACLE_REPORTING_TIME_VIEW` dentro de la lista permitida en `.env`.

---

### F-03 — Obligatoriedad de `must_change_password` (Alto)

**Riesgo original:** El flag existía pero no bloqueaba el uso del dashboard con contraseña temporal.

**Qué se hizo:**

| Acción | Detalle |
|--------|---------|
| Endpoint | `POST /api/v1/auth/change-password` (contraseña actual + nueva) |
| Backend | Dependencia `PasswordChangedUser` — bloquea el resto de la API si `must_change_password=true` (excepto `/me`, logout, change-password) |
| Sesiones | Tras el cambio se revocan sesiones activas; el usuario debe volver a iniciar sesión |
| Frontend | `ChangePasswordPage`, rutas protegidas, redirección desde login y `ProtectedRoute` |

**Pendiente operativo:** Tras el primer despliegue, el admin creado por seed debe **cambiar la contraseña** en el primer acceso (flujo obligatorio en UI).

---

### F-04 — Privacidad y RBAC de staff en backend (Alto)

**Riesgo original:** Viewers podían obtener métricas por radiólogo/técnico vía API aunque la UI ocultara filtros.

**Qué se hizo:**

- `get_filter_options()` devuelve listas `radiologists` / `technologists` **vacías** para rol `viewer`.
- `get_dashboard_filters()` rechaza `radiologist_id` y `technologist_id` si el rol no es `admin` ni `radiologia_manager`.
- Prueba automatizada: `test_viewer_cannot_use_staff_filter`.

**Pendiente (opcional, negocio):** Valorar `ANONYMIZE_STAFF=true` en producción si no se requieren nombres reales fuera de roles autorizados.

---

### F-05 — Parámetros SQL de filtros ETL (Medio)

**Riesgo original:** Placeholders `:excl0`, `:pc0` sin diccionario de parámetros en el ejecutor.

**Qué se hizo:** Verificado y documentado — `StudyExtractor._base_params()` fusiona los diccionarios de `build_modality_filter` y `build_patient_class_filter` con `window_start` / `window_end` antes de `fetch_all()`.

**Pendiente:** Ninguno.

---

### F-06 — Rate limiting y X-Forwarded-For (Medio) — **Parcial**

**Riesgo original:** IP falsificable vía `X-Forwarded-For` y límite en memoria por proceso (evasión entre workers).

**Qué se hizo:**

| Acción | Detalle |
|--------|---------|
| Proxy de confianza | `TRUSTED_PROXY_IPS` (default `127.0.0.1,::1`) — solo entonces se usa `X-Forwarded-For` |
| Claves de límite | `login:{ip}:{hash_email}` y `forgot:{ip}:{hash_email}` |

**Pendiente (infraestructura / código futuro):**

1. Configurar `TRUSTED_PROXY_IPS` con la IP real del reverse proxy (nginx) en producción.
2. Migrar el store de rate limit a **Redis** (o equivalente compartido) si se usan varios workers uvicorn.
3. Añadir TTL/evicción explícita del diccionario en memoria en `rate_limit.py` (mejora menor).

---

### F-07 — Exposición de tokens en frontend (Medio) — **Parcial**

**Riesgo original:** Bearer en `localStorage`, token de reset en path de URL, sin políticas de referrer/CSP.

**Qué se hizo:**

| Acción | Detalle |
|--------|---------|
| Sesión | Bearer en **sessionStorage** (no `localStorage`) |
| Reset password | Ruta `/reset-password` con token en fragmento `#token=...` (no en path) |
| Forgot password | Eliminado enlace con token en respuesta |
| Referrer | `Referrer-Policy: no-referrer` en `frontend/index.html` |

**Pendiente (ideal, refactor mayor):**

- Autenticación con cookies `HttpOnly` + `SameSite` + token anti-CSRF.
- CSP estricta en nginx/backend para el host del frontend.

---

### F-08 — CSV injection (Medio)

**Riesgo original:** Valores que empiezan por `=`, `+`, `-`, `@` ejecutables como fórmula en Excel.

**Qué se hizo:**

- `sanitize_csv_cell()` en `backend/app/exports/csv_utils.py`.
- Prueba: `test_csv_formula_neutralized`.

**Pendiente:** Ninguno.

---

### F-09 — Uso de `.format()` en SQL ETL (Bajo) — **Mitigado**

**Riesgo original:** Patrón frágil para futuras inyecciones si se interpolan valores de usuario.

**Qué se hizo:**

- Vista Oracle acotada por allowlist (F-02).
- Filtros `modality` / `patient_class` solo con parámetros enlazados.
- Política documentada en `06_SEGURIDAD_CUMPLIMIENTO.md`.

**Pendiente:** Disciplina en revisiones de código; no interpolar datos de usuario en SQL.

---

### F-10 — `/health`, auditoría y timing de login (Bajo)

**Riesgo original:** Health verboso, auditoría de export incompleta, timing distinto si el usuario no existe.

**Qué se hizo:**

| Acción | Detalle |
|--------|---------|
| `/health` | En `APP_ENV=prod` solo `{"status": "ok"}` o `"degraded"` |
| Auditoría CSV | `DashboardFilters.audit_payload()` en exportaciones |
| Login | Hash bcrypt dummy cuando el usuario no existe |

**Pendiente:** Ninguno en código.

---

### F-11 — `STAFF_HASH_SALT` y cadena de suministro npm (Bajo) — **Parcial**

**Riesgo original:** Sal predecible y `strict-ssl=false` en instalación de dependencias.

**Qué se hizo:**

- `STAFF_HASH_SALT` obligatorio y validado al arranque en `dev`/`prod`.
- Comentario en `frontend/.npmrc` recomendando `cafile=` con CA corporativa.

**Pendiente:**

1. Obtener certificado CA corporativo.
2. En servidores de build/CI con red inspeccionada, configurar en `frontend/.npmrc`:
   ```ini
   cafile=/ruta/a/corporate-ca.pem
   strict-ssl=true
   ```
3. Eliminar `strict-ssl=false` cuando la CA esté disponible.

---

### Vulnerabilidades Zod (informe Aikido)

**Riesgo original:** Zod 3.x con CVEs reportados; recomendación 4.4.0.

**Qué se hizo:**

- `zod` → `^4.4.0` (lockfile: 4.4.3).
- `@hookform/resolvers` → `^5.4.0` (compatible Zod v4).
- `pnpm run build` y `pnpm audit` sin hallazgos conocidos.

**Pendiente:** Redesplegar artefacto `frontend/dist/` en el servidor (ver [Redespliegue en Debian](#redespliegue-en-debian-tras-correcciones)).

---

### Contraseñas en código de tests (adicional)

**Qué se hizo:**

- Eliminadas contraseñas fijas de producción/tests en código de aplicación.
- `backend/tests/conftest.py` genera secretos en runtime.
- `.env.example` solo placeholders.

**Pendiente:** Ninguno.

---

## Configuración obligatoria en Debian

Antes de arrancar la API en producción, el archivo `/opt/apps/dashboard/.env` debe incluir como mínimo:

```env
APP_ENV=prod

DATABASE_URL=postgresql+psycopg://dashboard_app:<password>@localhost:5432/pacifica_radiologia

JWT_SECRET=<openssl rand -hex 32>
STAFF_HASH_SALT=<openssl rand -hex 16>

SEED_ADMIN_EMAIL=admin@pacificasalud.com
SEED_ADMIN_PASSWORD=<password_fuerte_inicial>
SEED_ADMIN_FULL_NAME=Administrador Radiología

ALLOWED_ORIGINS=https://su-dominio.ejemplo.com

SWAGGER_ENABLED=false
PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false

# IP del nginx (o proxy) que termina TLS — no la IP del cliente final
TRUSTED_PROXY_IPS=127.0.0.1

MIN_GROUP_SIZE=5
ANONYMIZE_STAFF=false
```

Generar secretos en el servidor:

```bash
openssl rand -hex 32   # JWT_SECRET
openssl rand -hex 16   # STAFF_HASH_SALT
```

Permisos:

```bash
chmod 600 /opt/apps/dashboard/.env
chown dashboard:dashboard /opt/apps/dashboard/.env
```

> **Importante:** No cambie `STAFF_HASH_SALT` después de haber cargado personal vía ETL (invalidaría hashes de staff).

---

## Pendientes — Paso a paso

### A. Completar F-06 (rate limit en producción con nginx)

1. Identifique la IP con la que nginx se conecta a uvicorn (casi siempre `127.0.0.1`).
2. Edite `.env`:
   ```env
   TRUSTED_PROXY_IPS=127.0.0.1
   ```
   Si nginx está en otro host, añada su IP: `TRUSTED_PROXY_IPS=10.0.0.5,127.0.0.1`.
3. Reinicie la API: `sudo systemctl restart pacifica-dashboard-api`.
4. **(Opcional, varios workers)** Instale Redis, configure URL en código futuro o use un único worker hasta tener store compartido:
   ```ini
   # En pacifica-dashboard-api.service, temporalmente:
   ExecStart=... uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
   ```

### B. Completar F-11 (strict-ssl en frontend)

1. Solicite a infraestructura el archivo PEM de la CA corporativa.
2. Copie al servidor, por ejemplo: `/opt/apps/dashboard/frontend/corporate-ca.pem`.
3. Edite `frontend/.npmrc`:
   ```ini
   cafile=/opt/apps/dashboard/frontend/corporate-ca.pem
   strict-ssl=true
   ```
   Elimine la línea `strict-ssl=false`.
4. Vuelva a instalar y compilar (sección redespliegue).

### C. Completar F-07 (medida ideal — planificación)

No está implementado en este release. Requiere diseño de:

- Endpoint de login que emita cookie `HttpOnly`.
- CSRF en mutaciones.
- Ajuste de CORS y proxy nginx.

Dejar como mejora de fase posterior; las medidas actuales (sessionStorage + token en hash) reducen el riesgo respecto al informe original.

### D. Verificación funcional post-correcciones

En el servidor o desde estación con acceso:

```bash
# Health minimal en prod
curl -s https://su-dominio/health
# Esperado: {"status":"ok"} o {"status":"degraded"}

# Swagger no debe existir
curl -s -o /dev/null -w "%{http_code}" https://su-dominio/docs
# Esperado: 404

# Login y cambio obligatorio de contraseña (navegador)
# 1. Login con SEED_ADMIN_* 
# 2. Debe redirigir a cambio de contraseña si must_change_password=true
```

Tests automatizados (opcional en servidor de build):

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
pytest tests/ -q

cd /opt/apps/dashboard/frontend
pnpm audit
```

---

## Redespliegue en Debian (tras correcciones)

Guía asumida: aplicación en `/opt/apps/dashboard`, usuario `dashboard`, servicio `pacifica-dashboard-api`, nginx sirviendo `frontend/dist`. Instalación inicial: [`Deploy_Debian.md`](Deploy_Debian.md).

### 1. Respaldar estado actual

```bash
sudo -u postgres pg_dump -Fc pacifica_radiologia > /tmp/pacifica_radiologia_$(date +%Y%m%d).dump
cp /opt/apps/dashboard/.env /tmp/dashboard.env.backup
```

### 2. Actualizar código

```bash
cd /opt/apps/dashboard
sudo -u dashboard git pull
# O: copiar/descomprimir el nuevo paquete sobre la ruta manteniendo .env
```

### 3. Revisar y actualizar `.env`

```bash
sudo -u dashboard nano /opt/apps/dashboard/.env
```

Comprobar variables de la sección [Configuración obligatoria](#configuración-obligatoria-en-debian). Si usa nginx como proxy, configure `TRUSTED_PROXY_IPS`.

### 4. Backend — dependencias y migraciones

```bash
cd /opt/apps/dashboard/backend
sudo -u dashboard .venv/bin/pip install --upgrade pip
sudo -u dashboard .venv/bin/pip install -e ".[dev]"

sudo -u dashboard bash -c 'source .venv/bin/activate && alembic upgrade head'
```

Si Alembic falla por timeout corporativo, use el script SQL documentado en `Deploy_Debian.md` / `INSTALACION_DEBIAN.md`.

**No ejecute** `python -m scripts.seed` en producción si la base ya tiene usuarios (solo en instalación nueva).

### 5. Frontend — Zod 4 y build

```bash
cd /opt/apps/dashboard/frontend

# Si completó F-11, ajuste .npmrc antes de install
sudo -u dashboard pnpm install
sudo -u dashboard pnpm run build
sudo -u dashboard pnpm audit
```

Compruebe que existe `frontend/dist/index.html`.

Variables de build (si aplica):

```bash
# Mismo dominio que nginx — API vía /api
# En frontend/.env: VITE_API_URL= (vacío)
```

### 6. Reiniciar servicios

```bash
sudo systemctl restart pacifica-dashboard-api
sudo systemctl status pacifica-dashboard-api
sudo nginx -t && sudo systemctl reload nginx
```

Logs de la API:

```bash
journalctl -u pacifica-dashboard-api -f
```

### 7. Checklist de verificación

| # | Verificación | Resultado esperado |
|---|--------------|-------------------|
| 1 | `curl -s http://127.0.0.1:8000/health` | `{"status":"ok"}` sin `app_env` ni `database_error` |
| 2 | `https://dominio/` carga la SPA | Login visible |
| 3 | `/docs` | 404 o no accesible |
| 4 | Login admin seed | Redirección a cambio de contraseña si aplica |
| 5 | Usuario `viewer` | Sin listas de staff en filtros; API rechaza `radiologist_id` |
| 6 | Export CSV con valor `=1+1` | Celda saneada (prefijo `'` o equivalente) |
| 7 | `pnpm audit` en frontend | Sin vulnerabilidades críticas conocidas |
| 8 | `pytest tests/ -q` en backend | Tests en verde (opcional) |

### 8. Primera puesta en marcha (solo instalación nueva)

Si la base está vacía:

```bash
cd /opt/apps/dashboard/backend
sudo -u dashboard bash -c 'source .venv/bin/activate && alembic upgrade head'
sudo -u dashboard bash -c 'source .venv/bin/activate && python -m scripts.seed'
```

Alternativa SQL: `scripts/init_schema_postgres15.sql` + `scripts/seed_data_postgres15.sql` vía pgAdmin/psql (ver `INSTALACION_DEBIAN.md`).

Luego: login → cambio obligatorio de contraseña → desactivar o rotar credenciales de seed en documentación interna.

### 9. ETL (si aplica)

Sin cambios específicos de hallazgos; tras redespliegue:

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
python -m app.etl.jobs ping-oracle   # si Oracle configurado
python -m app.etl.jobs nightly       # prueba manual
```

---

## Resumen de archivos modificados (referencia rápida)

| Área | Archivos clave |
|------|----------------|
| Config / arranque | `backend/app/core/config.py`, `startup.py`, `middleware.py` |
| Auth | `backend/app/auth/service.py`, `router.py`, `deps.py` |
| Usuarios | `backend/app/users/service.py`, `router.py` |
| Dashboard / RBAC | `backend/app/dashboard/service.py`, `filters.py` |
| Export CSV | `backend/app/exports/csv_utils.py`, `router.py` |
| ETL | `backend/app/etl/extractors.py`, `queries.py` |
| Tests | `backend/tests/test_security.py`, `conftest.py` |
| Frontend auth | `frontend/src/pages/auth/*`, `ProtectedRoute`, `api/client.ts`, `index.html` |
| Dependencias | `frontend/package.json`, `frontend/pnpm-lock.yaml` |
| Documentación | `docs/RESPUESTA_HALLAZGOS.md`, este documento |

---

## Referencias

- Informe auditoría: [`Hallazgos.md`](Hallazgos.md)
- Respuesta técnica: [`RESPUESTA_HALLAZGOS.md`](RESPUESTA_HALLAZGOS.md)
- Despliegue Debian: [`Deploy_Debian.md`](Deploy_Debian.md)
- PostgreSQL / citext: [`INSTALACION_DEBIAN.md`](INSTALACION_DEBIAN.md)
- CVE Zod: [AIKIDO-2026-10706](https://intel.aikido.dev/cve/AIKIDO-2026-10706), [AIKIDO-2026-10707](https://intel.aikido.dev/cve/AIKIDO-2026-10707)
