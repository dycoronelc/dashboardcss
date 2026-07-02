from __future__ import annotations

from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.active_staff import count_active_radiologists
from app.core.dimension_filters import ACTIVE_EXECUTING_UNITS_SQL
from app.core.informe_filters import InformeFilters
from app.etl.windows import month_end_date
from app.informe import schemas


class InformeService:
    SHIFT_LABELS = {
        "MORNING": "Mañana",
        "AFTERNOON": "Tarde",
        "NIGHT": "Noche",
    }

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_filter_options(self) -> schemas.InformeFilterOptionsResponse:
        units = self._options(ACTIVE_EXECUTING_UNITS_SQL)
        modalities = self._options(
            """
            SELECT modality_id AS id, modality_name AS label
            FROM analytics.dim_modality
            WHERE is_active AND modality_name <> 'Otros Estudios'
            ORDER BY modality_name
            """
        )
        shifts = [
            schemas.FilterOption(id=k, label=v) for k, v in self.SHIFT_LABELS.items()
        ]
        return schemas.InformeFilterOptionsResponse(
            executing_units=units, modalities=modalities, shifts=shifts
        )

    def productividad_puntos(self, filters: InformeFilters) -> schemas.ProductividadPuntosSummary:
        where, params = filters.month_where("p")
        row = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(SUM(study_count), 0) AS total_studies,
                  COALESCE(SUM(points_sum), 0) AS total_points
                FROM analytics.agg_radiologist_points_monthly p
                WHERE 1=1 {where}
                """
            ),
            params,
        ).mappings().first()

        radiologist_count = count_active_radiologists(
            self.db,
            month_from=filters.month_from,
            month_to=filters.month_to,
            ue_id=filters.ue_id,
        )

        months = self.db.execute(
            text(
                f"""
                SELECT to_char(metric_month, 'YYYY-MM') AS label,
                       SUM(points_sum)::float AS value
                FROM analytics.agg_radiologist_points_monthly p
                WHERE 1=1 {where}
                GROUP BY metric_month ORDER BY metric_month
                """
            ),
            params,
        ).mappings().all()

        top = self.db.execute(
            text(
                f"""
                SELECT radiologist_label AS name, SUM(points_sum)::float AS value
                FROM analytics.agg_radiologist_points_monthly p
                WHERE 1=1 {where}
                GROUP BY radiologist_label
                ORDER BY value DESC LIMIT 10
                """
            ),
            params,
        ).mappings().all()

        radiologists = self.db.execute(
            text(
                f"""
                SELECT
                  MAX(p.radiologist_label) AS radiologist_label,
                  SUM(p.study_count) AS study_count,
                  SUM(p.points_sum) AS points_sum
                FROM analytics.agg_radiologist_points_monthly p
                WHERE 1=1 {where}
                GROUP BY p.radiologist_key
                HAVING SUM(p.study_count) > 0
                ORDER BY points_sum DESC, study_count DESC, radiologist_label
                """
            ),
            params,
        ).mappings().all()

        return schemas.ProductividadPuntosSummary(
            total_studies=int(row["total_studies"] or 0),
            total_points=Decimal(str(row["total_points"] or 0)),
            radiologist_count=radiologist_count,
            by_month=[schemas.SeriesPoint(label=r["label"], value=float(r["value"] or 0)) for r in months],
            top_radiologists=[
                schemas.NamedMetric(name=r["name"], value=float(r["value"] or 0)) for r in top
            ],
            radiologists=[
                schemas.RadiologistPointsRow(
                    radiologist_label=str(r["radiologist_label"]),
                    study_count=int(r["study_count"] or 0),
                    points_sum=Decimal(str(r["points_sum"] or 0)),
                )
                for r in radiologists
            ],
        )

    def tiempos_mamas(self, filters: InformeFilters) -> schemas.TiemposMamasSummary:
        where, params = filters.month_where("t")
        rows = self.db.execute(
            text(
                f"""
                SELECT timing_type,
                       CASE
                         WHEN SUM(sample_count) > 0
                         THEN (SUM(avg_days * sample_count) / SUM(sample_count))::float
                       END AS avg_days,
                       SUM(sample_count) AS sample_count
                FROM analytics.agg_mammography_timing t
                WHERE avg_days IS NOT NULL {where}
                GROUP BY timing_type

                UNION ALL

                SELECT timing_type,
                       NULL::float AS avg_days,
                       SUM(sample_count) AS sample_count
                FROM analytics.agg_mammography_timing t
                WHERE timing_type = 'Productividad' {where}
                GROUP BY timing_type
                """
            ),
            params,
        ).mappings().all()
        by_type = {r["timing_type"]: r for r in rows}
        return schemas.TiemposMamasSummary(
            avg_agenda_days=by_type.get("Agenda", {}).get("avg_days"),
            avg_informe_days=by_type.get("Informe", {}).get("avg_days"),
            avg_total_days=by_type.get("Total", {}).get("avg_days"),
            productivity_count=int(by_type.get("Productividad", {}).get("sample_count") or 0),
            by_type=[
                schemas.NamedMetric(
                    name=r["timing_type"],
                    value=float(r["avg_days"]) if r["avg_days"] is not None else float(r["sample_count"] or 0),
                    secondary=f"{int(r['sample_count'] or 0)} casos",
                )
                for r in rows
            ],
        )

    def rfm(self, filters: InformeFilters) -> schemas.RfmSummary:
        params = filters.base_params()
        ue_clause = "AND r.ue_id = :ue_id" if filters.ue_id is not None else ""

        ranked_sql = f"""
        WITH agg AS (
          SELECT
            r.procedure_code,
            MAX(r.procedure_name) AS procedure_name,
            SUM(r.order_count) AS order_count,
            SUM(r.points_sum) AS points_sum,
            MAX(r.last_order_date) AS last_order_date
          FROM analytics.agg_rfm_procedure r
          WHERE r.metric_month >= :month_from
            AND r.metric_month <= :month_to
            {ue_clause}
          GROUP BY r.procedure_code
        ),
        ue_totals AS (
          SELECT
            r.procedure_code,
            r.ue_id,
            MAX(ue.ue_name) AS ue_name,
            SUM(r.order_count) AS ue_order_count
          FROM analytics.agg_rfm_procedure r
          LEFT JOIN analytics.dim_executing_unit ue ON ue.ue_id = r.ue_id
          WHERE r.metric_month >= :month_from
            AND r.metric_month <= :month_to
            {ue_clause}
          GROUP BY r.procedure_code, r.ue_id
        ),
        primary_ue AS (
          SELECT DISTINCT ON (procedure_code)
            procedure_code,
            ue_id,
            ue_name,
            ue_order_count
          FROM ue_totals
          ORDER BY procedure_code, ue_order_count DESC, ue_name
        ),
        best AS (
          SELECT DISTINCT ON (r.procedure_code)
            r.procedure_code,
            r.r_score,
            r.f_score,
            r.m_score,
            r.combined_score,
            r.rfm_code
          FROM analytics.agg_rfm_procedure r
          WHERE r.metric_month >= :month_from
            AND r.metric_month <= :month_to
            {ue_clause}
          ORDER BY r.procedure_code, r.combined_score DESC, r.metric_month DESC
        )
        SELECT
          a.procedure_code,
          a.procedure_name,
          a.order_count,
          a.points_sum,
          a.last_order_date,
          b.r_score,
          b.f_score,
          b.m_score,
          b.combined_score,
          b.rfm_code,
          p.ue_name AS top_ue_name,
          p.ue_order_count AS top_ue_order_count
        FROM agg a
        INNER JOIN best b ON b.procedure_code = a.procedure_code
        LEFT JOIN primary_ue p ON p.procedure_code = a.procedure_code
        """

        rows = self.db.execute(text(ranked_sql), params).mappings().all()
        procedure_count = len(rows)
        scores = [float(r["combined_score"]) for r in rows if r.get("combined_score") is not None]
        avg_combined_score = sum(scores) / len(scores) if scores else None

        top = sorted(
            rows,
            key=lambda r: (float(r["combined_score"] or 0), int(r["order_count"] or 0)),
            reverse=True,
        )[:20]

        dist_map: dict[str, float] = {}
        for r in rows:
            code = str(r["rfm_code"] or "000")
            dist_map[code] = dist_map.get(code, 0) + 1
        dist = sorted(dist_map.items(), key=lambda item: item[1], reverse=True)[:15]

        return schemas.RfmSummary(
            procedure_count=procedure_count,
            avg_combined_score=avg_combined_score,
            top_procedures=[
                schemas.RfmRow(
                    procedure_code=r["procedure_code"],
                    procedure_name=r["procedure_name"],
                    top_ue_name=r["top_ue_name"],
                    top_ue_order_count=(
                        int(r["top_ue_order_count"]) if r["top_ue_order_count"] is not None else None
                    ),
                    order_count=int(r["order_count"]),
                    points_sum=Decimal(str(r["points_sum"])),
                    r_score=int(r["r_score"]),
                    f_score=int(r["f_score"]),
                    m_score=int(r["m_score"]),
                    combined_score=float(r["combined_score"]),
                    rfm_code=r["rfm_code"],
                )
                for r in top
            ],
            score_distribution=[
                schemas.SeriesPoint(label=label, value=value) for label, value in dist
            ],
        )

    def rfm_radiologists(self, filters: InformeFilters) -> schemas.RfmRadiologistSummary:
        params = filters.base_params()
        params["as_of_date"] = month_end_date(filters.month_to)
        ue_clause = "AND r.ue_id = :ue_id" if filters.ue_id is not None else ""

        ranked_sql = f"""
        WITH raw AS (
          SELECT
            r.radiologist_key,
            MAX(r.radiologist_label) AS radiologist_label,
            MAX(r.last_report_date) AS last_report_date,
            SUM(r.study_count) AS study_count,
            SUM(r.points_sum) AS points_sum
          FROM analytics.agg_rfm_radiologist r
          WHERE r.metric_month >= :month_from
            AND r.metric_month <= :month_to
            {ue_clause}
          GROUP BY r.radiologist_key
          HAVING SUM(r.study_count) > 0
        ),
        metrics AS (
          SELECT
            *,
            CASE WHEN study_count > 0 THEN points_sum / study_count ELSE 0 END AS avg_points_per_study
          FROM raw
        ),
        ranked AS (
          SELECT
            *,
            (6 - NTILE(5) OVER (
              ORDER BY (:as_of_date - last_report_date) ASC NULLS LAST
            ))::int AS r_score,
            NTILE(5) OVER (ORDER BY study_count)::int AS f_score,
            NTILE(5) OVER (ORDER BY avg_points_per_study)::int AS m_score
          FROM metrics
        )
        SELECT
          radiologist_label,
          study_count,
          points_sum,
          ROUND(avg_points_per_study::numeric, 2) AS avg_points_per_study,
          last_report_date,
          r_score,
          f_score,
          m_score,
          ROUND(((r_score + f_score + m_score) / 15.0) * 100, 2) AS combined_score,
          r_score::text || f_score::text || m_score::text AS rfm_code
        FROM ranked
        """

        stats = self.db.execute(
            text(
                f"""
                SELECT AVG(combined_score)::float AS avg_combined_score
                FROM ({ranked_sql}) s
                """
            ),
            params,
        ).mappings().first()

        radiologist_count = count_active_radiologists(
            self.db,
            month_from=filters.month_from,
            month_to=filters.month_to,
            ue_id=filters.ue_id,
        )

        top = self.db.execute(
            text(f"{ranked_sql} ORDER BY combined_score DESC, study_count DESC LIMIT 20"),
            params,
        ).mappings().all()

        dist = self.db.execute(
            text(
                f"""
                SELECT rfm_code AS label, COUNT(*)::float AS value
                FROM ({ranked_sql}) s
                GROUP BY rfm_code ORDER BY value DESC LIMIT 15
                """
            ),
            params,
        ).mappings().all()

        return schemas.RfmRadiologistSummary(
            radiologist_count=radiologist_count,
            avg_combined_score=(
                float(stats["avg_combined_score"]) if stats["avg_combined_score"] else None
            ),
            top_radiologists=[
                schemas.RfmRadiologistRow(
                    radiologist_label=r["radiologist_label"],
                    study_count=int(r["study_count"]),
                    points_sum=Decimal(str(r["points_sum"])),
                    avg_points_per_study=float(r["avg_points_per_study"]),
                    last_report_date=r["last_report_date"],
                    r_score=int(r["r_score"]),
                    f_score=int(r["f_score"]),
                    m_score=int(r["m_score"]),
                    combined_score=float(r["combined_score"]),
                    rfm_code=r["rfm_code"],
                )
                for r in top
            ],
            score_distribution=[
                schemas.SeriesPoint(label=r["label"], value=float(r["value"])) for r in dist
            ],
        )

    def turnos(self, filters: InformeFilters) -> schemas.TurnosSummary:
        where, params = filters.shift_where("asp")
        totals = self.db.execute(
            text(
                f"""
                SELECT COALESCE(SUM(performed_count),0) AS total_studies,
                       COALESCE(SUM(points_sum),0) AS total_points
                FROM analytics.agg_shift_production asp
                WHERE 1=1 {where}
                """
            ),
            params,
        ).mappings().first()

        by_shift = self.db.execute(
            text(
                f"""
                SELECT shift_code AS label, SUM(performed_count)::float AS value
                FROM analytics.agg_shift_production asp
                WHERE 1=1 {where}
                GROUP BY shift_code ORDER BY value DESC
                """
            ),
            params,
        ).mappings().all()

        by_mod = self.db.execute(
            text(
                f"""
                SELECT dm.modality_name AS label, SUM(asp.performed_count)::float AS value
                FROM analytics.agg_shift_production asp
                JOIN analytics.dim_modality dm ON dm.modality_id = asp.modality_id
                WHERE dm.modality_name <> 'Otros Estudios' {where}
                GROUP BY dm.modality_name ORDER BY value DESC LIMIT 12
                """
            ),
            params,
        ).mappings().all()

        return schemas.TurnosSummary(
            total_studies=int(totals["total_studies"] or 0),
            total_points=Decimal(str(totals["total_points"] or 0)),
            by_shift=[
                schemas.SeriesPoint(
                    label=self.SHIFT_LABELS.get(r["label"], r["label"]),
                    value=float(r["value"] or 0),
                )
                for r in by_shift
            ],
            by_modality=[schemas.SeriesPoint(label=r["label"], value=float(r["value"] or 0)) for r in by_mod],
        )

    def mamas(self, filters: InformeFilters) -> schemas.MamasClinicaSummary:
        return self._mamas_clinica(filters)

    def tuberculosis(self, filters: InformeFilters) -> schemas.TuberculosisClinicaSummary:
        return self._tuberculosis_clinica(filters)

    def _mamas_clinica(self, filters: InformeFilters) -> schemas.MamasClinicaSummary:
        params = filters.base_params()
        ue_clause = "AND b.ue_id = :ue_id" if filters.ue_id is not None else ""

        totals = self.db.execute(
            text(
                f"""
                SELECT COALESCE(SUM(performed_count), 0) AS total_performed,
                       COALESCE(SUM(reported_count), 0) AS total_reported
                FROM analytics.agg_lunit_band b
                WHERE b.program = 'MAMAS' AND b.band_type = 'lunit'
                  AND b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                """
            ),
            params,
        ).mappings().first()

        lunit_with_ia = self.db.execute(
            text(
                f"""
                SELECT COALESCE(SUM(performed_count), 0) AS cnt
                FROM analytics.agg_lunit_band b
                WHERE b.program = 'MAMAS' AND b.band_type = 'lunit'
                  AND b.band_label <> 'Sin IA'
                  AND b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                """
            ),
            params,
        ).scalar() or 0

        avg_days = self.db.execute(
            text(
                f"""
                SELECT AVG(avg_report_days)::float AS avg_days
                FROM analytics.agg_lunit_band b
                WHERE b.program = 'MAMAS' AND b.band_type = 'lunit'
                  AND b.avg_report_days IS NOT NULL
                  AND b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                """
            ),
            params,
        ).scalar()

        bands = self._lunit_band_rows("MAMAS", filters)
        lunit_bands = [b for b in bands if b.band_type == "lunit"]
        densidad_bands = [b for b in bands if b.band_type == "densidad"]

        birads = self._birads_rows(filters)
        suspicious = sum(
            r.study_count
            for r in birads
            if r.birads_code.upper().startswith("C4") or r.birads_code.upper() == "C5"
        )

        by_month = self.db.execute(
            text(
                f"""
                SELECT to_char(metric_month, 'YYYY-MM') AS label,
                       SUM(performed_count)::float AS value
                FROM analytics.agg_lunit_band b
                WHERE b.program = 'MAMAS' AND b.band_type = 'lunit'
                  AND b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                GROUP BY metric_month ORDER BY metric_month
                """
            ),
            params,
        ).mappings().all()

        return schemas.MamasClinicaSummary(
            total_performed=int(totals["total_performed"] or 0),
            total_reported=int(totals["total_reported"] or 0),
            lunit_with_ia_count=int(lunit_with_ia),
            avg_report_days=float(avg_days) if avg_days is not None else None,
            suspicious_birads_count=suspicious,
            lunit_bands=lunit_bands,
            densidad_bands=densidad_bands,
            birads=birads,
            by_month=[schemas.SeriesPoint(label=r["label"], value=float(r["value"] or 0)) for r in by_month],
        )

    def _tuberculosis_clinica(self, filters: InformeFilters) -> schemas.TuberculosisClinicaSummary:
        params = filters.base_params()
        ue_clause = "AND b.ue_id = :ue_id" if filters.ue_id is not None else ""

        totals = self.db.execute(
            text(
                f"""
                SELECT COALESCE(SUM(performed_count), 0) AS total_performed,
                       COALESCE(SUM(reported_count), 0) AS total_reported,
                       COALESCE(SUM(high_risk_count), 0) AS high_risk_tb
                FROM analytics.agg_lunit_band b
                WHERE b.program = 'CHEST' AND b.band_type = 'lunit'
                  AND b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                """
            ),
            params,
        ).mappings().first()

        bands = self._lunit_band_rows("CHEST", filters)

        return schemas.TuberculosisClinicaSummary(
            total_performed=int(totals["total_performed"] or 0),
            total_reported=int(totals["total_reported"] or 0),
            high_risk_tb_count=int(totals["high_risk_tb"] or 0),
            lunit_bands=[b for b in bands if b.band_type == "lunit"],
            fibrosis_bands=[b for b in bands if b.band_type == "fibrosis"],
            nodulos_bands=[b for b in bands if b.band_type == "nodulos"],
            tb_bands=[b for b in bands if b.band_type == "tb"],
        )

    def _lunit_band_rows(self, program: str, filters: InformeFilters) -> list[schemas.LunitBandRow]:
        params = filters.base_params()
        ue_clause = "AND b.ue_id = :ue_id" if filters.ue_id is not None else ""
        rows = self.db.execute(
            text(
                f"""
                SELECT band_type, band_label,
                       SUM(performed_count) AS performed_count,
                       SUM(reported_count) AS reported_count,
                       AVG(avg_report_days)::float AS avg_report_days,
                       SUM(high_risk_count) AS high_risk_count
                FROM analytics.agg_lunit_band b
                WHERE b.program = :program
                  AND b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                GROUP BY band_type, band_label
                ORDER BY band_type, performed_count DESC
                """
            ),
            {**params, "program": program},
        ).mappings().all()
        return [
            schemas.LunitBandRow(
                band_type=str(r["band_type"]),
                band_label=str(r["band_label"]),
                performed_count=int(r["performed_count"] or 0),
                reported_count=int(r["reported_count"] or 0),
                avg_report_days=float(r["avg_report_days"]) if r.get("avg_report_days") else None,
                high_risk_count=int(r["high_risk_count"] or 0),
            )
            for r in rows
        ]

    def _birads_rows(self, filters: InformeFilters) -> list[schemas.BiradsRow]:
        params = filters.base_params()
        ue_clause = "AND b.ue_id = :ue_id" if filters.ue_id is not None else ""
        rows = self.db.execute(
            text(
                f"""
                SELECT birads_code, MAX(birads_description) AS birads_description,
                       SUM(study_count) AS study_count,
                       SUM(reported_count) AS reported_count
                FROM analytics.agg_mammography_birads b
                WHERE b.metric_month >= :month_from AND b.metric_month <= :month_to
                  {ue_clause}
                GROUP BY birads_code
                ORDER BY study_count DESC
                """
            ),
            params,
        ).mappings().all()
        return [
            schemas.BiradsRow(
                birads_code=str(r["birads_code"]),
                birads_description=str(r["birads_description"] or r["birads_code"]),
                study_count=int(r["study_count"] or 0),
                reported_count=int(r["reported_count"] or 0),
            )
            for r in rows
        ]

    def _options(self, sql: str) -> list[schemas.FilterOption]:
        rows = self.db.execute(text(sql)).mappings().all()
        return [schemas.FilterOption(id=row["id"], label=row["label"]) for row in rows]
