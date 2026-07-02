import { lazy, useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Gauge,
  Layers,
  Minus,
  Plus,
  RotateCcw,
  Stethoscope,
  TrendingUp,
  Users,
  Wrench,
} from "lucide-react";
import { fetchCapacitySummary, postCapacityScenario } from "@/api/capacity";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { Button } from "@/components/ui/Button";
import { useFilters } from "@/context/FilterContext";
import { formatNumber, formatPercent } from "@/lib/utils";
import {
  RESOURCE_ADJUSTMENT_LIMIT,
  baselineResources,
  bottleneckLabel,
  buildModalityChartRows,
  buildResourceChartRows,
  countOverCapacityModalities,
  findCriticalModality,
  hasResourceChanges,
  resourceAdjustments,
  type ResourceCounts,
} from "./capacityShared";

const CapacidadCharts = lazy(() => import("./CapacidadCharts"));

function ResourceControl({
  label,
  value,
  baseline,
  onChange,
  icon: Icon,
}: {
  label: string;
  value: number;
  baseline: number;
  onChange: (v: number) => void;
  icon: typeof Wrench;
}) {
  const maxValue = Math.max(baseline + RESOURCE_ADJUSTMENT_LIMIT, baseline + 5, 5);
  const delta = value - baseline;

  return (
    <div className="rounded-lg border border-css-blue/10 bg-ps-gray50/60 p-4">
      <div className="mb-1 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-medium text-css-navy">
          <Icon size={16} className="text-css-teal" />
          {label}
        </div>
        <span className="text-lg font-semibold tabular-nums text-css-navy">{formatNumber(value)}</span>
      </div>
      <p className="mb-3 text-xs text-ps-gray700/60">
        Actual según filtros: {formatNumber(baseline)}
        {delta !== 0 && (
          <span className={delta > 0 ? " text-css-teal" : " text-ps-red"}>
            {" "}
            ({delta > 0 ? "+" : ""}
            {delta})
          </span>
        )}
      </p>
      <div className="flex items-center gap-2">
        <Button
          type="button"
          variant="ghost"
          className="!px-2"
          disabled={value <= 0}
          onClick={() => onChange(Math.max(0, value - 1))}
        >
          <Minus size={16} />
        </Button>
        <input
          type="range"
          min={0}
          max={maxValue}
          value={value}
          onChange={(e) => onChange(Number(e.target.value))}
          className="h-2 flex-1 cursor-pointer accent-css-teal"
        />
        <Button
          type="button"
          variant="ghost"
          className="!px-2"
          disabled={value >= maxValue}
          onClick={() => onChange(Math.min(maxValue, value + 1))}
        >
          <Plus size={16} />
        </Button>
      </div>
    </div>
  );
}

function deltaLabel(current: number | null | undefined, baseline: number | null | undefined, suffix = "") {
  if (current == null || baseline == null) return undefined;
  const delta = current - baseline;
  if (Math.abs(delta) < 0.05) return "Sin cambio vs. actual";
  const sign = delta > 0 ? "+" : "";
  return `${sign}${suffix ? formatNumber(delta) + suffix : formatPercent(delta)} vs. actual`;
}

export function EscenariosPage() {
  const { apiParams } = useFilters();
  const [resources, setResources] = useState<ResourceCounts>({
    equipment: 0,
    technologist: 0,
    radiologist: 0,
  });
  const [debouncedResources, setDebouncedResources] = useState(resources);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedResources(resources), 400);
    return () => window.clearTimeout(timer);
  }, [resources]);

  const summary = useQuery({
    queryKey: ["capacity", "summary", apiParams],
    queryFn: () => fetchCapacitySummary(apiParams),
  });

  const baseline = useMemo(
    () => (summary.data ? baselineResources(summary.data) : null),
    [summary.data],
  );

  useEffect(() => {
    if (!baseline) return;
    setResources(baseline);
    setDebouncedResources(baseline);
  }, [baseline, apiParams.month_from, apiParams.month_to, apiParams.ue_id, apiParams.modality_id, apiParams.shift_code]);

  const adjustments = useMemo(() => {
    if (!baseline) {
      return { equipment: 0, technologist: 0, radiologist: 0 };
    }
    return resourceAdjustments(baseline, debouncedResources);
  }, [baseline, debouncedResources]);

  const scenarioActive = baseline ? hasResourceChanges(baseline, debouncedResources) : false;

  const scenario = useQuery({
    queryKey: ["capacity", "scenario", apiParams, debouncedResources],
    queryFn: () =>
      postCapacityScenario(apiParams, {
        equipment_adjustment: adjustments.equipment,
        technologist_adjustment: adjustments.technologist,
        radiologist_adjustment: adjustments.radiologist,
      }),
    enabled: scenarioActive && summary.isSuccess,
  });

  const display = scenarioActive ? scenario.data?.scenario : summary.data;
  const baselineSummary = summary.data;

  const chartRows = useMemo(() => buildModalityChartRows(display), [display]);
  const resourceChart = useMemo(() => buildResourceChartRows(display), [display]);
  const criticalModality = useMemo(() => findCriticalModality(display), [display]);
  const overCapacityCount = useMemo(() => countOverCapacityModalities(display), [display]);

  if (summary.isLoading) return <PageLoading />;
  if (summary.error) {
    return (
      <ErrorBanner message="No se pudo cargar los recursos para simular escenarios. Verifique que el ETL de capacidad esté actualizado." />
    );
  }
  if (!display || !baselineSummary || !baseline) return null;

  const resetScenario = () => setResources(baseline);

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-css-blue/10 bg-white p-5 shadow-card">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-css-navy">Simulador de escenarios</h2>
            <p className="mt-1 text-sm text-ps-gray700/70">
              Ajuste equipos, técnicos o radiólogos para estimar cómo cambiaría la capacidad instalada
              y la utilización según la norma CSS al{" "}
              {formatPercent(baselineSummary.capacity_factor * 100, 0)} del teórico.
              Los valores iniciales reflejan los recursos del periodo y filtros seleccionados
              {baselineSummary.ue_name ? ` (${baselineSummary.ue_name})` : ""}.
            </p>
          </div>
          {scenarioActive && (
            <Button type="button" variant="ghost" className="text-xs" onClick={resetScenario}>
              <RotateCcw size={14} />
              Restablecer a valores actuales
            </Button>
          )}
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-3">
          <ResourceControl
            label="Equipos"
            value={resources.equipment}
            baseline={baseline.equipment}
            onChange={(v) => setResources((r) => ({ ...r, equipment: v }))}
            icon={Wrench}
          />
          <ResourceControl
            label="Técnicos"
            value={resources.technologist}
            baseline={baseline.technologist}
            onChange={(v) => setResources((r) => ({ ...r, technologist: v }))}
            icon={Users}
          />
          <ResourceControl
            label="Radiólogos"
            value={resources.radiologist}
            baseline={baseline.radiologist}
            onChange={(v) => setResources((r) => ({ ...r, radiologist: v }))}
            icon={Stethoscope}
          />
        </div>

        {scenario.isFetching && scenarioActive && (
          <p className="mt-3 text-xs text-css-teal">Recalculando escenario…</p>
        )}
        {scenario.error && scenarioActive && (
          <p className="mt-3 text-xs text-ps-red">No se pudo calcular el escenario simulado.</p>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          title="Capacidad instalada"
          value={formatNumber(Math.round(display.capacity_studies_installed))}
          subtitle={deltaLabel(
            display.capacity_studies_installed,
            baselineSummary.capacity_studies_installed,
            " estudios",
          )}
          icon={Gauge}
          accent="navy"
        />
        <KpiCard
          title="Utilización"
          value={formatPercent(display.utilization_pct)}
          subtitle={deltaLabel(display.utilization_pct, baselineSummary.utilization_pct)}
          icon={Gauge}
          accent="teal"
        />
        <KpiCard
          title="Brecha (estudios)"
          value={formatNumber(Math.round(display.gap_studies))}
          subtitle={deltaLabel(display.gap_studies, baselineSummary.gap_studies, " estudios")}
          icon={AlertTriangle}
          accent={display.gap_studies < 0 ? "red" : "gold"}
        />
        <KpiCard
          title="Cuello de botella"
          value={bottleneckLabel(display.bottleneck)}
          subtitle={
            display.bottleneck !== baselineSummary.bottleneck
              ? `Antes: ${bottleneckLabel(baselineSummary.bottleneck)}`
              : `${formatNumber(display.active_technologist_count)} téc · ${formatNumber(display.active_radiologist_count)} rad`
          }
          icon={AlertTriangle}
          accent="gold"
        />
        <KpiCard
          title="Estudios realizados"
          value={formatNumber(display.performed_studies)}
          subtitle="Demanda real del periodo (sin cambio)"
          icon={Activity}
          accent="teal"
        />
        <KpiCard
          title="Cap. por equipo"
          value={formatNumber(Math.round(display.capacity_studies_equipment))}
          subtitle={deltaLabel(
            display.capacity_studies_equipment,
            baselineSummary.capacity_studies_equipment,
            " estudios",
          )}
          icon={Wrench}
          accent="navy"
        />
        <KpiCard
          title="Cap. por técnico"
          value={formatNumber(Math.round(display.capacity_studies_technologist))}
          subtitle={deltaLabel(
            display.capacity_studies_technologist,
            baselineSummary.capacity_studies_technologist,
            " estudios",
          )}
          icon={Users}
          accent="teal"
        />
        <KpiCard
          title="Cap. por radiólogo"
          value={formatNumber(Math.round(display.capacity_studies_radiologist))}
          subtitle={deltaLabel(
            display.capacity_studies_radiologist,
            baselineSummary.capacity_studies_radiologist,
            " estudios",
          )}
          icon={Stethoscope}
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
