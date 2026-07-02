import { useQuery } from "@tanstack/react-query";
import { Clock, FileText, Timer } from "lucide-react";
import { fetchTiemposMamas } from "@/api/informe";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { useFilters } from "@/context/FilterContext";
import { formatNumber } from "@/lib/utils";
import { InformeBarChart } from "./InformeBarChart";

function days(value: number | null | undefined) {
  if (value == null) return "—";
  return `${value.toFixed(1)} d`;
}

export function TiemposMamasPage() {
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "tiempos-mamas", apiParams],
    queryFn: () => fetchTiemposMamas(apiParams),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) return <ErrorBanner message="No se pudieron cargar tiempos de mamografías." />;
  const data = query.data!;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard title="Agenda → cita" value={days(data.avg_agenda_days)} icon={Timer} accent="teal" />
        <KpiCard title="Realizado → informe" value={days(data.avg_informe_days)} icon={FileText} accent="navy" />
        <KpiCard title="Agenda → informe" value={days(data.avg_total_days)} icon={Clock} accent="gold" />
        <KpiCard title="Estudios (prod.)" value={formatNumber(data.productivity_count)} icon={FileText} accent="teal" />
      </div>
      <ChartSuspense>
        <InformeBarChart
          title="Indicadores por tipo"
          description="Agenda, Informe y Total en días; Productividad en número de estudios"
          data={data.by_type
            .filter((t) => t.name !== "Productividad")
            .map((t) => ({ label: t.name, value: t.value ?? 0 }))}
          className="lg:col-span-2"
        />
      </ChartSuspense>
    </div>
  );
}
