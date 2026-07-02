import { lazy, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Gauge,
  Layers,
  SlidersHorizontal,
  TrendingUp,
} from "lucide-react";
import { fetchCapacitySummary } from "@/api/capacity";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { Button } from "@/components/ui/Button";
import { useFilters } from "@/context/FilterContext";
import { formatNumber, formatPercent } from "@/lib/utils";
import {
  bottleneckLabel,
  buildModalityChartRows,
  buildResourceChartRows,
  countOverCapacityModalities,
  findCriticalModality,
} from "./capacityShared";

const CapacidadCharts = lazy(() => import("./CapacidadCharts"));

export function CapacidadPage() {
  const navigate = useNavigate();
  const { apiParams } = useFilters();

  const summary = useQuery({
    queryKey: ["capacity", "summary", apiParams],
    queryFn: () => fetchCapacitySummary(apiParams),
  });

  const display = summary.data;

  const chartRows = useMemo(() => buildModalityChartRows(display), [display]);
  const resourceChart = useMemo(() => buildResourceChartRows(display), [display]);
  const criticalModality = useMemo(() => findCriticalModality(display), [display]);
  const overCapacityCount = useMemo(() => countOverCapacityModalities(display), [display]);

  if (summary.isLoading) return <PageLoading />;
  if (summary.error) {
    return (
      <ErrorBanner message="No se pudo cargar el análisis de capacidad. Verifique que el ETL haya poblado las tablas de capacidad." />
    );
  }
  if (!display) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-css-blue/10 bg-white p-4 shadow-card">
        <p className="text-sm text-ps-gray700/70">
          ¿Qué pasaría con más equipos, técnicos o radiólogos? Abra el simulador con los mismos
          filtros del periodo actual.
        </p>
        <Button
          type="button"
          variant="secondary"
          className="whitespace-nowrap"
          onClick={() => navigate("/app/informe/escenarios")}
        >
          <SlidersHorizontal size={16} />
          Simular escenarios
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          title="Estudios realizados"
          value={formatNumber(display.performed_studies)}
          subtitle={display.ue_name ?? "Red nacional"}
          icon={Activity}
          accent="teal"
        />
        <KpiCard
          title="Capacidad instalada"
          value={formatNumber(Math.round(display.capacity_studies_installed))}
          subtitle={`${formatNumber(display.active_equipment_count)} equipos · ${display.shift_hours}h turno`}
          icon={Gauge}
          accent="navy"
        />
        <KpiCard
          title="Utilización"
          value={formatPercent(display.utilization_pct)}
          subtitle={display.productivity_band ?? "Sin banda"}
          icon={Gauge}
          accent="teal"
        />
        <KpiCard
          title="Brecha (estudios)"
          value={formatNumber(Math.round(display.gap_studies))}
          subtitle={display.gap_studies >= 0 ? "Capacidad ociosa" : "Sobre demanda"}
          icon={AlertTriangle}
          accent={display.gap_studies < 0 ? "red" : "gold"}
        />
        <KpiCard
          title="Cuello de botella"
          value={bottleneckLabel(display.bottleneck)}
          subtitle={`${formatNumber(display.active_technologist_count)} téc · ${formatNumber(display.active_radiologist_count)} rad activos`}
          icon={AlertTriangle}
          accent="gold"
        />
        <KpiCard
          title="Puntos realizados"
          value={formatNumber(Math.round(Number(display.performed_points)))}
          icon={Activity}
          accent="navy"
        />
        <KpiCard
          title="Modalidad crítica"
          value={criticalModality?.modality_name ?? "—"}
          subtitle={
            criticalModality
              ? `${formatPercent(criticalModality.utilization_pct)} de utilización`
              : "Sin datos"
          }
          icon={TrendingUp}
          accent={criticalModality && criticalModality.utilization_pct > 100 ? "red" : "gold"}
        />
        <KpiCard
          title="Modalidades sobre norma"
          value={formatNumber(overCapacityCount)}
          subtitle="Utilización mayor a 100%"
          icon={Layers}
          accent={overCapacityCount > 0 ? "gold" : "teal"}
        />
      </div>

      <ChartSuspense>
        <CapacidadCharts modalityRows={chartRows} resourceRows={resourceChart} />
      </ChartSuspense>
    </div>
  );
}
