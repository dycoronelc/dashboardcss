import { lazy } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  fetchEquipmentUtilization,
  fetchSites,
  fetchTrendsDaily,
} from "@/api/dashboard";
import { useFilters } from "@/context/FilterContext";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import { KpiCard } from "@/components/KpiCard";
import { formatNumber } from "@/lib/utils";

const OperativoCharts = lazy(() => import("./OperativoCharts"));

export function OperativoPage() {
  const { apiParams } = useFilters();

  const sites = useQuery({
    queryKey: ["dashboard", "sites", apiParams],
    queryFn: () => fetchSites(apiParams),
  });
  const trends = useQuery({
    queryKey: ["dashboard", "trends-daily", apiParams],
    queryFn: () => fetchTrendsDaily(apiParams),
  });
  const equipment = useQuery({
    queryKey: ["dashboard", "equipment", apiParams],
    queryFn: () => fetchEquipmentUtilization(apiParams),
  });

  if (sites.isLoading) return <PageLoading />;
  if (sites.error) {
    return <ErrorBanner message="No se pudo cargar el dashboard operativo." />;
  }

  const totalPerformed = (sites.data ?? []).reduce((a, s) => a + s.performed_count, 0);
  const totalReported = (sites.data ?? []).reduce((a, s) => a + s.reported_count, 0);
  const pending = Math.max(0, totalPerformed - totalReported);

  const dailyBySite = (trends.data ?? []).map((d) => ({
    fecha: d.metric_date.slice(5),
    realizados: d.performed_count,
    informados: d.reported_count,
  }));

  const topEquipment = (equipment.data ?? [])
    .toSorted((a, b) => b.performed_count - a.performed_count)
    .slice(0, 10);

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard title="Total realizados" value={formatNumber(totalPerformed)} />
        <KpiCard title="Total informados" value={formatNumber(totalReported)} />
        <KpiCard title="Pendientes estimados" value={formatNumber(pending)} accent="gold" />
      </div>

      <ChartSuspense fallbackClassName="min-h-[640px] w-full">
        <OperativoCharts
          sites={sites.data ?? []}
          dailyBySite={dailyBySite}
          topEquipment={topEquipment}
        />
      </ChartSuspense>
    </div>
  );
}
