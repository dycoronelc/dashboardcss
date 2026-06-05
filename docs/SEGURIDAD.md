# Normativas de seguridad — Guía para proyectos con Cursor

Documento **reutilizable** para cualquier repositorio. Combina buenas prácticas internas (`tipsSeguridad.txt`, `06_SEGURIDAD_CUMPLIMIENTO.md`), hallazgos de auditoría (`Hallazgos.md`) y remedaciones aplicadas en el **Dashboard de Radiología — Pacífica Salud**.

**Cómo usarlo con Cursor**

1. Copie este archivo a `docs/SEGURIDAD.md` (o la raíz) de cada proyecto.
2. Opcional: en `.cursor/rules/`, cree una regla que diga *«Sigue siempre docs/SEGURIDAD.md en cambios de auth, API, .env y despliegue»*.
3. En revisiones de PR o antes de producción, ejecute el [checklist pre-producción](#14-checklist-pre-producción).
4. Adapte las secciones marcadas como **(dominio salud)** si el proyecto no maneja datos clínicos.

**Documentos relacionados en este repo**

| Archivo | Uso |
|---------|-----|
| `Hallazgos.md` | Informe de auditoría (evidencia) |
| `06_SEGURIDAD_CUMPLIMIENTO.md` | Políticas específicas del dashboard |
| `ACCIONES_HALLAZGOS.md` | Qué se implementó y redespliegue |
| `RESPUESTA_HALLAZGOS.md` | Cierre por hallazgo |

---

## 1. Principios

| Principio | Descripción |
|-----------|-------------|
| **Fail-closed** | Por defecto producción (`APP_ENV=prod`), secretos vacíos, Swagger off. El servicio **no arranca** si la configuración es insegura. |
| **No confiar en el frontend** | Toda autorización y filtrado sensible se aplica en **backend**. Ocultar un botón en la UI no es seguridad. |
| **Secretos fuera del código** | Nada de `change-me`, contraseñas de prueba ni tokens en Git. Solo `.env` / gestor de secretos, en `.gitignore`. |
| **Mínimo privilegio** | Usuario de BD, roles RBAC, CORS y Swagger acotados al mínimo necesario. |
| **Defensa en profundidad** | Rate limit + HTTPS + headers + validación de entrada + auditoría, no una sola capa. |

---

## 2. Normas obligatorias (resumen)

Aplicable a **cualquier** API + SPA (FastAPI/React u stack equivalente).

| # | Norma |
|---|--------|
| 1 | Todos los endpoints, salvo login/registro/health público acotado, exigen **usuario autenticado** (guards/dependencies). |
| 2 | **JWT** (o sesión): duración máxima **60 minutos**; en BD solo **hash SHA-256** del token, nunca el token en claro. |
| 3 | **Una sesión activa por usuario**; **logout** revoca/elimina la sesión en servidor. |
| 4 | **Swagger/OpenAPI** deshabilitado por defecto; solo opt-in en `.env` local no versionado, con **restricción por IP**. **Prohibido en producción.** |
| 5 | Producción **siempre HTTPS** (redirect o proxy TLS + `ENFORCE_HTTPS` / HSTS). |
| 6 | Filtros, orden y columnas: solo valores de una **allowlist** definida en código. |
| 7 | Frontend: **rutas protegidas**; no acceder al dashboard sin autenticación válida. |
| 8 | Gestor de paquetes: preferir **pnpm** (o equivalente con lockfile); **auditar** dependencias en CI y antes de release (`pnpm audit`, `pip-audit`). |
| 9 | No devolver **tokens de reset** ni secretos en respuestas HTTP públicas. |
| 10 | Validar configuración al **arranque** en `dev`/`prod` (secretos, URLs, flags peligrosos). |

---

## 3. Autenticación y contraseñas

### 3.1 Almacenamiento de contraseñas

- Usar **bcrypt** o **argon2** (cost factor adecuado).
- Política mínima recomendada: **10+ caracteres**, mayúscula, minúscula, número y símbolo.
- No registrar contraseñas en logs ni auditoría.

### 3.2 JWT y sesiones

```text
Emisión JWT → Guardar SHA-256(token) en user_sessions
           → expires_at ≤ now + 60 min
           → Una fila activa por user_id (índice único / revocar anteriores)
Logout     → revoked_at = now (o DELETE)
```

- No almacenar el JWT completo en base de datos.
- No enviar el JWT en query string ni en path de URL.

### 3.3 Contraseña temporal / primer acceso

- Campo `must_change_password` (o equivalente) debe **bloquear** el resto de la API hasta cambio exitoso.
- Endpoints permitidos con flag activo: típicamente `GET /me`, `POST /logout`, `POST /change-password`.
- Tras cambio: limpiar flag, **revocar todas las sesiones**, obligar nuevo login.
- Frontend: redirigir a pantalla de cambio obligatorio (no solo ocultar menú).

### 3.4 Recuperación de contraseña

- Token de un solo uso, expiración corta (ej. 60 min), almacenado hasheado.
- **Nunca** incluir el token en JSON de `forgot-password` hacia el cliente.
- En local, si se necesita depuración: solo **logs** internos y flag explícito `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=true`; en **prod** forzar `false`.
- Enlace de reset: preferir **fragmento** `#token=...` frente a `/reset/:token` (evita logs de servidor y Referer).

### 3.5 Enumeración de usuarios

- Misma respuesta genérica en login/forgot-password (éxito aparente).
- En login, ejecutar **bcrypt dummy** cuando el usuario no existe (mitigar timing attacks).

### 3.6 Rate limiting

- Límites en **login** y **forgot-password**.
- Clave compuesta: `acción:{ip}:{hash_email}` (no solo IP).
- `X-Forwarded-For` solo si `request.client.host` está en **allowlist de proxies** (`TRUSTED_PROXY_IPS`).
- Producción con varios workers: store compartido (**Redis**), no solo memoria del proceso.

---

## 4. Autorización (RBAC)

- Definir roles explícitos (ej. `admin`, `manager`, `viewer`).
- Comprobar rol en **cada** endpoint sensible, no solo en el router padre si hay rutas anidadas.
- Los filtros que revelan datos por persona/equipo deben validarse en backend aunque la UI los oculte.

**Patrón aplicado (hallazgo F-04):**

- Listas de staff en `filter-options` **vacías** para roles sin permiso.
- Rechazar query params `staff_id` / `radiologist_id` con **403** si el rol no autoriza.
- `min_group_size` en agregaciones sensibles (no solo en un endpoint).

---

## 5. API HTTP

### 5.1 Endpoints públicos

Limitar explícitamente:

- `POST /auth/login`, `POST /auth/forgot-password`, `POST /auth/reset-password` (según diseño).
- `GET /health` — en producción respuesta **mínima** (`{"status":"ok"}`), sin `app_env`, cadenas de conexión ni stack traces.

### 5.2 CORS

- `ALLOWED_ORIGINS` = URL **exacta** del frontend (esquema + host + puerto).
- Sin wildcard `*` en producción con credenciales.

### 5.3 Headers de seguridad

Aplicar en reverse proxy o middleware:

| Header | Valor típico |
|--------|----------------|
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` o `SAMEORIGIN` |
| `Referrer-Policy` | `no-referrer` o `strict-origin-when-cross-origin` |
| `Content-Security-Policy` | Ajustar por app (objetivo en roadmap) |

### 5.4 Validación de entrada

- Esquemas estrictos (Pydantic, Zod) en body y query.
- Rechazar campos extra (`extra = forbid` donde aplique).

### 5.5 Documentación OpenAPI

```env
# Solo .env local del desarrollador (gitignored)
SWAGGER_ENABLED=true
SWAGGER_ALLOWED_IPS=127.0.0.1,::1
```

En `APP_ENV=prod`: ignorar `SWAGGER_ENABLED`; `docs_url`, `redoc_url` y `openapi_url` en `None`.

---

## 6. SQL, ETL y base de datos

### 6.1 Consultas parametrizadas

- Valores de usuario → siempre **bind parameters** (`:param`, `%s` con tupla).
- Funciones de filtro deben devolver `(sql_fragment, params_dict)` y el ejecutor **fusiona** todos los dicts antes de `execute`.

### 6.2 Identificadores dinámicos (tablas/vistas)

- **Allowlist fija en código** para nombres de tablas/vistas/columnas.
- Rechazar cualquier valor que no coincida exactamente.
- No usar input de usuario ni `.env` libre sin validación para identificadores SQL.

### 6.3 `.format()` / f-strings en SQL

- Reservar solo para fragmentos **generados internamente** y controlados.
- Nunca interpolar datos de usuario.
- Code review obligatorio en cualquier PR que toque SQL dinámico.

### 6.4 Cuenta de base de datos

- Usuario de aplicación con privilegios mínimos (no superuser en runtime).
- Postgres (u otro) no expuesto a Internet sin necesidad.

---

## 7. Frontend (SPA)

| Tema | Norma |
|------|--------|
| Token de sesión | Preferir **sessionStorage** frente a localStorage; ideal futuro: cookie **HttpOnly** + SameSite + CSRF |
| Rutas | `ProtectedRoute` (o equivalente) en todas las vistas privadas |
| Reset password | Token en **hash** `#token=...`, no en path |
| Variables de build | Solo `VITE_*` / `NEXT_PUBLIC_*` son públicas; nunca secretos en el bundle |
| Dependencias | Mantener lockfile (`pnpm-lock.yaml`); auditar; actualizar CVEs críticos (ej. **Zod ≥ 4.4** si el informe lo exige) |
| TLS en install | No usar `strict-ssl=false` en producción; usar `cafile=` con CA corporativa |

---

## 8. Configuración y secretos (`.env`)

### 8.1 Reglas

- `.env` en **`.gitignore`**; plantilla sin secretos en `.env.example`.
- No versionar `.env.example.raiz`, `.env copy`, ni copias con credenciales reales.
- Default de código: **`APP_ENV=prod`**, secretos vacíos, flags peligrosos en `false`.
- `validate_settings()` al arranque: fallar si `JWT_SECRET` o sales son débiles en `dev`/`prod`.
- **`DATABASE_URL` sin default en código**; obligatoria en `dev`/`prod`; rechazar `postgres/postgres` y contraseñas placeholder en todos los modos si la URL está definida (informe mitigación 1, jun 2026).

### 8.2 Variables típicas (backend)

| Variable | Producción |
|----------|------------|
| `APP_ENV` | `prod` |
| `JWT_SECRET` | ≥ 32 caracteres aleatorios (`openssl rand -hex 32`) |
| `STAFF_HASH_SALT` / sales | ≥ 16 caracteres; **no cambiar** tras datos derivados en BD |
| `ALLOWED_ORIGINS` | URL HTTPS del frontend |
| `SWAGGER_ENABLED` | `false` (ignorado en prod) |
| `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL` | `false` |
| `ENFORCE_HTTPS` | `true` (o forzado por código en prod) |
| `TRUSTED_PROXY_IPS` | IP del reverse proxy (ej. `127.0.0.1`) |
| `SEED_ADMIN_*` | Solo necesarias para `scripts.seed` en **instalación nueva**; opcionales si el admin ya existe |

### 8.3 Frontend `.env`

```env
# Mismo dominio + proxy /api en nginx
VITE_API_URL=
```

Tras cambiar: `pnpm run build` y redesplegar `dist/`.

---

## 9. Exportaciones y archivos

### 9.1 CSV injection

Sanear celdas que empiezan por `=`, `+`, `-`, `@`, `\t`, `\r` (prefijo `'` o política documentada) en **datos y cabeceras**.

### 9.2 Auditoría de exportaciones

- Registrar **todos** los filtros aplicados (`audit_payload()`), no solo `date_from` / `date_to`.
- No registrar contenido de filas exportadas ni PII en logs.

---

## 10. Privacidad y datos sensibles **(dominio salud)**

### 10.1 Prohibido almacenar o exponer en UI/API pública

- Nombre, cédula, expediente, teléfono, correo, dirección del **paciente**.
- Cualquier identificador directo de paciente en tablas de dashboard.

### 10.2 Permitido (con aprobación del negocio)

- Conteos y métricas **agregadas** por fecha, sede, modalidad, equipo, estado.
- Personal clínico interno solo si el hospital lo autoriza y con RBAC.

### 10.3 Reidentificación

- No mostrar grupos con menos de **N** registros (`MIN_GROUP_SIZE`, ej. 5).
- Limitar combinaciones de filtros muy granulares.
- Exportaciones solo agregadas; evaluar `ANONYMIZE_STAFF=true` fuera de entornos locales.

---

## 11. Auditoría y logging

**Registrar:** login/logout (éxito y fallo), cambios de usuarios, exportaciones, jobs ETL, cambios de configuración relevantes.

**No registrar:** contraseñas, tokens JWT/reset, datos de pacientes, cuerpos completos con PII.

Tabla sugerida: `audit_events` (tipo, user_id, ip, resource, details JSON sin secretos).

---

## 12. Dependencias y cadena de suministro

| Capa | Acción |
|------|--------|
| Frontend | `pnpm install` con lockfile; `pnpm audit`; corregir críticos antes de release |
| Backend | `pip-audit`; pin de versiones en `pyproject.toml` / requirements |
| Preinstall | `only-allow pnpm` (o el gestor elegido) para evitar mezcla npm/yarn |
| IDE | Falsos positivos «failed to parse package.json» → `npm.packageManager: pnpm` en `.vscode/settings.json` |

Actualizar librerías con CVE publicados (ej. **Zod 4.4+**) en rama dedicada; ejecutar build y tests tras el upgrade.

---

## 13. Infraestructura y despliegue

- TLS en reverse proxy (nginx, Caddy, etc.).
- Firewall: solo puertos necesarios (22, 80, 443); Postgres en localhost.
- `.env` permisos `600`, propietario del servicio de aplicación.
- Backups de BD y prueba de restauración periódica.
- No exponer `/docs`, pgAdmin ni puerto 5432 a Internet sin VPN.

---

## 14. Checklist pre-producción

### Configuración

- [ ] `APP_ENV=prod`
- [ ] `JWT_SECRET` y sales fuertes generados con CSPRNG
- [ ] `ALLOWED_ORIGINS` = URL HTTPS real
- [ ] `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false`
- [ ] `SWAGGER_ENABLED=false` (y `/docs` no responde)
- [ ] `TRUSTED_PROXY_IPS` configurado si hay nginx
- [ ] `.env` no está en Git

### Aplicación

- [ ] Todos los endpoints privados con guard de auth
- [ ] RBAC en backend (no solo UI)
- [ ] `must_change_password` enforced si aplica
- [ ] Rate limit en login/forgot-password
- [ ] `/health` minimal en prod
- [ ] CSV export sanitizado
- [ ] SQL parametrizado; allowlists en identificadores dinámicos

### Frontend

- [ ] Rutas protegidas
- [ ] Token no en path de URL
- [ ] `pnpm run build` con `VITE_API_URL` correcto
- [ ] `pnpm audit` sin críticos abiertos

### Datos **(salud)**

- [ ] Sin campos de paciente identificable en respuestas
- [ ] `MIN_GROUP_SIZE` aplicado donde corresponda

### Operaciones

- [ ] HTTPS activo
- [ ] Backups configurados
- [ ] `pytest` / tests de seguridad en verde
- [ ] Admin inicial con contraseña cambiada tras primer login

---

## 15. Anti-patrones (lecciones de auditoría)

Usar como lista de verificación en code review y al pedir cambios a Cursor.

| ID | Anti-patrón | Corrección |
|----|-------------|------------|
| F-01 | Defaults `local`, `JWT_SECRET=change-me`, token de reset en JSON | `prod` por defecto, `validate_settings()`, sin tokens en HTTP |
| F-02 | Nombre de tabla/vista desde `.env` sin validar en SQL | Allowlist en código |
| F-03 | Flag `must_change_password` solo informativo | Bloqueo API + pantalla + revocar sesiones |
| F-04 | RBAC solo en frontend | Vaciar listas y 403 en API para roles sin permiso |
| F-05 | Placeholders SQL sin dict de parámetros | Fusionar params en el ejecutor |
| F-06 | Rate limit por IP + `X-Forwarded-For` confiable siempre | `TRUSTED_PROXY_IPS` + clave con email + Redis en prod |
| F-07 | JWT en localStorage; reset en path | sessionStorage; `#token=`; Referrer-Policy |
| F-08 | CSV crudo desde BD | `sanitize_csv_cell()` |
| F-09 | `.format()` SQL con datos externos | Solo fragmentos internos; review estricto |
| F-10 | `/health` verboso; auditoría incompleta; login sin dummy hash | Health minimal; `audit_payload()`; bcrypt dummy |
| F-11 | Salt predecible; `strict-ssl=false` | Sal obligatoria; `cafile` corporativo |
| — | CVE en dependencias (Zod, etc.) | Upgrade + audit + rebuild |

---

## 16. Instrucciones para Cursor (prompt sugerido)

Al iniciar tareas de seguridad o pre-release, puede pegar:

```text
Sigue docs/SEGURIDAD.md:
- Fail-closed en config y arranque
- RBAC y filtros solo en backend con allowlist
- Sin secretos ni tokens en respuestas HTTP o Git
- JWT: hash SHA-256 en BD, 60 min, sesión única, logout revoca
- Swagger off en prod; HTTPS y CORS estrictos
- SQL parametrizado; CSV sanitizado
- No confiar en ocultar controles solo en frontend
Indica qué normas del documento aplicas en cada cambio.
```

---

## 17. Plantilla mínima `.env` (producción)

```env
APP_ENV=prod
DATABASE_URL=postgresql+psycopg://app_user:***@localhost:5432/dbname
JWT_SECRET=
STAFF_HASH_SALT=
ALLOWED_ORIGINS=https://app.ejemplo.com
SWAGGER_ENABLED=false
PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false
ENFORCE_HTTPS=true
TRUSTED_PROXY_IPS=127.0.0.1
```

Generar secretos:

```bash
openssl rand -hex 32   # JWT_SECRET
openssl rand -hex 16   # STAFF_HASH_SALT (u otras sales)
```

---

## 18. Referencias externas

- [OWASP API Security Top 10](https://owasp.org/API-Security/)
- [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
- [Corepack packageManager](https://nodejs.org/api/corepack.html)
- Informes CVE / dependencias: `pnpm audit`, `pip-audit`, advisories del proveedor (ej. Aikido)

---

*Versión basada en auditoría de mayo 2026 y endurecimiento del Dashboard Pacífica Salud. Actualice este documento cuando incorpore nuevas normas o hallazgos en otros proyectos.*
