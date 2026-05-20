# 05 — Frontend React + Vite

## Objetivo
Construir una interfaz moderna, ejecutiva y operativa para Radiología de Pacífica Salud, inspirada visualmente en la referencia del dashboard compartido y en el estilo institucional del hospital.

## Stack
- React 18+.
- Vite.
- TypeScript.
- pnpm.
- Tailwind CSS.
- shadcn/ui.
- Recharts.
- TanStack Query.
- TanStack Table.
- React Hook Form + Zod.

## Identidad visual sugerida
Inspiración:
- Paleta hospitalaria limpia, blanca, azul profundo, turquesa/teal y acentos cálidos suaves.
- Fondo claro con tarjetas flotantes.
- Uso de fotografía institucional o gradiente sutil, evitando saturación.
- Estilo moderno, premium, clínico y ejecutivo.

Tokens sugeridos:
```css
:root {
  --ps-navy: #003B71;
  --ps-blue: #0066A4;
  --ps-teal: #00A6A6;
  --ps-aqua: #E6F7F7;
  --ps-gold: #D9A441;
  --ps-red: #D94A5B;
  --ps-gray-50: #F7FAFC;
  --ps-gray-700: #344054;
}
```

## Rutas
```text
/login
/forgot-password
/reset-password/:token
/app/dashboard/ejecutivo
/app/dashboard/operativo
/app/dashboard/tiempos
/app/dashboard/productividad
/app/dashboard/utilizacion
/app/admin/usuarios
/app/admin/etl
```

## Layout principal
- Sidebar colapsable con logo Pacífica Salud.
- Header con título de página, fecha de última actualización ETL y usuario.
- Filtros globales en panel superior o lateral:
  - Rango de fechas.
  - Sede.
  - Modalidad.
  - Tipo de paciente.
  - Estado/cumplimiento.
  - Equipo.
  - Radiólogo/técnico si el rol tiene permiso.
- Tarjetas KPI superiores.
- Gráficos y tablas agregadas.

## Pantallas de autenticación
### Login
Campos:
- Email.
- Contraseña.
- Botón mostrar/ocultar contraseña.
- Recordatorio visual de acceso restringido.
- Link recuperar contraseña.

Validaciones:
- Email válido.
- Password requerido.
- Manejo de error genérico para no revelar si el usuario existe.

### Recuperar contraseña
- Campo email.
- Mensaje genérico: “Si el correo está registrado, recibirás instrucciones”.

### Reset password
- Nueva contraseña.
- Confirmación.
- Mostrar/ocultar contraseña.
- Reglas mínimas de complejidad.

## Pantalla Dashboard Ejecutivo
KPIs:
- Estudios realizados.
- Estudios informados.
- Estudios en agenda.
- Cumplimiento SLA.
- Tiempo promedio de informe.
- Tasa de adendas.

Visualizaciones:
- Serie diaria de estudios realizados vs informados.
- Distribución por modalidad.
- Comparativo Punta Pacífica vs Costa del Este.
- Cumplimiento SLA por modalidad.
- Top estudios/procedimientos por volumen.

## Dashboard Operativo
- Productividad por sede, modalidad y día.
- Mapa de calor por día de semana/hora si la fuente lo permite.
- Estudios pendientes de informe agrupados por antigüedad, sin paciente.
- Ocupación/utilización por equipo.

## Dashboard Tiempos
- Promedio, mediana, p75 y p90 de tiempo de informe.
- Tiempo agenda: fecha solicitud vs fecha programada.
- Distribución por rangos: `<6h`, `6-12h`, `12-24h`, `24-48h`, `>48h`.
- Cumplimiento por SLA.

## Dashboard Productividad
- Ranking de radiólogos por estudios informados y peso ponderado.
- Ranking de técnicos por estudios realizados y peso ponderado.
- Distribución por modalidad.
- Filtro para anonimizar nombres según permiso.

## Dashboard Utilización
- Estudios por equipo.
- Tendencia diaria/semanal por equipo.
- Modalidad vs equipo.
- Capacidad estimada vs producción real si el hospital suministra horarios/capacidad.

## Panel Admin Usuarios
Solo rol `admin`:
- Tabla de usuarios.
- Crear usuario.
- Editar nombre, rol y estado.
- Desactivar usuario.
- Forzar cambio de contraseña.
- Ver última sesión.

## Panel Admin ETL
- Última corrida.
- Estado: success/failed/partial.
- Registros extraídos, insertados, actualizados.
- Duración.
- Ventana reprocesada.
- Error si aplica.

## Componentes reutilizables
```text
KpiCard
FilterBar
ProtectedRoute
RoleGuard
PasswordInput
DateRangePicker
ChartCard
DataTable
EmptyState
LoadingSkeleton
ErrorBanner
```

## Reglas frontend de privacidad
- No crear componentes de tabla de pacientes.
- No incluir filtros de paciente, identificación, cédula o expediente.
- No renderizar ninguna propiedad no esperada del API.
- Definir tipos TypeScript que no contengan campos de paciente.
- Exportaciones CSV/Excel solo agregadas.

## Ejemplo de tipo TypeScript
```ts
export type DashboardSummary = {
  date_from: string;
  date_to: string;
  performed_count: number;
  reported_count: number;
  scheduled_count: number;
  avg_report_tat_hours: number | null;
  sla_compliance_pct: number | null;
  addendum_rate_pct: number | null;
};
```

## pnpm

Gestor de paquetes **obligatorio** (auditoría de seguridad). Lockfile: `pnpm-lock.yaml`. No usar `npm install` en este directorio.

`frontend/.npmrc` incluye `strict-ssl=false` para redes corporativas con inspección TLS.

```bash
pnpm create vite frontend --template react-ts
cd frontend
pnpm install
pnpm add @tanstack/react-query @tanstack/react-table recharts zod react-hook-form @hookform/resolvers lucide-react
pnpm add -D tailwindcss postcss autoprefixer eslint prettier
pnpm audit
```
