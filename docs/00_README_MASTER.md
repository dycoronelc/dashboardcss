# Dashboard de Radiología Pacífica Salud — Paquete de Especificación para Codex/Cursor

## Objetivo
Construir una plataforma analítica para el Departamento de Radiología de Pacífica Salud, alimentada por un ETL nocturno desde Oracle/RIS hacia PostgreSQL, con backend en Python + FastAPI y frontend en React + Vite.

El dashboard debe mostrar información estadística agrupada de operación radiológica, productividad, tiempos, cumplimiento y utilización, sin exponer nombres, cédulas, identificadores o datos individuales de pacientes.

## Stack recomendado
- Backend/API: Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2.
- ETL: Python, APScheduler o cron externo, oracledb, psycopg/SQLAlchemy.
- Base destino: PostgreSQL 16+.
- Frontend: React + Vite + TypeScript + pnpm.
- UI: Tailwind CSS, shadcn/ui, Recharts, TanStack Query, TanStack Table.
- Auth: JWT con sesión controlada en servidor, refresh controlado opcional, token hash SHA-256 almacenado en PostgreSQL.
- Deploy sugerido: Docker Compose para desarrollo; producción con HTTPS detrás de Nginx/Traefik o plataforma cloud equivalente.

## Principios clave
1. **No PHI/PII en dashboard:** no mostrar ni almacenar en tablas analíticas nombres, cédulas, teléfonos, correos, identificadores personales o número de paciente.
2. **Solo métricas agrupadas:** sede, modalidad, estudio/procedimiento normalizado, tipo de paciente, médico/radiólogo como recurso interno opcional, técnico como recurso interno opcional, equipo, fecha y estado.
3. **ETL incremental con ventana móvil:** cada estudio puede cambiar de estado, recibir adenda, ser reasignado o corregido. El ETL debe refrescar una ventana configurable de días hacia atrás, no solo insertar nuevos registros.
4. **Auditoría:** registrar corridas ETL, conteos, errores, duración y watermark.
5. **Seguridad:** todos los endpoints protegidos salvo login/recuperación, filtros con allowlist, Swagger solo desarrollo, HTTPS producción.

## Documentos incluidos
- `01_ARQUITECTURA_GENERAL.md`: arquitectura, componentes, flujos y decisiones técnicas.
- `02_MODELO_DATOS_POSTGRES.md`: esquema inicial PostgreSQL y DDL sugerido.
- `03_ETL_ORACLE_A_POSTGRES.md`: diseño de extracción, normalización, cargas incrementales y validaciones.
- `04_BACKEND_FASTAPI.md`: estructura de proyecto, endpoints, servicios y seguridad backend.
- `05_FRONTEND_REACT_VITE.md`: pantallas, UX/UI, componentes, rutas y estilo Pacífica Salud.
- `06_SEGURIDAD_CUMPLIMIENTO.md`: controles de seguridad y privacidad aplicables.
- `07_PROMPTS_CURSOR_CODEX.md`: prompts listos para generar el código base por fases.
- `08_DASHBOARD_KPIS_VISUALIZACIONES.md`: KPIs, cálculos, filtros y visualizaciones.

## Alcance funcional inicial
- Login.
- Recuperar contraseña.
- Mostrar/ocultar contraseña.
- Dashboard ejecutivo.
- Dashboard operativo de productividad.
- Dashboard de tiempos y cumplimiento.
- Dashboard de agenda, ocupación y utilización.
- Dashboard de productividad por radiólogo/técnico/equipo, sin pacientes individuales.
- Panel administrador para usuarios, roles y activación/desactivación.
- Bitácora de corridas ETL.

## Sedes
El modelo debe considerar solo dos sedes:
- Punta Pacífica.
- Costa del Este.

## Reglas de privacidad obligatorias
Queda prohibido:
- Tabla de estudios con nombre del paciente.
- Tabla de estudios con cédula/identificación.
- Búsqueda por paciente.
- Filtros por paciente o identificación.
- Exportación con datos individuales.
- Cualquier endpoint que retorne filas de pacientes.

Permitido:
- Métricas agrupadas por sede, fecha, modalidad, tipo de paciente, estado, estudio/procedimiento, equipo, radiólogo/técnico interno.
- Drill-down estadístico hasta grupos con umbral mínimo configurable. Recomendado: no mostrar grupos con menos de 5 estudios si existe riesgo de reidentificación.
