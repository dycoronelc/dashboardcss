"""Consultas compartidas para poblar filtros de dimensiones."""

from __future__ import annotations

# Unidades ejecutoras para los dropdowns de filtros.
#
# Reglas:
#   * Solo UE con producción real (elimina fichas vacías / duplicadas del RIS).
#   * Deduplicación por nombre normalizado (sin puntos ni acentos), conservando
#     la ficha con más estudios (evita "Dr" vs "Dr." repetidos).
#   * Se excluyen unidades no radiológicas: Caja del Seguro Social, Ginecología
#     y Odontología (todas sus variantes).
ACTIVE_EXECUTING_UNITS_SQL = """
WITH ue_perf AS (
  SELECT du.ue_id, du.ue_name,
         COALESCE(SUM(a.performed_count), 0) AS perf
  FROM analytics.dim_executing_unit du
  LEFT JOIN analytics.agg_shift_production a ON a.ue_id = du.ue_id
  WHERE du.is_active
    AND du.ue_name <> 'Caja del Seguro Social'
    AND du.ue_name NOT ILIKE '%ginecolog%'
    AND du.ue_name NOT ILIKE '%odontolog%'
  GROUP BY du.ue_id, du.ue_name
),
ranked AS (
  SELECT ue_id, ue_name, perf,
         ROW_NUMBER() OVER (
           PARTITION BY lower(replace(translate(ue_name,
             'áéíóúÁÉÍÓÚñÑ', 'aeiouAEIOUnN'), '.', ''))
           ORDER BY perf DESC, ue_id
         ) AS rn
  FROM ue_perf
  WHERE perf > 0
)
SELECT ue_id AS id, ue_name AS label
FROM ranked
WHERE rn = 1
ORDER BY ue_name
"""

# Predicado para excluir unidades no radiológicas en agregados (alias de tabla).
def executing_unit_exclusion(alias: str) -> str:
    return (
        f"{alias}.ue_name <> 'Caja del Seguro Social' "
        f"AND {alias}.ue_name NOT ILIKE '%ginecolog%' "
        f"AND {alias}.ue_name NOT ILIKE '%odontolog%'"
    )
