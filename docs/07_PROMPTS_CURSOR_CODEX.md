# 07 — Prompts para Cursor/Codex

## Prompt 1 — Crear estructura backend FastAPI
```text
Actúa como arquitecto senior Python/FastAPI. Crea la estructura inicial de un backend para un dashboard de radiología hospitalaria usando FastAPI, SQLAlchemy 2.x, Alembic y PostgreSQL.

Requisitos:
- Python 3.12.
- Estructura modular: core, auth, users, dashboard, etl, models.
- Configuración con pydantic-settings.
- Conexión PostgreSQL.
- Modelos auth.users, auth.user_sessions y etl.etl_runs.
- JWT con duración máxima de 60 minutos.
- Guardar en base solo sha256 del JWT.
- Un solo token activo por usuario.
- Logout revoca sesión.
- Todos los endpoints protegidos salvo login, forgot-password, reset-password y health.
- Swagger deshabilitado en producción.
- No incluir campos de pacientes individuales en ningún schema.
Genera código listo para ejecutar localmente.
```

## Prompt 2 — Crear modelo analytics y migraciones
```text
Crea migraciones Alembic para PostgreSQL con schemas auth, analytics y etl.
Incluye tablas:
- analytics.dim_site
- analytics.dim_modality
- analytics.dim_patient_class
- analytics.dim_status
- analytics.dim_study
- analytics.dim_equipment
- analytics.dim_staff
- analytics.fact_imaging_study sin PHI/PII de pacientes
- analytics.agg_daily_operations
- analytics.sla_rules
- etl.etl_runs
- auth.users
- auth.user_sessions
- auth.password_reset_tokens

Inserta sedes iniciales: Punta Pacífica y Costa del Este.
No crear tablas ni columnas de nombre/cédula/identificación de paciente.
```

## Prompt 3 — Crear ETL Oracle a PostgreSQL
```text
Crea un módulo ETL en Python para extraer datos desde Oracle/RIS y cargarlos en PostgreSQL.
Usa oracledb y SQLAlchemy.
Implementa:
- OracleClient parametrizado por variables de entorno.
- Extractor de estudios con ventana móvil configurable ETL_LOOKBACK_DAYS.
- Transformación para sedes Punta Pacífica y Costa del Este.
- Normalización de modalidad, estudio, estado, equipo, tipo de paciente.
- Cálculo agenda_wait_minutes y report_turnaround_minutes evitando negativos.
- UPSERT por source_site_worklist_key.
- Regeneración de agregados diarios de la ventana.
- Auditoría en etl.etl_runs.
- Nunca extraer ni almacenar nombre, cédula o identificador de paciente.
```

## Prompt 4 — Crear endpoints de dashboard
```text
Crea routers FastAPI para dashboard con endpoints:
- /summary
- /trends/daily
- /trends/monthly
- /modalities
- /sites
- /timeliness
- /sla-compliance
- /productivity/radiologists
- /productivity/technologists
- /equipment-utilization
- /addendums
- /filters/options

Todos protegidos por autenticación.
Implementa allowlist de filtros: site_id, modality_id, patient_class_id, study_id, equipment_id, radiologist_id, technologist_id, date_from, date_to, status_group.
Rechaza cualquier filtro de paciente, identificación, nombre o expediente.
Aplica MIN_GROUP_SIZE=5 para suprimir grupos pequeños.
```

## Prompt 5 — Crear frontend React + Vite
```text
Crea frontend React + Vite + TypeScript con pnpm, Tailwind CSS, shadcn/ui, Recharts y TanStack Query.
Pantallas:
- Login con mostrar/ocultar contraseña.
- Recuperar contraseña.
- Reset password.
- Layout protegido con sidebar.
- Dashboard Ejecutivo.
- Dashboard Operativo.
- Dashboard Tiempos.
- Dashboard Productividad.
- Dashboard Utilización.
- Admin Usuarios.
- Admin ETL.

Estilo visual moderno hospitalario inspirado en Pacífica Salud: blanco, navy, azul, teal, tarjetas limpias, bordes redondeados, sombras suaves.
No crear pantallas ni tablas de pacientes individuales.
Los filtros permitidos no incluyen paciente ni cédula.
```

## Prompt 6 — Crear tests de seguridad y privacidad
```text
Crea tests backend con pytest para validar:
- Endpoints protegidos rechazan requests sin token.
- Login guarda token_hash y no token plano.
- Login nuevo revoca sesión previa del usuario.
- Logout revoca la sesión.
- JWT expira máximo en 60 minutos.
- Swagger está deshabilitado cuando APP_ENV=prod.
- Filtros no permitidos devuelven 400.
- Ningún endpoint dashboard retorna claves como patient_name, patient_id, cedula, identificacion, expediente.
```

## Prompt 7 — Docker Compose local
```text
Crea docker-compose para desarrollo con:
- postgres
- backend FastAPI
- frontend Vite
Incluye .env.example, healthchecks y comandos de migración.
No incluir Oracle en docker; Oracle será externo.
```
