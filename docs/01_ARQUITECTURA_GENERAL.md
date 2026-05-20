# 01 — Arquitectura General

## Vista general
La solución tendrá cuatro capas:

1. **Oracle/RIS fuente**
   - Sistema RIS/Centricity o equivalente.
   - Tablas de referencia: `site_worklist`, `org_structure`, `rp_code`, `visit`, `patient_class`, `vwreportingtime160`, `report`, `resource_id`, `person`, `pps`, `modality`, `sps`, extensiones de valores.

2. **ETL Python**
   - Extrae cada noche desde Oracle.
   - Normaliza sedes, modalidades, estados y fechas.
   - Elimina o evita datos personales.
   - Carga PostgreSQL con estrategia incremental por ventana móvil.

3. **Backend FastAPI**
   - API REST protegida.
   - Autenticación y autorización.
   - Endpoints agregados para KPIs, series temporales y rankings.
   - Panel administrativo.
   - Bitácora ETL.

4. **Frontend React + Vite**
   - Dashboard moderno con estilo Pacífica Salud.
   - Filtros globales y por página.
   - Gráficos responsivos.
   - Panel de administración.

## Diagrama lógico
```text
Oracle RIS/Centricity
      |
      | ETL nocturno Python
      v
PostgreSQL Analytics
      |
      | FastAPI REST + Auth + RBAC
      v
React + Vite Dashboard
```

## Principios de diseño
- Separar datos clínicos sensibles de datos analíticos.
- Construir una capa agregada para acelerar el dashboard.
- Permitir reprocesar ventanas de tiempo ante cambios de estado, adendas y reasignaciones.
- Mantener trazabilidad de cada ejecución ETL.
- Diseñar API para filtros seguros con listas permitidas.
- Construir UI mobile-friendly, pero optimizada para monitores administrativos.

## Módulos backend
```text
app/
  core/
    config.py
    security.py
    database.py
    logging.py
  auth/
    router.py
    service.py
    models.py
    schemas.py
  users/
    router.py
    service.py
    schemas.py
  dashboard/
    router.py
    service.py
    schemas.py
    filters.py
  etl/
    oracle_client.py
    extractors.py
    transformers.py
    loaders.py
    jobs.py
    audit.py
  models/
    dimensions.py
    facts.py
    aggregates.py
  migrations/
```

## Módulos frontend
```text
src/
  app/
    router.tsx
    providers.tsx
  auth/
    LoginPage.tsx
    ForgotPasswordPage.tsx
    ResetPasswordPage.tsx
  dashboard/
    pages/
      ExecutiveDashboard.tsx
      OperationsDashboard.tsx
      ProductivityDashboard.tsx
      TimelinessDashboard.tsx
      UtilizationDashboard.tsx
    components/
      KpiCard.tsx
      FilterBar.tsx
      DateRangePicker.tsx
      ChartCard.tsx
  admin/
    UsersPage.tsx
    UserFormDialog.tsx
  shared/
    api/client.ts
    components/
    hooks/
```

## Roles
- `admin`: acceso total, usuarios, parámetros, ETL logs y dashboards.
- `radiologia_manager`: dashboards, filtros y exportaciones agregadas.
- `viewer`: dashboards de solo lectura.

## Ambientes
- `local`: Docker Compose, Swagger habilitado solo local.
- `dev`: base separada, datos anonimizados o sintéticos.
- `prod`: HTTPS obligatorio, Swagger deshabilitado, logging sin PHI.

## Variables de entorno principales
```env
APP_ENV=local
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/pacifica_radiologia
ORACLE_HOST=...
ORACLE_PORT=1521
ORACLE_SERVICE_NAME=...
ORACLE_USER=...
ORACLE_PASSWORD=...
JWT_SECRET=change-me
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
ETL_LOOKBACK_DAYS=45
ETL_TIMEZONE=America/Panama
ALLOWED_ORIGINS=https://dashboard.pacificasalud.com
```
