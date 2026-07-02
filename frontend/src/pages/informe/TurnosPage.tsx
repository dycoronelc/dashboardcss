import { useQuery } from "@tanstack/react-query";
import { Activity, Sunrise } from "lucide-react";
import { fetchTurnos } from "@/api/informe";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { useFilters } from "@/context/FilterContext";
import { formatNumber } from "@/lib/utils";
import { InformeBarChart } from "./InformeBarChart";

export function TurnosPage() {
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "turnos", apiParams],
    queryFn: () => fetchTurnos(apiParams),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) return <ErrorBanner message="No se pudo cargar el rol de turnos." />;
  const data = query.data!;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <KpiCard title="Estudios realizados" value={formatNumber(data.total_studies)} icon={Activity} accent="teal" />
        <KpiCard title="Puntos" value={formatNumber(Math.round(data.total_points))} icon={Sunrise} accent="navy" />
      </div>
      <ChartSuspense>
        <div className="grid gap-4 lg:grid-cols-2">
          <InformeBarChart title="Producción por turno" data={data.by_shift} color="#00a6a6" name="Estudios" />
          <InformeBarChart title="Producción por modalidad" data={data.by_modality} color="#003b71" name="Estudios" />
        </div>
      </ChartSuspense>
      <p className="text-xs text-ps-gray700/60">
        Turnos normativos CSS: mañana 07–15, tarde 15–23, noche 23–07. Hospitales operan 3 turnos;
        policlínicas y ULAPS solo mañana.
      </p>
    </div>
  );
}
