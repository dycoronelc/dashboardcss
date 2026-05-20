import { lazy } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchSlaCompliance, fetchTimeliness } from "@/api/dashboard";
import { useFilters } from "@/context/FilterContext";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { formatHours } from "@/lib/utils";

const TiemposCharts = lazy(() => import("./TiemposCharts"));

const BUCKET_COLORS = ["#00a6a6", "#0066a4", "#003b71", "#d9a441", "#d94a5b"];

export function TiemposPage() {
  const { apiParams } = useFilters();

  const timeliness = useQuery({
    queryKey: ["dashboard", "timeliness", apiParams],
    queryFn: () => fetchTimeliness(apiParams),
  });
  const sla = useQuery({
    queryKey: ["dashboard", "sla", apiParams],
    queryFn: () => fetchSlaCompliance(apiParams),
  });

  if (timeliness.isLoading) return <PageLoading />;
  if (timeliness.error) {
    return <ErrorBanner message="No se pudieron cargar los indicadores de tiempo." />;
  }

  const t = timeliness.data!;
  const buckets = (t.tat_buckets ?? []).map((b, i) => ({
    name: b.name,
    value: b.count,
    fill: BUCKET_COLORS[i % BUCKET_COLORS.length],
  }));

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <KpiCard title="Promedio" value={formatHours(t.avg_report_tat_hours)} />
        <KpiCard title="Mediana (P50)" value={formatHours(t.p50_report_tat_hours)} />
        <KpiCard title="P75" value={formatHours(t.p75_report_tat_hours)} />
        <KpiCard title="P90" value={formatHours(t.p90_report_tat_hours)} />
        <KpiCard title="Espera agenda" value={formatHours(t.avg_agenda_wait_hours)} accent="gold" />
      </div>

      <ChartSuspense fallbackClassName="min-h-[520px] w-full">
        <TiemposCharts buckets={buckets} sla={sla.data} />
      </ChartSuspense>
    </div>
  );
}
