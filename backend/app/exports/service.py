from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.dashboard.filters import DashboardFilters
from app.dashboard.service import DashboardService
from app.exports.csv_utils import to_csv

EXPORT_REPORTS = frozenset(
    {
        "summary",
        "trends-daily",
        "trends-monthly",
        "modalities",
        "sites",
        "timeliness",
        "sla-compliance",
        "productivity-radiologists",
        "productivity-technologists",
        "equipment-utilization",
        "addendums",
    }
)


class ExportService:
    def __init__(self, db: Session) -> None:
        self._dashboard = DashboardService(db)

    def build_csv(self, report: str, filters: DashboardFilters) -> tuple[str, str]:
        if report not in EXPORT_REPORTS:
            raise ValueError(f"Reporte no soportado: {report}")

        filename = f"radiologia_{report}_{filters.date_from}_{filters.date_to}.csv"

        if report == "summary":
            data = self._dashboard.get_summary(filters)
            headers = [
                "date_from",
                "date_to",
                "performed_count",
                "reported_count",
                "scheduled_count",
                "avg_report_tat_hours",
                "sla_compliance_pct",
                "addendum_rate_pct",
            ]
            rows = [
                [
                    data.date_from,
                    data.date_to,
                    data.performed_count,
                    data.reported_count,
                    data.scheduled_count,
                    data.avg_report_tat_hours,
                    data.sla_compliance_pct,
                    data.addendum_rate_pct,
                ]
            ]
            content = to_csv(headers, rows)
            if data.sites:
                headers_sites = ["site_name", "performed_count", "reported_count"]
                site_rows = [
                    [s.site_name, s.performed_count, s.reported_count] for s in data.sites
                ]
                content += "\n" + to_csv(headers_sites, site_rows)
            return content, filename

        elif report == "trends-daily":
            points = self._dashboard.get_trends_daily(filters)
            headers = ["metric_date", "performed_count", "reported_count", "scheduled_count"]
            rows = [
                [p.metric_date, p.performed_count, p.reported_count, p.scheduled_count]
                for p in points
            ]

        elif report == "trends-monthly":
            points = self._dashboard.get_trends_monthly(filters)
            headers = ["year", "month", "performed_count", "reported_count"]
            rows = [[p.year, p.month, p.performed_count, p.reported_count] for p in points]

        elif report == "modalities":
            items = self._dashboard.get_modalities(filters)
            headers = [
                "modality_name",
                "performed_count",
                "reported_count",
                "avg_report_tat_hours",
                "sla_compliance_pct",
            ]
            rows = [
                [
                    m.modality_name,
                    m.performed_count,
                    m.reported_count,
                    m.avg_report_tat_hours,
                    m.sla_compliance_pct,
                ]
                for m in items
            ]

        elif report == "sites":
            items = self._dashboard.get_sites(filters)
            headers = ["site_name", "performed_count", "reported_count"]
            rows = [[s.site_name, s.performed_count, s.reported_count] for s in items]

        elif report == "timeliness":
            data = self._dashboard.get_timeliness(filters)
            headers = ["metric", "value_hours"]
            rows: list[list[Any]] = [
                ["avg_report_tat_hours", data.avg_report_tat_hours],
                ["p50_report_tat_hours", data.p50_report_tat_hours],
                ["p75_report_tat_hours", data.p75_report_tat_hours],
                ["p90_report_tat_hours", data.p90_report_tat_hours],
                ["avg_agenda_wait_hours", data.avg_agenda_wait_hours],
            ]
            bucket_headers = ["bucket", "count"]
            bucket_rows = [[b.name, b.count] for b in data.tat_buckets]
            content = to_csv(headers, rows) + "\n" + to_csv(bucket_headers, bucket_rows)
            return content, filename

        elif report == "sla-compliance":
            data = self._dashboard.get_sla_compliance(filters)
            headers = ["group_name", "within_sla_count", "outside_sla_count", "compliance_pct"]
            rows = [
                [r.group_name, r.within_sla_count, r.outside_sla_count, r.compliance_pct]
                for r in data.by_modality
            ]
            summary_headers = ["overall_compliance_pct"]
            summary_rows = [[data.overall_compliance_pct]]
            content = to_csv(summary_headers, summary_rows) + "\n" + to_csv(headers, rows)
            return content, filename

        elif report == "productivity-radiologists":
            items = self._dashboard.get_productivity_radiologists(filters)
            headers = [
                "display_name",
                "study_count",
                "weight_sum",
                "avg_report_tat_hours",
                "suppressed",
            ]
            rows = [
                [
                    r.display_name,
                    r.study_count,
                    r.weight_sum,
                    r.avg_report_tat_hours,
                    r.suppressed,
                ]
                for r in items
            ]

        elif report == "productivity-technologists":
            items = self._dashboard.get_productivity_technologists(filters)
            headers = [
                "display_name",
                "study_count",
                "weight_sum",
                "avg_report_tat_hours",
                "suppressed",
            ]
            rows = [
                [
                    r.display_name,
                    r.study_count,
                    r.weight_sum,
                    r.avg_report_tat_hours,
                    r.suppressed,
                ]
                for r in items
            ]

        elif report == "equipment-utilization":
            items = self._dashboard.get_equipment_utilization(filters)
            headers = ["equipment_name", "modality_name", "performed_count", "site_name"]
            rows = [
                [r.equipment_name, r.modality_name, r.performed_count, r.site_name] for r in items
            ]

        else:  # addendums
            data = self._dashboard.get_addendums(filters)
            headers = ["total_addendums", "reported_count", "addendum_rate_pct"]
            rows = [[data.total_addendums, data.reported_count, data.addendum_rate_pct]]
            mod_headers = ["modality", "count"]
            mod_rows = [[m.name, m.count] for m in data.by_modality]
            content = to_csv(headers, rows) + "\n" + to_csv(mod_headers, mod_rows)
            return content, filename

        content = to_csv(headers, rows)
        return content, filename
