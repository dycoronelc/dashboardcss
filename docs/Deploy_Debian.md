# Despliegue en Debian 12 + PostgreSQL 15

Guía para instalar y ejecutar el **Dashboard de Radiología — Pacífica Salud** en un servidor Linux (Debian 12) con PostgreSQL 15. El proyecto **no usa Docker**: corre con paquetes del sistema, Python, Node.js y servicios opcionales (`systemd`, `nginx`).

## Resumen del stack

| Componente | Rol |
|------------|-----|
| PostgreSQL 15 | Base analítica (`auth`, `analytics`, `etl`) |
| Python 3.12+ | API FastAPI + ETL Oracle → Postgres |
| Node.js 20+ + pnpm 9+ | Build del frontend React/Vite |
| nginx (recomendado) | Servir SPA y proxy `/api` → uvicorn |
| Oracle (opcional) | Origen del ETL nocturno |

---

## 1. Requisitos del servidor

- Debian 12 (Bookworm)
- Acceso `sudo`
- Puertos: **5432** (Postgres, solo local), **80/443** (web), **8000** (API, solo localhost si usa nginx)
- Conectividad a Oracle RIS si se habilita el ETL

### Paquetes del sistema

```bash
sudo apt update
sudo apt install -y \
  postgresql-15 postgresql-15-contrib \
  python3.12 python3.12-venv python3-pip \
  git curl ca-certificates \
  nginx
```

> **Importante:** sin `postgresql-15-contrib`, la migración falla con `type "citext" does not exist`. Ver también [INSTALACION_DEBIAN.md](INSTALACION_DEBIAN.md).

### Node.js 20 y pnpm 9

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
sudo corepack enable
sudo corepack prepare pnpm@9.15.9 --activate
pnpm --version
```

Si `corepack` no tiene permisos, instale pnpm según [pnpm.io/installation](https://pnpm.io/installation).

---

## 2. Usuario y directorio de la aplicación

```bash
sudo useradd -r -m -d /opt/apps/dashboard -s /bin/bash dashboard || true
sudo mkdir -p /opt/apps/dashboard
sudo chown dashboard:dashboard /opt/apps/dashboard
```

Copie el código al servidor (ejemplo con Git):

```bash
sudo -u dashboard git clone <URL_DEL_REPOSITORIO> /opt/apps/dashboard
# o descomprima el artefacto en esa ruta
```

Estructura esperada:

```text
/opt/apps/dashboard/
  backend/
  frontend/
  docs/
  public/
  .env.example
```

---

## 3. PostgreSQL 15

### 3.1 Base de datos y extensiones

```bash
sudo -u postgres psql <<'SQL'
CREATE USER dashboard_app WITH PASSWORD 'CAMBIAR_PASSWORD_SEGURO';
CREATE DATABASE pacifica_radiologia
  OWNER dashboard_app
  ENCODING 'UTF8'
  TEMPLATE template0;
\c pacifica_radiologia
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
SQL
```

Comprobar:

```bash
sudo -u postgres psql -d pacifica_radiologia -c "\dx"
```

Deben listarse `citext` y `pgcrypto`.

### 3.2 Acceso remoto (solo si aplica)

Por defecto Postgres escucha en `localhost`. Si la API y la BD están en el mismo servidor, no abra el puerto 5432 al exterior.

---

## 4. Variables de entorno

Cree el archivo `.env` en la **raíz del proyecto** (el backend también lo lee desde ahí):

```bash
cd /opt/apps/dashboard
sudo -u dashboard cp .env.example .env
sudo -u dashboard chmod 600 .env
sudo -u dashboard nano .env
```

### Valores mínimos para producción

```env
APP_ENV=prod
APP_NAME=Dashboard Radiología Pacífica Salud

DATABASE_URL=postgresql+psycopg://dashboard_app:CAMBIAR_PASSWORD_SEGURO@localhost:5432/pacifica_radiologia

# Generar: openssl rand -hex 32
JWT_SECRET=<secreto_aleatorio_64_chars>
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

# URL pública del frontend (HTTPS en producción)
ALLOWED_ORIGINS=https://radiologia.pacificasalud.com

# Generar una vez y NO cambiar después de cargar personal en ETL
STAFF_HASH_SALT=<openssl rand -hex 32>

MIN_GROUP_SIZE=5
ANONYMIZE_STAFF=false

SEED_ADMIN_EMAIL=admin@pacificasalud.com
SEED_ADMIN_PASSWORD=<password_admin_inicial>
SEED_ADMIN_FULL_NAME=Administrador Radiología

PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false
```

### Oracle / ETL (cuando el RIS esté disponible)

```env
ETL_LOOKBACK_DAYS=45
ETL_TIMEZONE=America/Panama
ORACLE_HOST=10.10.2.9
ORACLE_PORT=1521
ORACLE_SERVICE_NAME=cshris
ORACLE_USER=
ORACLE_PASSWORD=
ORACLE_REPORTING_TIME_VIEW=VWREPORTINGTIME2
ETL_EXCLUDED_MODALITIES=IO,PX
ETL_PATIENT_CLASS_KEYS=
ETL_BATCH_SIZE=500
```

En `APP_ENV=prod`, Swagger (`/docs`) queda **deshabilitado**.

---

## 5. Backend (Python)

```bash
cd /opt/apps/dashboard/backend
sudo -u dashboard python3.12 -m venv .venv
sudo -u dashboard .venv/bin/pip install --upgrade pip
sudo -u dashboard .venv/bin/pip install -e ".[dev]"
```

### Migraciones y usuario admin inicial

```bash
cd /opt/apps/dashboard/backend
sudo -u dashboard bash -c 'source .venv/bin/activate && alembic upgrade head'
sudo -u dashboard bash -c 'source .venv/bin/activate && python -m scripts.seed'
```

**Alternativa SQL** (evita timeout de Alembic en PG corporativo):

```bash
sudo -u postgres psql -d pacifica_radiologia -f /opt/apps/dashboard/scripts/init_schema_postgres15.sql
cd /opt/apps/dashboard/backend && sudo -u dashboard bash -c 'source .venv/bin/activate && python -m scripts.seed'
```

Si `alembic upgrade head` falló antes por `citext`, limpie y reintente:

```bash
sudo -u postgres psql -d pacifica_radiologia <<'SQL'
DROP SCHEMA IF EXISTS auth CASCADE;
DROP SCHEMA IF EXISTS analytics CASCADE;
DROP SCHEMA IF EXISTS etl CASCADE;
DELETE FROM alembic_version;
SQL
```

Luego vuelva a ejecutar `alembic upgrade head`.

### Probar la API manualmente

```bash
cd /opt/apps/dashboard/backend
sudo -u dashboard .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

En otra terminal:

```bash
curl -s http://127.0.0.1:8000/health
```

Debe responder JSON con estado OK. Detenga uvicorn con `Ctrl+C` antes de configurar el servicio.

### ETL nocturno (opcional)

Con Oracle configurado en `.env`:

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
python -m app.etl.jobs ping-oracle
python -m app.etl.jobs nightly
```

Cron de ejemplo (02:00 diario — job completo con lock):

```bash
sudo -u dashboard crontab -e
```

```cron
0 2 * * * /opt/apps/dashboard/scripts/run-etl-nightly.sh >> /opt/apps/dashboard/logs/cron-etl.log 2>&1
```

Equivalente manual:

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
python -m app.etl.jobs nightly-all
```

Solo estudios (sin capacidad CSS):

```cron
0 2 * * * cd /opt/apps/dashboard/backend && .venv/bin/python -m app.etl.jobs nightly >> /opt/apps/dashboard/logs/etl.log 2>&1
```

```bash
sudo -u dashboard mkdir -p /opt/apps/dashboard/logs
```

---

## 6. Frontend (pnpm)

```bash
cd /opt/apps/dashboard/frontend
sudo -u dashboard cp .env.example.frontend .env
```

Para producción con **mismo dominio** que nginx (API en `/api`):

```env
# Vacío = peticiones relativas al mismo origen (recomendado con nginx)
VITE_API_URL=
```

Build:

```bash
cd /opt/apps/dashboard/frontend
sudo -u dashboard pnpm install
sudo -u dashboard pnpm run build
```

El resultado queda en `frontend/dist/`.

---

## 7. Servicio systemd (API)

```bash
sudo tee /etc/systemd/system/pacifica-dashboard-api.service <<'EOF'
[Unit]
Description=Pacífica Salud - Dashboard Radiología API
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=dashboard
Group=dashboard
WorkingDirectory=/opt/apps/dashboard/backend
EnvironmentFile=/opt/apps/dashboard/.env
ExecStart=/opt/apps/dashboard/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable pacifica-dashboard-api
sudo systemctl start pacifica-dashboard-api
sudo systemctl status pacifica-dashboard-api
```

Logs:

```bash
journalctl -u pacifica-dashboard-api -f
```

---

## 8. nginx (frontend + proxy API)

Ajuste `server_name` y rutas de certificados TLS según su dominio.

```bash
sudo tee /etc/nginx/sites-available/pacifica-dashboard <<'EOF'
server {
    listen 80;
    server_name radiologia.pacificasalud.com;

    root /opt/apps/dashboard/frontend/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /health {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/pacifica-dashboard /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

Habilite HTTPS con Certbot cuando el DNS apunte al servidor:

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d radiologia.pacificasalud.com
```

Actualice `ALLOWED_ORIGINS` en `.env` a `https://radiologia.pacificasalud.com` y reinicie la API:

```bash
sudo systemctl restart pacifica-dashboard-api
```

---

## 9. Verificación post-despliegue

| Paso | Comando / acción |
|------|------------------|
| Extensiones PG | `sudo -u postgres psql -d pacifica_radiologia -c "\dx"` |
| API local | `curl http://127.0.0.1:8000/health` |
| Web | Abrir `https://radiologia.pacificasalud.com` |
| Login | Usuario `SEED_ADMIN_EMAIL` / contraseña del `.env` |
| Swagger | En `prod` no debe existir `/docs` |
| CORS | Si el navegador bloquea peticiones, revise `ALLOWED_ORIGINS` |

### Tests del backend (opcional en servidor)

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
pytest tests/ -v
```

---

## 10. Actualización de versión

```bash
cd /opt/apps/dashboard
sudo -u dashboard git pull   # o despliegue del nuevo paquete

cd backend
sudo -u dashboard .venv/bin/pip install -e ".[dev]"
sudo -u dashboard bash -c 'source .venv/bin/activate && alembic upgrade head'

cd ../frontend
sudo -u dashboard pnpm install
sudo -u dashboard pnpm run build

sudo systemctl restart pacifica-dashboard-api
sudo systemctl reload nginx
```

---

## 11. Seguridad (checklist)

- [ ] `JWT_SECRET` y `STAFF_HASH_SALT` generados con `openssl rand -hex 32`
- [ ] `.env` con permisos `600` y propietario `dashboard`
- [ ] `APP_ENV=prod` en producción
- [ ] `PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=false`
- [ ] Cambiar `SEED_ADMIN_PASSWORD` tras el primer login
- [ ] Postgres no expuesto a Internet sin necesidad
- [ ] HTTPS en nginx
- [ ] Firewall (`ufw`): solo 22, 80, 443
- [ ] Auditoría de dependencias periódica (`pip-audit`, `pnpm audit`)

---

## 12. Problemas frecuentes

### `type "citext" does not exist`

Instale `postgresql-15-contrib` y cree las extensiones (sección 3). Detalle: [INSTALACION_DEBIAN.md](INSTALACION_DEBIAN.md).

### `idle-in-transaction timeout` al migrar

La migración inicial es larga. Si falla en `fact_imaging_study`, actualice el repo (fix en `alembic/env.py`) o ejecute como `postgres`:

```sql
ALTER ROLE dashboard_app SET idle_in_transaction_session_timeout = '0';
ALTER ROLE dashboard_app SET statement_timeout = '0';
```

Luego limpie esquemas parciales si aplica y `alembic upgrade head` de nuevo. Ver [INSTALACION_DEBIAN.md](INSTALACION_DEBIAN.md).

### `alembic: command not found`

Active el venv: `source /opt/apps/dashboard/backend/.venv/bin/activate`.

### CORS / login falla desde el navegador

`ALLOWED_ORIGINS` debe coincidir **exactamente** con la URL del navegador (esquema + host + puerto).

### El frontend no llega al API

- Con nginx: deje `VITE_API_URL` vacío y use proxy `/api`.
- Sin nginx: defina `VITE_API_URL=http://IP_SERVIDOR:8000` y recompile (`pnpm run build`).

### ETL Oracle

Requiere red hacia el RIS, credenciales en `.env` y en muchos casos el **Oracle Instant Client** en el servidor. Pruebe:

```bash
python -m app.etl.jobs ping-oracle
```

---

## Referencias

- [README.md](../README.md) — visión general del proyecto
- [INSTALACION_DEBIAN.md](INSTALACION_DEBIAN.md) — error `citext` y permisos Postgres
- [06_SEGURIDAD_CUMPLIMIENTO.md](06_SEGURIDAD_CUMPLIMIENTO.md) — políticas de seguridad
- [03_ETL_ORACLE_A_POSTGRES.md](03_ETL_ORACLE_A_POSTGRES.md) — ETL y cron
