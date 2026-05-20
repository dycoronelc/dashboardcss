import { lazy } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchEquipmentUtilization, fetchTrendsMonthly } from "@/api/dashboard";
import { useFilters } from "@/context/FilterContext";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import { EmptyState } from "@/components/EmptyState";

const UtilizacionCharts = lazy(() => import("./UtilizacionCharts"));

export function UtilizacionPage() {
  const { apiParams } = useFilters();

  const equipment = useQuery({
    queryKey: ["dashboard", "equipment", apiParams],
    queryFn: () => fetchEquipmentUtilization(apiParams),
  });
  const monthly = useQuery({
    queryKey: ["dashboard", "trends-monthly", apiParams],
    queryFn: () => fetchTrendsMonthly(apiParams),
  });

  if (equipment.isLoading) return <PageLoading />;
  if (equipment.error) {
    return <ErrorBanner message="No se pudo cargar la utilización de equipos." />;
  }

  const rows = equipment.data ?? [];
  if (rows.length === 0) {
    return (
      <EmptyState
        title="Sin datos de equipos"
        description="Ajuste los filtros o ejecute el ETL para el período seleccionado."
      />
    );
  }

  const byModality = Object.values(
    rows.reduce<Record<string, { modality: string; count: number }>>((acc, r) => {
      const key = r.modality_name ?? "Sin modalidad";
      if (!acc[key]) acc[key] = { modality: key, count: 0 };
      acc[key].count += r.performed_count;
      return acc;
    }, {}),
  );

  const monthlyData = (monthly.data ?? []).map((m) => ({
    periodo: `${m.month}/${m.year}`,
    realizados: m.performed_count,
    informados: m.reported_count,
  }));

  return (
    <div className="space-y-6">
      <ChartSuspense fallbackClassName="min-h-[640px] w-full">
        <UtilizacionCharts rows={rows} byModality={byModality} monthlyData={monthlyData} />
      </ChartSuspense>
    </div>
  );
}
