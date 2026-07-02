import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, BarChart3, Search, Users } from "lucide-react";
import { fetchProductividadPuntos } from "@/api/informe";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { Input } from "@/components/ui/Input";
import { useFilters } from "@/context/FilterContext";
import { formatNumber } from "@/lib/utils";
import { InformeBarChart } from "./InformeBarChart";

export function ProductividadPuntosPage() {
  const [search, setSearch] = useState("");
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "productividad-puntos", apiParams],
    queryFn: () => fetchProductividadPuntos(apiParams),
  });

  const sortedRadiologists = useMemo(
    () => [...(query.data?.radiologists ?? [])].sort((a, b) => b.points_sum - a.points_sum),
    [query.data?.radiologists],
  );

  const filteredRadiologists = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return sortedRadiologists;
    return sortedRadiologists.filter((row) =>
      row.radiologist_label.toLowerCase().includes(term),
    );
  }, [sortedRadiologists, search]);

  const filteredTotals = useMemo(
    () =>
      filteredRadiologists.reduce(
        (acc, row) => ({
          studies: acc.studies + row.study_count,
          points: acc.points + row.points_sum,
        }),
        { studies: 0, points: 0 },
      ),
    [filteredRadiologists],
  );

  if (query.isLoading) return <PageLoading />;
  if (query.error) return <ErrorBanner message="No se pudo cargar productividad en puntos." />;
  const data = query.data!;
  const isFiltering = search.trim().length > 0;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <KpiCard title="Estudios informados" value={formatNumber(data.total_studies)} icon={Activity} accent="teal" />
        <KpiCard title="Puntos totales" value={formatNumber(Math.round(data.total_points))} icon={BarChart3} accent="navy" />
        <KpiCard
          title="Radiólogos activos"
          value={formatNumber(data.radiologist_count)}
          subtitle="Con informes aprobados en el periodo"
          icon={Users}
          accent="gold"
        />
      </div>
      <ChartSuspense>
        <div className="grid gap-4 lg:grid-cols-2">
          <InformeBarChart title="Puntos por mes" data={data.by_month} color="#00a6a6" name="Puntos" />
          <InformeBarChart
            title="Top radiólogos"
            data={data.top_radiologists.map((r) => ({ label: r.name, value: r.value ?? 0 }))}
            color="#003b71"
            name="Puntos"
          />
        </div>
      </ChartSuspense>

      <div className="rounded-xl border border-ps-blue/10 bg-white p-5 shadow-card">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-ps-navy">Detalle por radiólogo</h3>
            <p className="mt-1 text-xs text-ps-gray700/60">
              Estudios informados y puntos acumulados según los filtros del periodo.
            </p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search
              size={16}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ps-gray700/50"
            />
            <Input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Buscar radiólogo…"
              className="pl-9"
              aria-label="Buscar radiólogo"
            />
          </div>
        </div>

        {isFiltering && (
          <p className="mt-3 text-xs text-ps-gray700/60">
            Mostrando {formatNumber(filteredRadiologists.length)} de{" "}
            {formatNumber(sortedRadiologists.length)} radiólogos
          </p>
        )}

        <div className="mt-4 max-h-[28rem] overflow-auto">
          {sortedRadiologists.length === 0 ? (
            <p className="py-8 text-center text-sm text-ps-gray700/60">
              Sin datos de radiólogos para los filtros seleccionados.
            </p>
          ) : filteredRadiologists.length === 0 ? (
            <p className="py-8 text-center text-sm text-ps-gray700/60">
              Ningún radiólogo coincide con &quot;{search.trim()}&quot;.
            </p>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-white text-ps-gray700/70">
                <tr>
                  <th className="pb-2 pr-2">#</th>
                  <th className="pb-2 pr-2">Radiólogo</th>
                  <th className="pb-2 pr-2 text-right">Estudios</th>
                  <th className="pb-2 text-right">Puntos</th>
                  <th className="pb-2 pl-2 text-right">Pts/estudio</th>
                </tr>
              </thead>
              <tbody>
                {filteredRadiologists.map((row, index) => (
                  <tr key={`${row.radiologist_label}-${index}`} className="border-t border-ps-blue/5">
                    <td className="py-2 pr-2 tabular-nums text-ps-gray700/60">{index + 1}</td>
                    <td className="py-2 pr-2 font-medium text-css-navy">{row.radiologist_label}</td>
                    <td className="py-2 pr-2 text-right tabular-nums">{formatNumber(row.study_count)}</td>
                    <td className="py-2 text-right tabular-nums">{formatNumber(Math.round(row.points_sum))}</td>
                    <td className="py-2 pl-2 text-right tabular-nums">
                      {row.study_count > 0
                        ? (row.points_sum / row.study_count).toFixed(1)
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="border-t border-ps-blue/15 font-semibold text-css-navy">
                <tr>
                  <td className="py-2 pr-2" colSpan={2}>
                    {isFiltering
                      ? `Subtotal (${formatNumber(filteredRadiologists.length)} radiólogos)`
                      : `Total (${formatNumber(sortedRadiologists.length)} radiólogos)`}
                  </td>
                  <td className="py-2 pr-2 text-right tabular-nums">
                    {formatNumber(isFiltering ? filteredTotals.studies : data.total_studies)}
                  </td>
                  <td className="py-2 text-right tabular-nums">
                    {formatNumber(
                      Math.round(isFiltering ? filteredTotals.points : data.total_points),
                    )}
                  </td>
                  <td className="py-2 pl-2 text-right tabular-nums">
                    {(isFiltering ? filteredTotals.studies : data.total_studies) > 0
                      ? (
                          (isFiltering ? filteredTotals.points : Number(data.total_points)) /
                          (isFiltering ? filteredTotals.studies : data.total_studies)
                        ).toFixed(1)
                      : "—"}
                  </td>
                </tr>
              </tfoot>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
