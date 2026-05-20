import { buildQuery, getStoredToken, getApiBase } from "./client";
import type { DashboardFiltersParams } from "@/types/api";

export type ExportReport =
  | "summary"
  | "trends-daily"
  | "trends-monthly"
  | "modalities"
  | "sites"
  | "timeliness"
  | "sla-compliance"
  | "productivity-radiologists"
  | "productivity-technologists"
  | "equipment-utilization"
  | "addendums";

export async function downloadExportCsv(
  report: ExportReport,
  filters: DashboardFiltersParams,
): Promise<void> {
  const token = getStoredToken();
  const qs = buildQuery({
    date_from: filters.date_from,
    date_to: filters.date_to,
    site_id: filters.site_id,
    modality_id: filters.modality_id,
    patient_class_id: filters.patient_class_id,
    study_id: filters.study_id,
    equipment_id: filters.equipment_id,
    radiologist_id: filters.radiologist_id,
    technologist_id: filters.technologist_id,
    status_group: filters.status_group,
  });

  const res = await fetch(`${getApiBase()}/api/v1/exports/${report}.csv${qs}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || "No se pudo exportar el reporte.");
  }

  const blob = await res.blob();
  const disposition = res.headers.get("Content-Disposition");
  const match = disposition?.match(/filename="?([^"]+)"?/);
  const filename = match?.[1] ?? `radiologia_${report}.csv`;

  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
