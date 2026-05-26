from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.deps import can_use_staff_filters
from app.dashboard.filters import DashboardFilters
from app.models.auth import User
from app.dashboard import schemas


def _minutes_to_hours(value: Any) -> float | None:
    if value is None:
        return None
    return round(float(value) / 60.0, 2)


def _sla_pct(within: int | None, outside: int | None) -> float | None:
    within = int(within or 0)
    outside = int(outside or 0)
    total = within + outside
    if total == 0:
        return None
    return round(within * 100.0 / total, 1)


def _suppress_staff_rows(
    rows: list[schemas.StaffProductivityRow],
    min_size: int,
) -> list[schemas.StaffProductivityRow]:
    result: list[schemas.StaffProductivityRow] = []
    for row in rows:
        if row.study_count < min_size:
            result.append(
                row.model_copy(
                    update={
                        "display_name": "Suprimido (< umbral)",
                        "study_count": 0,
                        "weight_sum": None,
                        "avg_report_tat_hours": None,
                        "suppressed": True,
                    }
                )
            )
        else:
            result.append(row)
    return result


class DashboardService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()

    def get_filter_options(self, user: User) -> schemas.FilterOptionsResponse:
        sites = self._options(
            "SELECT site_id AS id, site_name AS label FROM analytics.dim_site WHERE is_active ORDER BY 2"
        )
        modalities = self._options(
            """
            SELECT modality_id AS id, modality_name AS label
            FROM analytics.dim_modality WHERE is_active ORDER BY 2
            """
        )
        patient_classes = self._options(
            """
            SELECT patient_class_id AS id, patient_class_name AS label
            FROM analytics.dim_patient_class ORDER BY 2
            """
        )
        studies = self._options(
            """
            SELECT study_id AS id, study_name AS label
            FROM analytics.dim_study WHERE is_active ORDER BY 2
            LIMIT 500
            """
        )
        equipment = self._options(
            """
            SELECT equipment_id AS id, COALESCE(equipment_name, equipment_code, 'Equipo') AS label
            FROM analytics.dim_equipment WHERE is_active ORDER BY 2
            """
        )
        if can_use_staff_filters(user):
            radiologists = self._options(
                """
                SELECT staff_id AS id, display_name AS label
                FROM analytics.dim_staff
                WHERE staff_type = 'RADIOLOGIST' AND is_active
                ORDER BY 2
                """
            )
            technologists = self._options(
                """
                SELECT staff_id AS id, display_name AS label
                FROM analytics.dim_staff
                WHERE staff_type = 'TECHNOLOGIST' AND is_active
                ORDER BY 2
                """
            )
        else:
            radiologists = []
            technologists = []
        status_groups = [
            r[0]
            for r in self.db.execute(
                text(
                    """
                    SELECT DISTINCT status_group FROM analytics.dim_status
                    ORDER BY 1
                    """
                )
            ).all()
        ]
        last_run = self.db.execute(
            text(
                """
                SELECT run_id::text, status, finished_at
                FROM etl.etl_runs
                WHERE status IN ('SUCCESS', 'PARTIAL')
                ORDER BY finished_at DESC NULLS LAST
                LIMIT 1
                """
            )
        ).mappings().first()

        etl_info = None
        if last_run:
            etl_info = schemas.EtlLastRunInfo(
                run_id=last_run["run_id"],
                status=last_run["status"],
                finished_at=last_run["finished_at"],
            )

        return schemas.FilterOptionsResponse(
            sites=sites,
            modalities=modalities,
            patient_classes=patient_classes,
            studies=studies,
            equipment=equipment,
            radiologists=radiologists,
            technologists=technologists,
            status_groups=status_groups,
            last_etl_run=etl_info,
        )

    def _options(self, sql: str) -> list[schemas.FilterOption]:
        rows = self.db.execute(text(sql)).mappings().all()
        return [schemas.FilterOption(id=row["id"], label=row["label"]) for row in rows]

    def get_summary(self, filters: DashboardFilters) -> schemas.DashboardSummaryResponse:
        if filters.uses_fact_table():
            return self._summary_from_fact(filters)

        agg_where, params = filters.agg_where_clauses()
        row = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(SUM(a.performed_count), 0) AS performed_count,
                  COALESCE(SUM(a.reported_count), 0) AS reported_count,
                  COALESCE(SUM(a.scheduled_count), 0) AS scheduled_count,
                  COALESCE(SUM(a.addendum_count), 0) AS addendum_count,
                  COALESCE(SUM(a.within_sla_count), 0) AS within_sla_count,
                  COALESCE(SUM(a.outside_sla_count), 0) AS outside_sla_count,
                  AVG(a.avg_report_tat_minutes) AS avg_report_tat_minutes
                FROM analytics.agg_daily_operations a
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                """
            ),
            params,
        ).mappings().one()

        sites = self.db.execute(
            text(
                f"""
                SELECT s.site_name,
                       COALESCE(SUM(a.performed_count), 0) AS performed_count,
                       COALESCE(SUM(a.reported_count), 0) AS reported_count
                FROM analytics.agg_daily_operations a
                JOIN analytics.dim_site s ON s.site_id = a.site_id
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                GROUP BY s.site_id, s.site_name
                ORDER BY performed_count DESC
                """
            ),
            params,
        ).mappings().all()

        reported = int(row["reported_count"])
        addendums = int(row["addendum_count"])
        return schemas.DashboardSummaryResponse(
            date_from=filters.date_from,
            date_to=filters.date_to,
            performed_count=int(row["performed_count"]),
            reported_count=reported,
            scheduled_count=int(row["scheduled_count"]),
            avg_report_tat_hours=_minutes_to_hours(row["avg_report_tat_minutes"]),
            sla_compliance_pct=_sla_pct(row["within_sla_count"], row["outside_sla_count"]),
            addendum_rate_pct=round(addendums * 100.0 / reported, 1) if reported else None,
            sites=[schemas.SiteMetric(**s) for s in sites],
        )

    def _summary_from_fact(self, filters: DashboardFilters) -> schemas.DashboardSummaryResponse:
        fact_where, params = filters.fact_where_clauses()
        row = self.db.execute(
            text(
                f"""
                SELECT
                  COUNT(*) FILTER (WHERE f.performed_at IS NOT NULL) AS performed_count,
                  COUNT(*) FILTER (WHERE f.approved_at IS NOT NULL) AS reported_count,
                  COUNT(*) FILTER (WHERE f.scheduled_for_at IS NOT NULL) AS scheduled_count,
                  COALESCE(SUM(f.addendum_count), 0) AS addendum_count,
                  COUNT(*) FILTER (WHERE f.within_sla IS TRUE) AS within_sla_count,
                  COUNT(*) FILTER (WHERE f.within_sla IS FALSE) AS outside_sla_count,
                  AVG(f.report_turnaround_minutes) AS avg_report_tat_minutes
                FROM analytics.fact_imaging_study f
                LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                WHERE (f.performed_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                {fact_where}
                """
            ),
            params,
        ).mappings().one()

        sites = self.db.execute(
            text(
                f"""
                SELECT s.site_name,
                       COUNT(*) FILTER (WHERE f.performed_at IS NOT NULL) AS performed_count,
                       COUNT(*) FILTER (WHERE f.approved_at IS NOT NULL) AS reported_count
                FROM analytics.fact_imaging_study f
                JOIN analytics.dim_site s ON s.site_id = f.site_id
                LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                WHERE (f.performed_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                {fact_where}
                GROUP BY s.site_id, s.site_name
                ORDER BY performed_count DESC
                """
            ),
            params,
        ).mappings().all()

        reported = int(row["reported_count"])
        addendums = int(row["addendum_count"])
        return schemas.DashboardSummaryResponse(
            date_from=filters.date_from,
            date_to=filters.date_to,
            performed_count=int(row["performed_count"]),
            reported_count=reported,
            scheduled_count=int(row["scheduled_count"]),
            avg_report_tat_hours=_minutes_to_hours(row["avg_report_tat_minutes"]),
            sla_compliance_pct=_sla_pct(row["within_sla_count"], row["outside_sla_count"]),
            addendum_rate_pct=round(addendums * 100.0 / reported, 1) if reported else None,
            sites=[schemas.SiteMetric(**s) for s in sites],
        )

    def get_trends_daily(self, filters: DashboardFilters) -> list[schemas.DailyTrendPoint]:
        if filters.uses_fact_table():
            fact_where, params = filters.fact_where_clauses()
            rows = self.db.execute(
                text(
                    f"""
                    SELECT
                      (f.performed_at AT TIME ZONE 'UTC')::date AS metric_date,
                      COUNT(*) FILTER (WHERE f.performed_at IS NOT NULL) AS performed_count,
                      COUNT(*) FILTER (WHERE f.approved_at IS NOT NULL) AS reported_count,
                      COUNT(*) FILTER (WHERE f.scheduled_for_at IS NOT NULL) AS scheduled_count
                    FROM analytics.fact_imaging_study f
                    LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                    WHERE (f.performed_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                    {fact_where}
                    GROUP BY 1
                    ORDER BY 1
                    """
                ),
                params,
            ).mappings().all()
        else:
            agg_where, params = filters.agg_where_clauses()
            rows = self.db.execute(
                text(
                    f"""
                    SELECT
                      a.metric_date,
                      COALESCE(SUM(a.performed_count), 0) AS performed_count,
                      COALESCE(SUM(a.reported_count), 0) AS reported_count,
                      COALESCE(SUM(a.scheduled_count), 0) AS scheduled_count
                    FROM analytics.agg_daily_operations a
                    WHERE a.metric_date BETWEEN :date_from AND :date_to
                    {agg_where}
                    GROUP BY a.metric_date
                    ORDER BY a.metric_date
                    """
                ),
                params,
            ).mappings().all()
        return [schemas.DailyTrendPoint(**r) for r in rows]

    def get_trends_monthly(self, filters: DashboardFilters) -> list[schemas.MonthlyTrendPoint]:
        agg_where, params = filters.agg_where_clauses()
        rows = self.db.execute(
            text(
                f"""
                SELECT
                  EXTRACT(YEAR FROM a.metric_date)::int AS year,
                  EXTRACT(MONTH FROM a.metric_date)::int AS month,
                  COALESCE(SUM(a.performed_count), 0) AS performed_count,
                  COALESCE(SUM(a.reported_count), 0) AS reported_count
                FROM analytics.agg_daily_operations a
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                GROUP BY 1, 2
                ORDER BY 1, 2
                """
            ),
            params,
        ).mappings().all()
        return [schemas.MonthlyTrendPoint(**r) for r in rows]

    def get_modalities(self, filters: DashboardFilters) -> list[schemas.ModalityMetric]:
        agg_where, params = filters.agg_where_clauses()
        rows = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(m.modality_name, 'Sin modalidad') AS modality_name,
                  COALESCE(SUM(a.performed_count), 0) AS performed_count,
                  COALESCE(SUM(a.reported_count), 0) AS reported_count,
                  AVG(a.avg_report_tat_minutes) AS avg_report_tat_minutes,
                  COALESCE(SUM(a.within_sla_count), 0) AS within_sla_count,
                  COALESCE(SUM(a.outside_sla_count), 0) AS outside_sla_count
                FROM analytics.agg_daily_operations a
                LEFT JOIN analytics.dim_modality m ON m.modality_id = a.modality_id
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                GROUP BY m.modality_id, m.modality_name
                ORDER BY performed_count DESC
                """
            ),
            params,
        ).mappings().all()
        return [
            schemas.ModalityMetric(
                modality_name=r["modality_name"],
                performed_count=int(r["performed_count"]),
                reported_count=int(r["reported_count"]),
                avg_report_tat_hours=_minutes_to_hours(r["avg_report_tat_minutes"]),
                sla_compliance_pct=_sla_pct(r["within_sla_count"], r["outside_sla_count"]),
            )
            for r in rows
        ]

    def get_sites(self, filters: DashboardFilters) -> list[schemas.SiteMetric]:
        summary = self.get_summary(filters)
        return summary.sites

    def get_timeliness(self, filters: DashboardFilters) -> schemas.TimelinessResponse:
        fact_where, params = filters.fact_where_clauses()
        stats = self.db.execute(
            text(
                f"""
                SELECT
                  AVG(f.report_turnaround_minutes) AS avg_tat,
                  PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.report_turnaround_minutes) AS p50,
                  PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY f.report_turnaround_minutes) AS p75,
                  PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY f.report_turnaround_minutes) AS p90,
                  AVG(f.agenda_wait_minutes) AS avg_agenda
                FROM analytics.fact_imaging_study f
                LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                WHERE (f.performed_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                {fact_where}
                """
            ),
            params,
        ).mappings().one()

        buckets = self.db.execute(
            text(
                f"""
                SELECT bucket, COUNT(*) AS count FROM (
                  SELECT CASE
                    WHEN f.report_turnaround_minutes < 360 THEN '<6h'
                    WHEN f.report_turnaround_minutes < 720 THEN '6-12h'
                    WHEN f.report_turnaround_minutes < 1440 THEN '12-24h'
                    WHEN f.report_turnaround_minutes < 2880 THEN '24-48h'
                    ELSE '>48h'
                  END AS bucket
                  FROM analytics.fact_imaging_study f
                  LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                  WHERE f.report_turnaround_minutes IS NOT NULL
                    AND (f.performed_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                    {fact_where}
                ) sub
                GROUP BY bucket
                ORDER BY CASE bucket
                  WHEN '<6h' THEN 1 WHEN '6-12h' THEN 2 WHEN '12-24h' THEN 3
                  WHEN '24-48h' THEN 4 ELSE 5 END
                """
            ),
            params,
        ).mappings().all()

        return schemas.TimelinessResponse(
            avg_report_tat_hours=_minutes_to_hours(stats["avg_tat"]),
            p50_report_tat_hours=_minutes_to_hours(stats["p50"]),
            p75_report_tat_hours=_minutes_to_hours(stats["p75"]),
            p90_report_tat_hours=_minutes_to_hours(stats["p90"]),
            avg_agenda_wait_hours=_minutes_to_hours(stats["avg_agenda"]),
            tat_buckets=[schemas.NamedCount(name=b["bucket"], count=int(b["count"])) for b in buckets],
        )

    def get_sla_compliance(self, filters: DashboardFilters) -> schemas.SlaComplianceResponse:
        agg_where, params = filters.agg_where_clauses()
        overall = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(SUM(a.within_sla_count), 0) AS within_sla_count,
                  COALESCE(SUM(a.outside_sla_count), 0) AS outside_sla_count
                FROM analytics.agg_daily_operations a
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                """
            ),
            params,
        ).mappings().one()

        by_mod = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(m.modality_name, 'Sin modalidad') AS group_name,
                  COALESCE(SUM(a.within_sla_count), 0) AS within_sla_count,
                  COALESCE(SUM(a.outside_sla_count), 0) AS outside_sla_count
                FROM analytics.agg_daily_operations a
                LEFT JOIN analytics.dim_modality m ON m.modality_id = a.modality_id
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                GROUP BY m.modality_id, m.modality_name
                ORDER BY group_name
                """
            ),
            params,
        ).mappings().all()

        rows = [
            schemas.SlaComplianceRow(
                group_name=r["group_name"],
                within_sla_count=int(r["within_sla_count"]),
                outside_sla_count=int(r["outside_sla_count"]),
                compliance_pct=_sla_pct(r["within_sla_count"], r["outside_sla_count"]),
            )
            for r in by_mod
        ]
        return schemas.SlaComplianceResponse(
            overall_compliance_pct=_sla_pct(overall["within_sla_count"], overall["outside_sla_count"]),
            by_modality=rows,
        )

    def get_productivity_radiologists(
        self,
        filters: DashboardFilters,
    ) -> list[schemas.StaffProductivityRow]:
        fact_where, params = filters.fact_where_clauses()
        rows = self.db.execute(
            text(
                f"""
                SELECT
                  st.staff_id,
                  st.display_name,
                  COUNT(*) AS study_count,
                  COALESCE(SUM(f.procedure_weight), 0) AS weight_sum,
                  AVG(f.report_turnaround_minutes) AS avg_tat
                FROM analytics.fact_imaging_study f
                JOIN analytics.dim_staff st ON st.staff_id = f.radiologist_id
                LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                WHERE f.approved_at IS NOT NULL
                  AND (f.approved_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                  AND st.staff_type = 'RADIOLOGIST'
                  {fact_where}
                GROUP BY st.staff_id, st.display_name
                ORDER BY study_count DESC
                """
            ),
            params,
        ).mappings().all()

        items = [
            schemas.StaffProductivityRow(
                staff_id=int(r["staff_id"]),
                display_name=r["display_name"] or "Sin nombre",
                study_count=int(r["study_count"]),
                weight_sum=float(r["weight_sum"]) if r["weight_sum"] else None,
                avg_report_tat_hours=_minutes_to_hours(r["avg_tat"]),
            )
            for r in rows
        ]
        return _suppress_staff_rows(items, self.settings.min_group_size)

    def get_productivity_technologists(
        self,
        filters: DashboardFilters,
    ) -> list[schemas.StaffProductivityRow]:
        fact_where, params = filters.fact_where_clauses()
        rows = self.db.execute(
            text(
                f"""
                SELECT
                  st.staff_id,
                  st.display_name,
                  COUNT(*) AS study_count,
                  COALESCE(SUM(f.procedure_weight), 0) AS weight_sum,
                  AVG(f.report_turnaround_minutes) AS avg_tat
                FROM analytics.fact_imaging_study f
                JOIN analytics.dim_staff st ON st.staff_id = f.technologist_id
                LEFT JOIN analytics.dim_status ds ON ds.status_id = f.status_id
                WHERE f.performed_at IS NOT NULL
                  AND (f.performed_at AT TIME ZONE 'UTC')::date BETWEEN :date_from AND :date_to
                  AND st.staff_type = 'TECHNOLOGIST'
                  {fact_where}
                GROUP BY st.staff_id, st.display_name
                ORDER BY study_count DESC
                """
            ),
            params,
        ).mappings().all()

        items = [
            schemas.StaffProductivityRow(
                staff_id=int(r["staff_id"]),
                display_name=r["display_name"] or "Sin nombre",
                study_count=int(r["study_count"]),
                weight_sum=float(r["weight_sum"]) if r["weight_sum"] else None,
                avg_report_tat_hours=_minutes_to_hours(r["avg_tat"]),
            )
            for r in rows
        ]
        return _suppress_staff_rows(items, self.settings.min_group_size)

    def get_equipment_utilization(
        self,
        filters: DashboardFilters,
    ) -> list[schemas.EquipmentUtilizationRow]:
        agg_where, params = filters.agg_where_clauses()
        rows = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(eq.equipment_name, eq.equipment_code, 'Sin equipo') AS equipment_name,
                  m.modality_name,
                  s.site_name,
                  COALESCE(SUM(a.performed_count), 0) AS performed_count
                FROM analytics.agg_daily_operations a
                LEFT JOIN analytics.dim_equipment eq ON eq.equipment_id = a.equipment_id
                LEFT JOIN analytics.dim_modality m ON m.modality_id = a.modality_id
                JOIN analytics.dim_site s ON s.site_id = a.site_id
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                GROUP BY eq.equipment_id, eq.equipment_name, eq.equipment_code,
                         m.modality_name, s.site_name
                HAVING COALESCE(SUM(a.performed_count), 0) > 0
                ORDER BY performed_count DESC
                """
            ),
            params,
        ).mappings().all()
        return [schemas.EquipmentUtilizationRow(**r) for r in rows]

    def get_addendums(self, filters: DashboardFilters) -> schemas.AddendumsResponse:
        agg_where, params = filters.agg_where_clauses()
        totals = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(SUM(a.addendum_count), 0) AS total_addendums,
                  COALESCE(SUM(a.reported_count), 0) AS reported_count
                FROM analytics.agg_daily_operations a
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                """
            ),
            params,
        ).mappings().one()

        by_mod = self.db.execute(
            text(
                f"""
                SELECT
                  COALESCE(m.modality_name, 'Sin modalidad') AS name,
                  COALESCE(SUM(a.addendum_count), 0) AS count
                FROM analytics.agg_daily_operations a
                LEFT JOIN analytics.dim_modality m ON m.modality_id = a.modality_id
                WHERE a.metric_date BETWEEN :date_from AND :date_to
                {agg_where}
                GROUP BY m.modality_id, m.modality_name
                HAVING COALESCE(SUM(a.addendum_count), 0) > 0
                ORDER BY count DESC
                """
            ),
            params,
        ).mappings().all()

        reported = int(totals["reported_count"])
        total_add = int(totals["total_addendums"])
        return schemas.AddendumsResponse(
            total_addendums=total_add,
            reported_count=reported,
            addendum_rate_pct=round(total_add * 100.0 / reported, 1) if reported else None,
            by_modality=[schemas.NamedCount(name=r["name"], count=int(r["count"])) for r in by_mod],
        )
