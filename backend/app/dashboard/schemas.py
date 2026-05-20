from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class FilterOption(BaseModel):
    id: int | str
    label: str


class EtlLastRunInfo(BaseModel):
    run_id: str | None = None
    status: str | None = None
    finished_at: datetime | None = None


class FilterOptionsResponse(BaseModel):
    sites: list[FilterOption]
    modalities: list[FilterOption]
    patient_classes: list[FilterOption]
    studies: list[FilterOption]
    equipment: list[FilterOption]
    radiologists: list[FilterOption]
    technologists: list[FilterOption]
    status_groups: list[str]
    last_etl_run: EtlLastRunInfo | None = None


class SiteMetric(BaseModel):
    site_name: str
    performed_count: int
    reported_count: int = 0


class DashboardSummaryResponse(BaseModel):
    date_from: date
    date_to: date
    performed_count: int
    reported_count: int
    scheduled_count: int
    avg_report_tat_hours: float | None = None
    sla_compliance_pct: float | None = None
    addendum_rate_pct: float | None = None
    sites: list[SiteMetric] = Field(default_factory=list)


class DailyTrendPoint(BaseModel):
    metric_date: date
    performed_count: int
    reported_count: int
    scheduled_count: int = 0


class MonthlyTrendPoint(BaseModel):
    year: int
    month: int
    performed_count: int
    reported_count: int


class NamedCount(BaseModel):
    name: str
    count: int
    weight_sum: float | None = None
    suppressed: bool = False


class ModalityMetric(BaseModel):
    modality_name: str
    performed_count: int
    reported_count: int
    avg_report_tat_hours: float | None = None
    sla_compliance_pct: float | None = None


class TimelinessResponse(BaseModel):
    avg_report_tat_hours: float | None = None
    p50_report_tat_hours: float | None = None
    p75_report_tat_hours: float | None = None
    p90_report_tat_hours: float | None = None
    avg_agenda_wait_hours: float | None = None
    tat_buckets: list[NamedCount] = Field(default_factory=list)


class SlaComplianceRow(BaseModel):
    group_name: str
    within_sla_count: int
    outside_sla_count: int
    compliance_pct: float | None = None


class SlaComplianceResponse(BaseModel):
    overall_compliance_pct: float | None = None
    by_modality: list[SlaComplianceRow] = Field(default_factory=list)


class StaffProductivityRow(BaseModel):
    staff_id: int
    display_name: str
    study_count: int
    weight_sum: float | None = None
    avg_report_tat_hours: float | None = None
    suppressed: bool = False


class EquipmentUtilizationRow(BaseModel):
    equipment_name: str
    modality_name: str | None = None
    performed_count: int
    site_name: str | None = None


class AddendumsResponse(BaseModel):
    total_addendums: int
    reported_count: int
    addendum_rate_pct: float | None = None
    by_modality: list[NamedCount] = Field(default_factory=list)


class PendingAgeBucket(BaseModel):
    bucket: str
    count: int
