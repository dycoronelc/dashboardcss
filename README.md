# Dashboard de Radiología — Pacífica Salud

Plataforma analítica para el departamento de Radiología. Los datos provienen de un ETL nocturno Oracle/RIS → PostgreSQL; la API es FastAPI y el frontend React + Vite.

**Este proyecto no usa Docker.** Se ejecuta con PostgreSQL, Python y Node.js instalados en el equipo.

## Requisitos

| Herramienta | Versión mínima |
|-------------|----------------|
| PostgreSQL | 16+ |
| Python | 3.12+ |
| Node.js | 20+ (frontend) |
| pnpm | 9+ (frontend; requerido por auditoría de seguridad) |

## Configuración inicial

### 1. Base de datos PostgreSQL

**Debian / Ubuntu (PostgreSQL 15+):** instale el paquete de extensiones antes de migrar:

```bash
sudo apt install postgresql-15 postgresql-15-contrib
```

Sin `postgresql-*-contrib`, `alembic upgrade head` falla con `type "citext" does not exist`. Como superusuario (`postgres`), puede precargar extensiones:

```bash
sudo -u postgres psql -d pacifica_radiologia -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;"
sudo -u postgres psql -d pacifica_radiologia -c "CREATE EXTENSION IF NOT EXISTS citext;"
```

El usuario de `DATABASE_URL` debe ser dueño de la base o tener permiso para crear extensiones.

Crear la base de datos (desde `psql` o pgAdmin):

```sql
CREATE DATABASE pacifica_radiologia
  ENCODING 'UTF8'
  LC_COLLATE 'en_US.UTF-8'
  LC_CTYPE 'en_US.UTF-8'
  TEMPLATE template0;
```

En Windows, si no tiene `template0` con UTF-8, puede usar:

```sql
CREATE DATABASE pacifica_radiologia;
```

### 2. Variables de entorno

```powershell
copy .env.example .env
# Editar DATABASE_URL y JWT_SECRET en .env
```

### 3. Backend (Python)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

En Windows, si el comando `python` no está en el PATH, use el launcher `py -3.12`. También puede ejecutar el script automatizado desde la raíz:

```powershell
.\scripts\setup-backend.ps1
```

### 4. Migraciones y datos iniciales

```powershell
# Desde backend/ con el venv activado
alembic upgrade head
python -m scripts.seed
```

En **PostgreSQL 15 / Debian**, si Alembic falla por timeout, puede crear el esquema con SQL:

```bash
psql -d pacifica_radiologia -f scripts/init_schema_postgres15.sql
psql -d pacifica_radiologia -f scripts/seed_data_postgres15.sql
```

En pgAdmin: ejecute ambos scripts en ese orden (seed = mismo efecto que `python -m scripts.seed`).

### 5. Ejecutar API

```powershell
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Health: http://localhost:8000/health  
- Swagger: **deshabilitado por defecto**. Solo en `.env` local: `SWAGGER_ENABLED=true` → http://localhost:8000/docs  

### 6. Frontend (React + Vite)

Instale **pnpm 9+** (auditoría de seguridad): [instalación oficial](https://pnpm.io/installation) o, con Node 20+, `corepack enable` y luego `corepack prepare pnpm@9.15.9 --activate`.

```powershell
cd frontend
copy .env.example .env
# VITE_API_URL vacío usa proxy a http://localhost:8000 en desarrollo
pnpm install
pnpm run dev
```

- App: http://localhost:5173  
- Login por defecto (tras seed): ver `ADMIN_EMAIL` / `ADMIN_PASSWORD` en `.env`  
- `ALLOWED_ORIGINS` en `.env` raíz debe incluir `http://localhost:5173`

Si `pnpm install` falla por certificados corporativos en Windows, el proyecto incluye `frontend/.npmrc` con `strict-ssl=false`. Si aún falla, configure el proxy/certificado de su red.

### 7. Migración de auditoría (Fase 8)

```powershell
cd backend
alembic upgrade head
```

### 8. Auditoría de dependencias

```powershell
.\scripts\security-audit.ps1
```

## Estructura del repositorio

```text
dashboardps/
  backend/          # FastAPI + Alembic + ETL (fases posteriores)
  docs/             # Especificación funcional y técnica
  public/           # Assets compartidos (logo)
  frontend/         # React + Vite + Tailwind
```

## Documentación

Ver carpeta [`docs/`](docs/00_README_MASTER.md), en particular:

- **Despliegue Debian 12 + PostgreSQL 15:** [`docs/Deploy_Debian.md`](docs/Deploy_Debian.md)
- **Respuesta a hallazgos de seguridad:** [`docs/RESPUESTA_HALLAZGOS.md`](docs/RESPUESTA_HALLAZGOS.md)
- Arquitectura: `docs/01_ARQUITECTURA_GENERAL.md`
- Modelo de datos: `docs/02_MODELO_DATOS_POSTGRES.md`
- Seguridad: `docs/06_SEGURIDAD_CUMPLIMIENTO.md`

## Privacidad

No se almacenan ni exponen nombres, cédulas ni identificadores de pacientes. Solo métricas agregadas para análisis operativo.
