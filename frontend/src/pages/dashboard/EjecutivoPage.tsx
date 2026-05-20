import { lazy } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  fetchAddendums,
  fetchModalities,
  fetchSlaCompliance,
  fetchSummary,
  fetchTrendsDaily,
} from "@/api/dashboard";
import { useFilters } from "@/context/FilterContext";
import { KpiCard } from "@/components/KpiCard";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import { formatHours, formatNumber, formatPercent } from "@/lib/utils";
import { Activity, Calendar, CheckCircle, Clock, FileText } from "lucide-react";

const EjecutivoCharts = lazy(() => import("./EjecutivoCharts"));

export function EjecutivoPage() {
  const { apiParams } = useFilters();

  const summary = useQuery({
    queryKey: ["dashboard", "summary", apiParams],
    queryFn: () => fetchSummary(apiParams),
  });
  const trends = useQuery({
    queryKey: ["dashboard", "trends-daily", apiParams],
    queryFn: () => fetchTrendsDaily(apiParams),
  });
  const modalities = useQuery({
    queryKey: ["dashboard", "modalities", apiParams],
    queryFn: () => fetchModalities(apiParams),
  });
  const sla = useQuery({
    queryKey: ["dashboard", "sla", apiParams],
    queryFn: () => fetchSlaCompliance(apiParams),
  });
  const addendums = useQuery({
    queryKey: ["dashboard", "addendums", apiParams],
    queryFn: () => fetchAddendums(apiParams),
  });

  const loading =
    summary.isLoading || trends.isLoading || modalities.isLoading;
  const error = summary.error || trends.error;

  if (loading) return <PageLoading />;
  if (error) {
    return <ErrorBanner message="No se pudieron cargar los indicadores ejecutivos." />;
  }

  const s = summary.data!;
  const trendData = (trends.data ?? []).map((d) => ({
    fecha: d.metric_date.slice(5),
    realizados: d.performed_count,
    informados: d.reported_count,
  }));

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
        <KpiCard title="Estudios realizados" value={formatNumber(s.performed_count)} icon={Activity} accent="teal" />
        <KpiCard title="Estudios informados" value={formatNumber(s.reported_count)} icon={FileText} accent="navy" />
        <KpiCard title="En agenda" value={formatNumber(s.scheduled_count)} icon={Calendar} accent="gold" />
        <KpiCard title="Cumplimiento SLA" value={formatPercent(s.sla_compliance_pct)} icon={CheckCircle} accent="teal" />
        <KpiCard title="T. promedio informe" value={formatHours(s.avg_report_tat_hours)} icon={Clock} accent="navy" />
        <KpiCard title="Tasa adendas" value={formatPercent(s.addendum_rate_pct)} icon={FileText} accent="red" />
      </div>

      <ChartSuspense>
        <EjecutivoCharts
          trendData={trendData}
          modalities={modalities.data ?? []}
          sites={s.sites}
          sla={sla.data}
          addendums={addendums.data}
        />
      </ChartSuspense>
    </div>
  );
}
