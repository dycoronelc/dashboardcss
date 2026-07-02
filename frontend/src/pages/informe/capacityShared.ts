import type { CapacitySummaryResponse } from "@/types/api";

export const RESOURCE_ADJUSTMENT_LIMIT = 20;

export function bottleneckLabel(code: string): string {
  const labels: Record<string, string> = {
    equipment: "Equipo",
    technologist: "Técnico",
    radiologist: "Radiólogo",
    none: "Sin cuello de botella",
  };
  return labels[code] ?? code;
}

export type ResourceCounts = {
  equipment: number;
  technologist: number;
  radiologist: number;
};

export function baselineResources(summary: CapacitySummaryResponse): ResourceCounts {
  return {
    equipment: summary.active_equipment_count,
    technologist: summary.active_technologist_count,
    radiologist: summary.active_radiologist_count,
  };
}

export function resourceAdjustments(
  baseline: ResourceCounts,
  current: ResourceCounts,
): ResourceCounts {
  return {
    equipment: current.equipment - baseline.equipment,
    technologist: current.technologist - baseline.technologist,
    radiologist: current.radiologist - baseline.radiologist,
  };
}

export function hasResourceChanges(
  baseline: ResourceCounts,
  current: ResourceCounts,
): boolean {
  return (
    current.equipment !== baseline.equipment ||
    current.technologist !== baseline.technologist ||
    current.radiologist !== baseline.radiologist
  );
}

export function buildModalityChartRows(display: CapacitySummaryResponse | undefined) {
  return (display?.by_modality ?? []).map((row) => ({
    modality: row.modality_name,
    real: row.performed_studies,
    instalada: Math.round(row.capacity_studies_installed),
    utilizacion: row.utilization_pct,
    cuello: bottleneckLabel(row.bottleneck),
  }));
}

export function buildResourceChartRows(display: CapacitySummaryResponse | undefined) {
  if (!display) return [];
  const rows = [
    { recurso: "Equipo", capacidad: display.capacity_studies_equipment },
    { recurso: "Técnico", capacidad: display.capacity_studies_technologist },
    { recurso: "Radiólogo", capacidad: display.capacity_studies_radiologist },
  ];
  const minCapacity = Math.min(...rows.map((r) => r.capacidad));
  return rows.map((r) => ({ ...r, isBottleneck: r.capacidad === minCapacity }));
}

export function findCriticalModality(display: CapacitySummaryResponse | undefined) {
  let top: { modality_name: string; utilization_pct: number } | null = null;
  for (const row of display?.by_modality ?? []) {
    if (row.utilization_pct == null) continue;
    if (!top || row.utilization_pct > top.utilization_pct) {
      top = { modality_name: row.modality_name, utilization_pct: row.utilization_pct };
    }
  }
  return top;
}

export function countOverCapacityModalities(display: CapacitySummaryResponse | undefined) {
  return (display?.by_modality ?? []).filter((row) => (row.utilization_pct ?? 0) > 100).length;
}
