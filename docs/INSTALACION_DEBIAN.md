# Instalación en Debian 12 + PostgreSQL 15

> Guía completa de despliegue (servicios, nginx, producción): [Deploy_Debian.md](Deploy_Debian.md).

## Error: `type "citext" does not exist` (extensión ya instalada)

Si aparece `extension "citext" already exists` y luego `type "citext" does not exist`, el `search_path` de la sesión no incluye `public` (común en pgAdmin). En Query Tool ejecute antes del script:

```sql
SET search_path TO public, auth, analytics, etl;
```

O use el `init_schema_postgres15.sql` actualizado (fija `search_path` y usa `public.citext`).

## Error: `type "citext" does not exist`

La tabla `auth.users` usa el tipo **`citext`** (email sin distinguir mayúsculas/minúsculas). Ese tipo no viene por defecto en PostgreSQL: pertenece a la extensión **`citext`**, incluida en el paquete **contrib** del servidor.

### Causa habitual en Debian

1. No está instalado `postgresql-15-contrib` (o la versión que corresponda).
2. El usuario de la aplicación en `DATABASE_URL` **no puede** ejecutar `CREATE EXTENSION` (no es superusuario ni dueño de la base).
3. La migración falló a mitad; tras corregir permisos/paquetes, vuelva a ejecutar `alembic upgrade head`.

### Solución recomendada

```bash
sudo apt update
sudo apt install postgresql-15 postgresql-15-contrib

# Crear base (si aún no existe)
sudo -u postgres createdb -E UTF8 pacifica_radiologia

# Extensiones como superusuario
sudo -u postgres psql -d pacifica_radiologia <<'SQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
SQL
```

Crear usuario de aplicación y permisos (ajuste nombres):

```bash
sudo -u postgres psql <<'SQL'
CREATE USER dashboard_app WITH PASSWORD 'cambiar';
ALTER DATABASE pacifica_radiologia OWNER TO dashboard_app;
GRANT ALL ON SCHEMA public TO dashboard_app;
SQL
```

En `.env`:

```env
DATABASE_URL=postgresql+psycopg://dashboard_app:cambiar@localhost:5432/pacifica_radiologia
```

Migrar y seed:

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
alembic upgrade head
python -m scripts.seed
```

### Comprobar extensiones

```bash
sudo -u postgres psql -d pacifica_radiologia -c "\dx"
```

Debe aparecer `citext` y `pgcrypto`.

### Si la migración falló una vez

Alembic suele hacer rollback completo; si quedaron esquemas a medias:

```sql
DROP SCHEMA IF EXISTS auth CASCADE;
DROP SCHEMA IF EXISTS analytics CASCADE;
DROP SCHEMA IF EXISTS etl CASCADE;
DELETE FROM alembic_version;
```

Luego `alembic upgrade head` de nuevo.

## Error: `idle-in-transaction timeout`

Si `alembic upgrade head` falla al crear `analytics.fact_imaging_study` con:

```text
IdleInTransactionSessionTimeout: terminating connection due to idle-in-transaction timeout
```

PostgreSQL cerró la conexión porque la migración **001** tarda varios minutos en una sola transacción y el servidor tiene `idle_in_transaction_session_timeout` (común en entornos corporativos, p. ej. 60 s).

**Solución A — actualizar el código** (incluye ajuste en `backend/alembic/env.py` que desactiva ese timeout en la sesión de migración). Vuelva a desplegar y ejecute:

```bash
cd /opt/apps/dashboard/backend
source .venv/bin/activate
alembic upgrade head
```

**Solución B — en el servidor Postgres** (como superusuario):

```sql
ALTER ROLE dashboard_app SET idle_in_transaction_session_timeout = '0';
ALTER ROLE dashboard_app SET statement_timeout = '0';
```

**Si la migración falló a medias**, limpie y reintente (sección anterior con `DROP SCHEMA`).

## Notas

- PostgreSQL **15** es compatible; el README menciona 16+ como recomendado, no como requisito estricto para el esquema actual.
- Python **3.12+** (en el servidor apareció 3.13; es válido si las dependencias instalaron bien).
