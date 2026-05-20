import { apiRequest, buildQuery } from "./client";
import type {
  AddendumsResponse,
  DailyTrendPoint,
  DashboardFiltersParams,
  DashboardSummary,
  EquipmentUtilizationRow,
  FilterOptionsResponse,
  ModalityMetric,
  MonthlyTrendPoint,
  SiteMetric,
  SlaComplianceResponse,
  StaffProductivityRow,
  TimelinessResponse,
} from "@/types/api";

function filtersQuery(f: DashboardFiltersParams): string {
  return buildQuery({
    date_from: f.date_from,
    date_to: f.date_to,
    site_id: f.site_id,
    modality_id: f.modality_id,
    patient_class_id: f.patient_class_id,
    study_id: f.study_id,
    equipment_id: f.equipment_id,
    radiologist_id: f.radiologist_id,
    technologist_id: f.technologist_id,
    status_group: f.status_group,
  });
}

export function fetchFilterOptions(): Promise<FilterOptionsResponse> {
  return apiRequest("/api/v1/dashboard/filters/options");
}

export function fetchSummary(f: DashboardFiltersParams): Promise<DashboardSummary> {
  return apiRequest(`/api/v1/dashboard/summary${filtersQuery(f)}`);
}

export function fetchTrendsDaily(f: DashboardFiltersParams): Promise<DailyTrendPoint[]> {
  return apiRequest(`/api/v1/dashboard/trends/daily${filtersQuery(f)}`);
}

export function fetchTrendsMonthly(f: DashboardFiltersParams): Promise<MonthlyTrendPoint[]> {
  return apiRequest(`/api/v1/dashboard/trends/monthly${filtersQuery(f)}`);
}

export function fetchModalities(f: DashboardFiltersParams): Promise<ModalityMetric[]> {
  return apiRequest(`/api/v1/dashboard/modalities${filtersQuery(f)}`);
}

export function fetchSites(f: DashboardFiltersParams): Promise<SiteMetric[]> {
  return apiRequest(`/api/v1/dashboard/sites${filtersQuery(f)}`);
}

export function fetchTimeliness(f: DashboardFiltersParams): Promise<TimelinessResponse> {
  return apiRequest(`/api/v1/dashboard/timeliness${filtersQuery(f)}`);
}

export function fetchSlaCompliance(f: DashboardFiltersParams): Promise<SlaComplianceResponse> {
  return apiRequest(`/api/v1/dashboard/sla-compliance${filtersQuery(f)}`);
}

export function fetchProductivityRadiologists(
  f: DashboardFiltersParams,
): Promise<StaffProductivityRow[]> {
  return apiRequest(`/api/v1/dashboard/productivity/radiologists${filtersQuery(f)}`);
}

export function fetchProductivityTechnologists(
  f: DashboardFiltersParams,
): Promise<StaffProductivityRow[]> {
  return apiRequest(`/api/v1/dashboard/productivity/technologists${filtersQuery(f)}`);
}

export function fetchEquipmentUtilization(
  f: DashboardFiltersParams,
): Promise<EquipmentUtilizationRow[]> {
  return apiRequest(`/api/v1/dashboard/equipment-utilization${filtersQuery(f)}`);
}

export function fetchAddendums(f: DashboardFiltersParams): Promise<AddendumsResponse> {
  return apiRequest(`/api/v1/dashboard/addendums${filtersQuery(f)}`);
}
