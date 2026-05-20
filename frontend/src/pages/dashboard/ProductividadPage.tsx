import { useQuery } from "@tanstack/react-query";
import {
  fetchProductivityRadiologists,
  fetchProductivityTechnologists,
} from "@/api/dashboard";
import { useFilters } from "@/context/FilterContext";
import { ChartCard } from "@/components/ChartCard";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import { formatHours, formatNumber } from "@/lib/utils";

function StaffTable({
  title,
  rows,
}: {
  title: string;
  rows: {
    staff_id: number;
    display_name: string;
    study_count: number;
    weight_sum: number | null;
    avg_report_tat_hours: number | null;
    suppressed: boolean;
  }[];
}) {
  return (
    <ChartCard title={title}>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-xs uppercase text-ps-gray700/60">
              <th className="py-2">Nombre</th>
              <th className="py-2">Estudios</th>
              <th className="py-2">Peso</th>
              <th className="py-2">T. promedio</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr
                key={row.suppressed ? `suppressed-${i}` : `staff-${row.staff_id}`}
                className="border-b border-ps-aqua/40"
              >
                <td className="py-2">
                  {row.suppressed ? `Personal #${i + 1}` : row.display_name}
                </td>
                <td className="py-2">{formatNumber(row.study_count)}</td>
                <td className="py-2">{formatNumber(row.weight_sum ?? undefined)}</td>
                <td className="py-2">{formatHours(row.avg_report_tat_hours)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && (
          <p className="py-6 text-center text-sm text-ps-gray700/60">Sin datos en el período.</p>
        )}
      </div>
    </ChartCard>
  );
}

export function ProductividadPage() {
  const { apiParams } = useFilters();

  const radiologists = useQuery({
    queryKey: ["dashboard", "productivity-rad", apiParams],
    queryFn: () => fetchProductivityRadiologists(apiParams),
  });
  const technologists = useQuery({
    queryKey: ["dashboard", "productivity-tech", apiParams],
    queryFn: () => fetchProductivityTechnologists(apiParams),
  });

  if (radiologists.isLoading || technologists.isLoading) return <PageLoading />;
  if (radiologists.error || technologists.error) {
    return <ErrorBanner message="No se pudo cargar la productividad." />;
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <StaffTable title="Radiólogos — estudios informados" rows={radiologists.data ?? []} />
      <StaffTable title="Técnicos — estudios realizados" rows={technologists.data ?? []} />
    </div>
  );
}
