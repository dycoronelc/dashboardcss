"""Métricas unificadas de personal activo en el periodo filtrado."""

from __future__ import annotations

from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session


def count_active_radiologists(
    db: Session,
    *,
    month_from: date,
    month_to: date,
    ue_id: int | None = None,
) -> int:
    """Radiólogos activos: distintos con al menos un informe aprobado en el rango.

    Fuente canónica: ``agg_radiologist_points_monthly`` (misma definición en
    Capacidad, Productividad y RFM).
    """
    params: dict = {"month_from": month_from, "month_to": month_to}
    ue_clause = ""
    if ue_id is not None:
        ue_clause = "AND p.ue_id = :ue_id"
        params["ue_id"] = ue_id

    row = (
        db.execute(
            text(
                f"""
                SELECT COUNT(DISTINCT p.radiologist_key) AS radiologist_count
                FROM analytics.agg_radiologist_points_monthly p
                WHERE p.metric_month >= :month_from
                  AND p.metric_month <= :month_to
                  AND p.study_count > 0
                  {ue_clause}
                """
            ),
            params,
        )
        .mappings()
        .first()
    )
    return int(row["radiologist_count"] or 0) if row else 0
