from __future__ import annotations

from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class FilterOption(BaseModel):
    id: int | str
    label: str


class InformeFilterOptionsResponse(BaseModel):
    executing_units: list[FilterOption]
    modalities: list[FilterOption]
    shifts: list[FilterOption]


class NamedMetric(BaseModel):
    name: str
    value: float | int | Decimal | None
    secondary: str | None = None


class SeriesPoint(BaseModel):
    label: str
    value: float
    value2: float | None = None


class RadiologistPointsRow(BaseModel):
    radiologist_label: str
    study_count: int
    points_sum: Decimal


class ProductividadPuntosSummary(BaseModel):
    total_studies: int
    total_points: Decimal
    radiologist_count: int
    by_month: list[SeriesPoint]
    top_radiologists: list[NamedMetric]
    radiologists: list[RadiologistPointsRow]


class TiemposMamasSummary(BaseModel):
    avg_agenda_days: float | None
    avg_informe_days: float | None
    avg_total_days: float | None
    productivity_count: int
    by_type: list[NamedMetric]


class RfmRow(BaseModel):
    procedure_code: str
    procedure_name: str
    top_ue_name: str | None = None
    top_ue_order_count: int | None = None
    order_count: int
    points_sum: Decimal
    r_score: int
    f_score: int
    m_score: int
    combined_score: float
    rfm_code: str


class RfmSummary(BaseModel):
    procedure_count: int
    avg_combined_score: float | None
    top_procedures: list[RfmRow]
    score_distribution: list[SeriesPoint]


class RfmRadiologistRow(BaseModel):
    radiologist_label: str
    study_count: int
    points_sum: Decimal
    avg_points_per_study: float
    last_report_date: date | None
    r_score: int
    f_score: int
    m_score: int
    combined_score: float
    rfm_code: str


class RfmRadiologistSummary(BaseModel):
    radiologist_count: int
    avg_combined_score: float | None
    top_radiologists: list[RfmRadiologistRow]
    score_distribution: list[SeriesPoint]


class TurnosSummary(BaseModel):
    total_studies: int
    total_points: Decimal
    by_shift: list[SeriesPoint]
    by_modality: list[SeriesPoint]


class LunitBandRow(BaseModel):
    band_type: str
    band_label: str
    performed_count: int
    reported_count: int
    avg_report_days: float | None = None
    high_risk_count: int | None = None


class BiradsRow(BaseModel):
    birads_code: str
    birads_description: str
    study_count: int
    reported_count: int


class MamasClinicaSummary(BaseModel):
    total_performed: int
    total_reported: int
    lunit_with_ia_count: int
    avg_report_days: float | None
    suspicious_birads_count: int
    lunit_bands: list[LunitBandRow]
    densidad_bands: list[LunitBandRow]
    birads: list[BiradsRow]
    by_month: list[SeriesPoint]


class TuberculosisClinicaSummary(BaseModel):
    total_performed: int
    total_reported: int
    high_risk_tb_count: int
    lunit_bands: list[LunitBandRow]
    fibrosis_bands: list[LunitBandRow]
    nodulos_bands: list[LunitBandRow]
    tb_bands: list[LunitBandRow]
