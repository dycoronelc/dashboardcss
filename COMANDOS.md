# Comandos para ejecutar en Windows (PowerShell)

Dashboard Imagenología CSS — backend (FastAPI) + frontend (React/Vite).

## Backend (API)

```powershell
cd C:\react\dashboardcss\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API: http://127.0.0.1:8000
- Documentación: http://127.0.0.1:8000/docs

## Frontend (interfaz)

En otra terminal:

```powershell
cd C:\react\dashboardcss\frontend
pnpm dev
```

- App: http://localhost:5173

---

## Primera vez / configuración

Solo si es una instalación nueva o cambiaron dependencias.

### Backend

```powershell
cd C:\react\dashboardcss\backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### Frontend

```powershell
cd C:\react\dashboardcss\frontend
pnpm install
```

---

## Base de datos (migraciones)

```powershell
cd C:\react\dashboardcss\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## ETL (cargar datos desde Oracle a PostgreSQL)

```powershell
cd C:\react\dashboardcss\backend

# Probar conexión a Oracle
.\.venv\Scripts\python.exe -m app.etl.jobs ping-oracle

# Carga nocturna (ventana móvil de N días)
.\.venv\Scripts\python.exe -m app.etl.jobs nightly-all --days 45

# Carga histórica por rango de meses (YYYY-MM)
.\.venv\Scripts\python.exe -m app.etl.jobs backfill --from 2025-01 --to 2026-07
```

---

## Notas

- El frontend usa **pnpm** (no `npm`).
- El backend usa el intérprete del entorno virtual: `.\.venv\Scripts\python.exe`.
- Backend y frontend deben correr en terminales separadas.
- La configuración (Oracle, PostgreSQL, credenciales) está en `C:\react\dashboardcss\.env`.
