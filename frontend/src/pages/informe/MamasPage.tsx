import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Clock, HeartPulse, ScanLine, Sparkles } from "lucide-react";
import { fetchMamas } from "@/api/informe";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { useFilters } from "@/context/FilterContext";
import { formatNumber } from "@/lib/utils";
import { InformeBarChart } from "./InformeBarChart";

function formatDays(value: number | null | undefined): string {
  if (value == null) return "—";
  return `${value.toFixed(1)} días`;
}

function bandChartData(bands: { band_label: string; performed_count: number }[]) {
  return bands.map((b) => ({ label: b.band_label, value: b.performed_count }));
}

export function MamasPage() {
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "mamas", apiParams],
    queryFn: () => fetchMamas(apiParams),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) return <ErrorBanner message="No se pudieron cargar datos de clínicas de mamas." />;
  const data = query.data!;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <KpiCard
          title="Mamografías realizadas"
          value={formatNumber(data.total_performed)}
          icon={HeartPulse}
          accent="teal"
        />
        <KpiCard title="Informadas" value={formatNumber(data.total_reported)} icon={ScanLine} accent="navy" />
        <KpiCard
          title="Con resultado IA Lunit"
          value={formatNumber(data.lunit_with_ia_count)}
          icon={Sparkles}
          accent="gold"
        />
        <KpiCard
          title="Promedio días a informe"
          value={formatDays(data.avg_report_days)}
          icon={Clock}
          accent="teal"
        />
        <KpiCard
          title="BI-RADS C4/C5"
          value={formatNumber(data.suspicious_birads_count)}
          subtitle="Clasificación radióloga sospechosa"
          icon={AlertTriangle}
          accent="red"
        />
      </div>
      <ChartSuspense>
        <div className="grid gap-4 lg:grid-cols-2">
          <InformeBarChart
            title="Prioridad IA Lunit"
            description="Bandas 0-45 vs mayor de 45"
            data={bandChartData(data.lunit_bands)}
            color="#c2185b"
            name="Realizados"
          />
          <InformeBarChart
            title="Densidad mamaria IA"
            data={bandChartData(data.densidad_bands)}
            color="#ad1457"
            name="Realizados"
          />
          <InformeBarChart
            title="BI-RADS por radiólogo"
            description="Distribución de clasificaciones informadas"
            data={data.birads.map((b) => ({
              label: b.birads_code,
              value: b.study_count,
            }))}
            color="#880e4f"
            name="Estudios"
          />
          <InformeBarChart
            title="Volumen mensual"
            data={data.by_month}
            color="#1C457E"
            name="Realizados"
          />
        </div>
      </ChartSuspense>
    </div>
  );
}
