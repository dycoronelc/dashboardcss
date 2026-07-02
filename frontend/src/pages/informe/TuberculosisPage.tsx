import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ScanLine } from "lucide-react";
import { fetchTuberculosis } from "@/api/informe";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { useFilters } from "@/context/FilterContext";
import { formatNumber } from "@/lib/utils";
import { InformeBarChart } from "./InformeBarChart";

function bandChartData(bands: { band_label: string; performed_count: number }[]) {
  return bands.map((b) => ({ label: b.band_label, value: b.performed_count }));
}

export function TuberculosisPage() {
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "tuberculosis", apiParams],
    queryFn: () => fetchTuberculosis(apiParams),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) return <ErrorBanner message="No se pudieron cargar datos de TB / nódulos pulmonares." />;
  const data = query.data!;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard title="Rx tórax realizadas" value={formatNumber(data.total_performed)} icon={ScanLine} accent="teal" />
        <KpiCard title="Informadas" value={formatNumber(data.total_reported)} icon={ScanLine} accent="navy" />
        <KpiCard
          title="Alto riesgo TB (IA)"
          value={formatNumber(data.high_risk_tb_count)}
          subtitle="analisis_tb_ia > 45"
          icon={AlertTriangle}
          accent="red"
        />
      </div>
      <ChartSuspense>
        <div className="grid gap-4 lg:grid-cols-2">
          <InformeBarChart
            title="Clasificación IA Lunit"
            description="Rx tórax — bandas de prioridad"
            data={bandChartData(data.lunit_bands)}
            color="#003b71"
            name="Estudios"
          />
          <InformeBarChart
            title="Fibrosis pulmonar IA"
            data={bandChartData(data.fibrosis_bands)}
            color="#1565c0"
            name="Estudios"
          />
          <InformeBarChart
            title="Nódulos pulmonares IA"
            data={bandChartData(data.nodulos_bands)}
            color="#0277bd"
            name="Estudios"
          />
          <InformeBarChart
            title="Riesgo tuberculosis IA"
            description="Seguimiento analisis_tb_ia"
            data={bandChartData(data.tb_bands)}
            color="#b71c1c"
            name="Estudios"
          />
        </div>
      </ChartSuspense>
    </div>
  );
}
