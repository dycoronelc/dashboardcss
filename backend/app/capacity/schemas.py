from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class FilterOption(BaseModel):
    id: int | str
    label: str


class CapacityFilterOptionsResponse(BaseModel):
    executing_units: list[FilterOption]
    modalities: list[FilterOption]
    shifts: list[FilterOption]
    productivity_bands: list[str]


class CapacityModalityRow(BaseModel):
    modality_id: int
    modality_name: str
    norm_code: str | None
    performed_studies: int
    performed_points: Decimal
    capacity_studies_equipment: float
    capacity_studies_technologist: float
    capacity_studies_radiologist: float
    capacity_studies_installed: float
    utilization_pct: float | None
    bottleneck: str


class CapacitySummaryResponse(BaseModel):
    month_from: str
    month_to: str
    ue_id: int | None = None
    ue_name: str | None = None
    shift_code: str | None = None
    performed_studies: int
    performed_points: Decimal
    capacity_studies_equipment: float
    capacity_studies_technologist: float
    capacity_studies_radiologist: float
    capacity_studies_installed: float
    utilization_pct: float | None
    gap_studies: float
    productivity_band: str | None
    bottleneck: str
    active_equipment_count: int
    active_technologist_count: int
    active_radiologist_count: int
    capacity_factor: float
    shift_hours: float
    by_modality: list[CapacityModalityRow]


class CapacityScenarioRequest(BaseModel):
    month_from: str | None = None
    month_to: str | None = None
    ue_id: int | None = None
    modality_id: int | None = None
    shift_code: str | None = Field(default=None, max_length=20)
    equipment_adjustment: int = 0
    technologist_adjustment: int = 0
    radiologist_adjustment: int = 0


class CapacityScenarioResponse(BaseModel):
    baseline: CapacitySummaryResponse
    scenario: CapacitySummaryResponse
    equipment_adjustment: int
    technologist_adjustment: int
    radiologist_adjustment: int
