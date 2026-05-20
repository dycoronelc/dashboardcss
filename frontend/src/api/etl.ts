import { apiRequest, buildQuery } from "./client";
import type { EtlRun, EtlRunListResponse, EtlTriggerResponse } from "@/types/api";

export function fetchEtlRuns(limit = 20): Promise<EtlRunListResponse> {
  return apiRequest(`/api/v1/etl/runs${buildQuery({ limit })}`);
}

export function fetchEtlRun(runId: string): Promise<EtlRun> {
  return apiRequest(`/api/v1/etl/runs/${runId}`);
}

export function triggerEtl(
  lookbackDays?: number,
  asyncRun = false,
): Promise<EtlTriggerResponse> {
  return apiRequest(
    `/api/v1/etl/run${buildQuery({
      lookback_days: lookbackDays,
      async_run: asyncRun ? "true" : undefined,
    })}`,
    { method: "POST" },
  );
}
