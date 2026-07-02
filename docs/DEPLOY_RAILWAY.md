# Despliegue en Railway (solo dashboard: API + frontend + PostgreSQL)

Este documento describe cómo publicar el **dashboard de solo lectura** en Railway,
leyendo los datos **ya cargados** en PostgreSQL. El **ETL contra Oracle NO se ejecuta
en Railway** (no hay acceso a la red interna de la CSS); se correrá más adelante desde
los servidores de la CSS que sí ven el Oracle.

## Arquitectura

Tres componentes en un mismo proyecto de Railway:

| Servicio    | Origen (Root Directory) | Builder    | Puerto |
|-------------|-------------------------|------------|--------|
| PostgreSQL  | (plugin de Railway)     | —          | 5432   |
| `backend`   | `backend/`              | Dockerfile | `$PORT`|
| `frontend`  | `frontend/`             | Dockerfile | `$PORT`|

El frontend (nginx) sirve el build estático y llama a la API del backend mediante
`VITE_API_URL` (fijado en tiempo de build).

---

## Paso 1 — Crear el proyecto y la base de datos

1. En Railway: **New Project → Deploy from GitHub repo** → seleccionar
   `dycoronelc/dashboardcss`.
2. **Add → Database → PostgreSQL**. Railway crea el servicio `Postgres`.

---

## Paso 2 — Servicio backend

1. **New → GitHub Repo** (mismo repo) o **Add service from repo**.
2. En **Settings → Root Directory**: `backend`
   - Railway detecta `backend/Dockerfile` y `backend/railway.json` automáticamente.
3. En **Variables** del servicio `backend`:

```
APP_ENV=prod
APP_NAME=Informe integral de Imagenología — CSS

# Usar el driver psycopg (v3). Construir a partir del servicio Postgres:
DATABASE_URL=postgresql+psycopg://${{Postgres.PGUSER}}:${{Postgres.PGPASSWORD}}@${{Postgres.RAILWAY_PRIVATE_DOMAIN}}:5432/${{Postgres.PGDATABASE}}

# Secretos (generar valores fuertes — ver "Generar secretos" más abajo)
JWT_SECRET=<64+ caracteres aleatorios>
STAFF_HASH_SALT=<32+ caracteres aleatorios>

# CORS: se completa en el Paso 4 con la URL pública del frontend
ALLOWED_ORIGINS=https://TU-FRONTEND.up.railway.app

# Endurecimiento (prod ya fuerza HTTPS y desactiva Swagger)
SWAGGER_ENABLED=false
```

> **Importante:** el esquema debe ser `postgresql+psycopg://` (no `postgresql://`),
> porque el proyecto usa **psycopg v3**. Con `postgresql://` SQLAlchemy intentaría
> usar psycopg2 (no instalado) y fallaría.

4. **Generate Domain** (Settings → Networking) para obtener la URL pública del backend,
   p. ej. `https://dashboardcss-api.up.railway.app`.

Al arrancar, el contenedor ejecuta `alembic upgrade head` (no-op si la BD restaurada ya
está al día) y luego levanta uvicorn. El healthcheck es `GET /health`.

---

## Paso 3 — Cargar los datos ya existentes en el PostgreSQL de Railway

Desde la máquina donde está la base local con los datos cargados:

```powershell
# 1) Volcar la base local (esquema + datos). Ajustar usuario/BD locales.
pg_dump --no-owner --no-privileges -Fc -d dashboard_css -f dashboard_css.dump

# 2) Obtener la cadena de conexión PÚBLICA de Railway:
#    Railway → servicio Postgres → Variables → DATABASE_PUBLIC_URL
#    (formato: postgresql://postgres:XXXX@YYYY.proxy.rlwy.net:PUERTO/railway)

# 3) Restaurar en Railway (usar la DATABASE_PUBLIC_URL, NO la privada):
pg_restore --no-owner --no-privileges --clean --if-exists ^
  -d "postgresql://postgres:XXXX@YYYY.proxy.rlwy.net:PUERTO/railway" dashboard_css.dump
```

Notas:
- El volcado incluye la tabla `public.alembic_version`, por lo que las migraciones al
  arrancar el backend quedan como no-op.
- Si prefieres solo datos (esquema ya migrado por el backend), usa `--data-only`, pero
  la ruta recomendada es el volcado completo `-Fc`.
- La conexión de restauración usa la URL **pública** (`*.proxy.rlwy.net`); la del backend
  usa la **privada** (`RAILWAY_PRIVATE_DOMAIN`) para tráfico interno.

### (Opcional) Si arrancas con base vacía en lugar de restaurar

Las migraciones crean el esquema automáticamente. Para el usuario administrador inicial,
añade temporalmente estas variables al backend y ejecuta el seed desde la consola del
servicio (`railway run` o la shell del servicio):

```
SEED_ADMIN_EMAIL=admin@css.gob.pa
SEED_ADMIN_PASSWORD=<contraseña temporal fuerte>
SEED_ADMIN_FULL_NAME=Administrador Radiología
```

```bash
python -m scripts.seed
```

---

## Paso 4 — Servicio frontend

1. **Add service from repo** (mismo repo).
2. **Settings → Root Directory**: `frontend`
   - Detecta `frontend/Dockerfile` y `frontend/railway.json`.
3. **Variables** del servicio `frontend` (se inyecta como build arg):

```
VITE_API_URL=https://dashboardcss-api.up.railway.app
```

(usar la URL pública real del backend del Paso 2).

4. **Generate Domain** para el frontend, p. ej.
   `https://dashboardcss.up.railway.app`.

5. Volver al servicio **backend** → Variables → ajustar:

```
ALLOWED_ORIGINS=https://dashboardcss.up.railway.app
```

y **redeploy** del backend para aplicar el CORS.

> Cada vez que cambie `VITE_API_URL`, hay que **redeploy** del frontend (es build-time).

---

## Generar secretos

```powershell
# JWT_SECRET (64 hex)
python -c "import secrets; print(secrets.token_hex(32))"

# STAFF_HASH_SALT (32 hex)
python -c "import secrets; print(secrets.token_hex(16))"
```

> `STAFF_HASH_SALT` solo afecta al hasheo de personas en el ETL. Como en Railway solo
> se **lee** data ya cargada, cualquier valor fuerte sirve aquí. En el servidor de la CSS
> donde luego corra el ETL, usar el mismo salt con el que se generó la data.

---

## Resumen de variables por servicio

**backend**
- `APP_ENV=prod`
- `DATABASE_URL=postgresql+psycopg://…` (referenciando el servicio Postgres)
- `JWT_SECRET` (≥32 chars)
- `STAFF_HASH_SALT` (≥16 chars)
- `ALLOWED_ORIGINS=https://<frontend>.up.railway.app`
- `SWAGGER_ENABLED=false`

**frontend**
- `VITE_API_URL=https://<backend>.up.railway.app`

**Postgres**: gestionado por Railway (no requiere configuración manual).

---

## Verificación

1. Backend: `https://<backend>.up.railway.app/health` → `{"status":"ok"}`.
2. Frontend: abrir `https://<frontend>.up.railway.app` → pantalla de login.
3. Iniciar sesión con el usuario administrador (el de la data restaurada o el del seed).
4. Revisar que las pantallas de Capacidad, Escenarios, RFM, Mamas, TB y Productividad
   muestren datos.

## Notas de seguridad

- `.env` real nunca se sube (está en `.gitignore`); todas las credenciales viven en las
  Variables de Railway.
- En `APP_ENV=prod` la app fuerza HTTPS (honra `X-Forwarded-Proto` del proxy de Railway),
  desactiva Swagger y añade cabeceras de seguridad.
- El ETL/Oracle queda deshabilitado en este despliegue; se activará en los servidores de
  la CSS con acceso a la red Oracle.
