# 08 — KPIs, Cálculos y Visualizaciones

## Filtros globales
- Rango de fechas.
- Sede: Punta Pacífica, Costa del Este.
- Modalidad.
- Tipo de paciente.
- Estudio/procedimiento.
- Estado/cumplimiento.
- Equipo.
- Radiólogo/técnico, si aplica y según rol.

No incluir:
- Paciente.
- Cédula.
- Identificación.
- Expediente.

## KPIs ejecutivos
### Estudios realizados
Conteo de estudios con `performed_at` dentro del rango.

### Estudios informados
Conteo de estudios con `approved_at` dentro del rango o con estado informado.

### Estudios en agenda
Conteo de estudios con fecha programada dentro del rango.

### Cumplimiento SLA
```text
within_sla_count / (within_sla_count + outside_sla_count) * 100
```

### Tiempo promedio de informe
```text
AVG(report_turnaround_minutes) / 60
```

### Tasa de adendas
```text
SUM(addendum_count) / reported_count * 100
```

## Métricas operativas
- Volumen por día.
- Volumen por modalidad.
- Volumen por sede.
- Volumen por tipo de paciente.
- Volumen por estudio/procedimiento.
- Estudios pendientes agrupados por antigüedad.
- Utilización por equipo.
- Productividad ponderada por valor/peso del procedimiento.

## Métricas de tiempos
- Espera de agenda: `scheduled_for_at - scheduled_on_at`.
- Tiempo a informe: `approved_at - performed_at`.
- p50, p75, p90.
- Rangos de cumplimiento.
- Mismo día.

## Visualizaciones recomendadas
### Página Ejecutivo
- KPI cards superiores.
- Línea: realizados vs informados por día.
- Donut: distribución por modalidad.
- Barras horizontales: top 10 estudios.
- Barras apiladas: cumplimiento SLA por modalidad.
- Comparativo de sedes.

### Página Operativo
- Matriz día x modalidad.
- Barras por sede/modalidad.
- Tendencia de agenda.
- Tabla agregada por modalidad y estudio.

### Página Tiempos
- Box/percentiles simulados con p50/p75/p90.
- Barras por rango de tiempo.
- Ranking de modalidades con mayor TAT.
- Cumplimiento SLA mensual.

### Página Productividad
- Ranking radiólogos: informados, TAT promedio, ponderación.
- Ranking técnicos: realizados, ponderación.
- Modalidad por recurso.
- Tendencia semanal.

### Página Utilización
- Estudios por equipo.
- Tendencia por equipo.
- Participación por modalidad.
- Ocupación estimada si se cuenta con capacidad.

## Tablas permitidas
Tablas agregadas como:
- Fecha, sede, modalidad, estudio, realizados, informados, TAT promedio, SLA.
- Radiólogo/técnico, modalidad, volumen, ponderación, TAT.
- Equipo, modalidad, volumen, tendencia.

Tablas prohibidas:
- Listado de pacientes.
- Listado de estudios con nombres/cédulas.
- Listado por número de expediente.

## Exportaciones
Permitir exportar CSV/Excel solo de datos agregados.
Aplicar el mismo `MIN_GROUP_SIZE` que en UI.
Registrar auditoría de exportación.

## Última actualización
Mostrar en header:
```text
Última actualización: 28/04/2026 01:15 a.m.
Fuente: RIS / Centricity
```

## Estados visuales
- Verde/teal: cumplimiento.
- Azul: producción/volumen.
- Dorado: advertencia.
- Rojo suave: fuera de SLA.

## Consideraciones de diseño
- Evitar saturación de gráficos.
- Priorizar lectura ejecutiva.
- Usar tooltips claros.
- Usar skeleton loaders.
- Manejar estado sin datos.
- Mantener panel de filtros consistente.
