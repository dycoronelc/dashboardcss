import { apiRequest, buildQuery } from "@/api/client";
import type {
  CapacityFiltersParams,
  CapacityFilterOptionsResponse,
  CapacityScenarioRequest,
  CapacityScenarioResponse,
  CapacitySummaryResponse,
} from "@/types/api";

function filtersQuery(f: CapacityFiltersParams): string {
  return buildQuery({
    month_from: f.month_from,
    month_to: f.month_to,
    ue_id: f.ue_id,
    modality_id: f.modality_id,
    shift_code: f.shift_code,
  });
}

export function fetchCapacityFilterOptions() {
  return apiRequest<CapacityFilterOptionsResponse>("/api/v1/capacity/filters/options");
}

export function fetchCapacitySummary(params: CapacityFiltersParams) {
  return apiRequest<CapacitySummaryResponse>(
    `/api/v1/capacity/summary${filtersQuery(params)}`,
  );
}

export function postCapacityScenario(
  params: CapacityFiltersParams,
  body: CapacityScenarioRequest,
) {
  return apiRequest<CapacityScenarioResponse>(
    `/api/v1/capacity/scenario${filtersQuery(params)}`,
    {
      method: "POST",
      body: JSON.stringify(body),
    },
  );
}
