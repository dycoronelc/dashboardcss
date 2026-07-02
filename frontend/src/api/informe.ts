import { apiRequest, buildQuery } from "@/api/client";
import type { CapacityFiltersParams } from "@/types/api";

function filtersQuery(f: CapacityFiltersParams): string {
  return buildQuery({
    month_from: f.month_from,
    month_to: f.month_to,
    ue_id: f.ue_id,
    modality_id: f.modality_id,
    shift_code: f.shift_code,
  });
}

export type InformeFilterOptions = {
  executing_units: { id: number | string; label: string }[];
  modalities: { id: number | string; label: string }[];
  shifts: { id: number | string; label: string }[];
};

export type SeriesPoint = { label: string; value: number; value2?: number | null };

export type RadiologistPointsRow = {
  radiologist_label: string;
  study_count: number;
  points_sum: number;
};

export type ProductividadPuntosSummary = {
  total_studies: number;
  total_points: number;
  radiologist_count: number;
  by_month: SeriesPoint[];
  top_radiologists: { name: string; value: number | null; secondary?: string | null }[];
  radiologists: RadiologistPointsRow[];
};

export type TiemposMamasSummary = {
  avg_agenda_days: number | null;
  avg_informe_days: number | null;
  avg_total_days: number | null;
  productivity_count: number;
  by_type: { name: string; value: number | null; secondary?: string | null }[];
};

export type RfmRow = {
  procedure_code: string;
  procedure_name: string;
  top_ue_name?: string | null;
  top_ue_order_count?: number | null;
  order_count: number;
  points_sum: number;
  r_score: number;
  f_score: number;
  m_score: number;
  combined_score: number;
  rfm_code: string;
};

export type RfmSummary = {
  procedure_count: number;
  avg_combined_score: number | null;
  top_procedures: RfmRow[];
  score_distribution: SeriesPoint[];
};

export type RfmRadiologistRow = {
  radiologist_label: string;
  study_count: number;
  points_sum: number;
  avg_points_per_study: number;
  last_report_date: string | null;
  r_score: number;
  f_score: number;
  m_score: number;
  combined_score: number;
  rfm_code: string;
};

export type RfmRadiologistSummary = {
  radiologist_count: number;
  avg_combined_score: number | null;
  top_radiologists: RfmRadiologistRow[];
  score_distribution: SeriesPoint[];
};

export type TurnosSummary = {
  total_studies: number;
  total_points: number;
  by_shift: SeriesPoint[];
  by_modality: SeriesPoint[];
};

export type LunitBandRow = {
  band_type: string;
  band_label: string;
  performed_count: number;
  reported_count: number;
  avg_report_days?: number | null;
  high_risk_count?: number | null;
};

export type BiradsRow = {
  birads_code: string;
  birads_description: string;
  study_count: number;
  reported_count: number;
};

export type MamasClinicaSummary = {
  total_performed: number;
  total_reported: number;
  lunit_with_ia_count: number;
  avg_report_days: number | null;
  suspicious_birads_count: number;
  lunit_bands: LunitBandRow[];
  densidad_bands: LunitBandRow[];
  birads: BiradsRow[];
  by_month: SeriesPoint[];
};

export type TuberculosisClinicaSummary = {
  total_performed: number;
  total_reported: number;
  high_risk_tb_count: number;
  lunit_bands: LunitBandRow[];
  fibrosis_bands: LunitBandRow[];
  nodulos_bands: LunitBandRow[];
  tb_bands: LunitBandRow[];
};

export function fetchInformeFilterOptions() {
  return apiRequest<InformeFilterOptions>("/api/v1/informe/filters/options");
}

export function fetchProductividadPuntos(params: CapacityFiltersParams) {
  return apiRequest<ProductividadPuntosSummary>(
    `/api/v1/informe/productividad-puntos/summary${filtersQuery(params)}`,
  );
}

export function fetchTiemposMamas(params: CapacityFiltersParams) {
  return apiRequest<TiemposMamasSummary>(
    `/api/v1/informe/tiempos-mamas/summary${filtersQuery(params)}`,
  );
}

export function fetchRfm(params: CapacityFiltersParams) {
  return apiRequest<RfmSummary>(`/api/v1/informe/rfm/summary${filtersQuery(params)}`);
}

export function fetchRfmRadiologists(params: CapacityFiltersParams) {
  return apiRequest<RfmRadiologistSummary>(
    `/api/v1/informe/rfm/radiologists/summary${filtersQuery(params)}`,
  );
}

export function fetchTurnos(params: CapacityFiltersParams) {
  return apiRequest<TurnosSummary>(`/api/v1/informe/turnos/summary${filtersQuery(params)}`);
}

export function fetchMamas(params: CapacityFiltersParams) {
  return apiRequest<MamasClinicaSummary>(`/api/v1/informe/mamas/summary${filtersQuery(params)}`);
}

export function fetchTuberculosis(params: CapacityFiltersParams) {
  return apiRequest<TuberculosisClinicaSummary>(
    `/api/v1/informe/tuberculosis/summary${filtersQuery(params)}`,
  );
}
