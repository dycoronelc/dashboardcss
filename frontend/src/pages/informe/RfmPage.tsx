import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ListOrdered, Stethoscope, TrendingUp, Users } from "lucide-react";
import { fetchRfm, fetchRfmRadiologists } from "@/api/informe";
import { ChartSuspense } from "@/components/charts/ChartSuspense";
import { ErrorBanner } from "@/components/ErrorBanner";
import { KpiCard } from "@/components/KpiCard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { useFilters } from "@/context/FilterContext";
import { cn, formatNumber, formatPercent } from "@/lib/utils";
import { InformeBarChart } from "./InformeBarChart";

type RfmTab = "procedures" | "radiologists";

const TAB_LABELS: Record<RfmTab, string> = {
  procedures: "Tipos de estudio (UE)",
  radiologists: "Radiólogos",
};

function RfmTabs({
  active,
  onChange,
}: {
  active: RfmTab;
  onChange: (tab: RfmTab) => void;
}) {
  return (
    <div className="flex flex-wrap gap-2 border-b border-ps-blue/10 pb-1">
      {(Object.keys(TAB_LABELS) as RfmTab[]).map((tab) => (
        <button
          key={tab}
          type="button"
          onClick={() => onChange(tab)}
          className={cn(
            "rounded-t-lg px-4 py-2 text-sm font-medium transition-colors",
            active === tab
              ? "border border-b-0 border-ps-blue/15 bg-white text-css-navy shadow-sm"
              : "text-ps-gray700/70 hover:bg-ps-gray50/80 hover:text-css-navy",
          )}
        >
          {TAB_LABELS[tab]}
        </button>
      ))}
    </div>
  );
}

function ProceduresView() {
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "rfm", "procedures", apiParams],
    queryFn: () => fetchRfm(apiParams),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) return <ErrorBanner message="No se pudo cargar el análisis RFM por procedimiento." />;
  const data = query.data!;

  return (
    <div className="space-y-6">
      <p className="text-sm text-ps-gray700/70">
        Segmentación por tipo de estudio dentro de cada unidad ejecutora.{" "}
        <span className="font-medium">R</span> = recencia del último estudio,{" "}
        <span className="font-medium">F</span> = volumen informado,{" "}
        <span className="font-medium">M</span> = puntos acumulados.
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        <KpiCard
          title="Tipos de estudio"
          value={formatNumber(data.procedure_count)}
          subtitle="Códigos distintos con actividad en el periodo"
          icon={ListOrdered}
          accent="navy"
        />
        <KpiCard
          title="Score RFM promedio"
          value={formatPercent(data.avg_combined_score)}
          icon={TrendingUp}
          accent="teal"
        />
      </div>
      <ChartSuspense>
        <div className="grid gap-4 lg:grid-cols-2">
          <InformeBarChart title="Distribución códigos RFM" data={data.score_distribution} color="#00a6a6" />
          <div className="rounded-xl border border-ps-blue/10 bg-white p-5 shadow-card">
            <h3 className="text-sm font-semibold text-ps-navy">Top procedimientos</h3>
            <div className="mt-4 max-h-80 overflow-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-ps-gray700/70">
                  <tr>
                    <th className="pb-2 pr-2">Procedimiento</th>
                    <th className="pb-2 pr-2">UE principal</th>
                    <th className="pb-2 pr-2">RFM</th>
                    <th className="pb-2 pr-2">Vol.</th>
                    <th className="pb-2">Score</th>
                  </tr>
                </thead>
                <tbody>
                  {data.top_procedures.map((row) => (
                    <tr key={row.procedure_code} className="border-t border-ps-blue/5">
                      <td className="py-2 pr-2">
                        <span className="font-medium text-css-navy">{row.procedure_name}</span>
                        <span className="block text-[10px] text-ps-gray700/60">{row.procedure_code}</span>
                      </td>
                      <td className="py-2 pr-2">
                        <span className="font-medium text-css-navy">{row.top_ue_name ?? "Sin UE"}</span>
                        {row.top_ue_order_count != null && (
                          <span className="block text-[10px] text-ps-gray700/60">
                            {formatNumber(row.top_ue_order_count)} estudios
                          </span>
                        )}
                      </td>
                      <td className="py-2 pr-2 font-mono">{row.rfm_code}</td>
                      <td className="py-2 pr-2">{formatNumber(row.order_count)}</td>
                      <td className="py-2">{formatPercent(row.combined_score)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </ChartSuspense>
    </div>
  );
}

function RadiologistsView() {
  const { apiParams } = useFilters();
  const query = useQuery({
    queryKey: ["informe", "rfm", "radiologists", apiParams],
    queryFn: () => fetchRfmRadiologists(apiParams),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) {
    return (
      <ErrorBanner message="No se pudo cargar el análisis RFM por radiólogo. Verifique que el ETL haya cargado la tabla agg_rfm_radiologist." />
    );
  }
  const data = query.data!;

  return (
    <div className="space-y-6">
      <p className="text-sm text-ps-gray700/70">
        Segmentación por radiólogo en el periodo filtrado.{" "}
        <span className="font-medium">R</span> = fecha reciente del último informe,{" "}
        <span className="font-medium">F</span> = estudios informados,{" "}
        <span className="font-medium">M</span> = puntos promedio por estudio.
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        <KpiCard
          title="Radiólogos activos"
          value={formatNumber(data.radiologist_count)}
          subtitle="Con informes aprobados en el periodo"
          icon={Users}
          accent="navy"
        />
        <KpiCard
          title="Score RFM promedio"
          value={formatPercent(data.avg_combined_score)}
          icon={Stethoscope}
          accent="teal"
        />
      </div>
      <ChartSuspense>
        <div className="grid gap-4 lg:grid-cols-2">
          <InformeBarChart
            title="Distribución códigos RFM"
            data={data.score_distribution}
            color="#1C457E"
          />
          <div className="rounded-xl border border-ps-blue/10 bg-white p-5 shadow-card">
            <h3 className="text-sm font-semibold text-ps-navy">Top radiólogos</h3>
            <div className="mt-4 max-h-80 overflow-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-ps-gray700/70">
                  <tr>
                    <th className="pb-2 pr-2">Radiólogo</th>
                    <th className="pb-2 pr-2">RFM</th>
                    <th className="pb-2 pr-2">Estudios</th>
                    <th className="pb-2 pr-2">Pts/est.</th>
                    <th className="pb-2">Score</th>
                  </tr>
                </thead>
                <tbody>
                  {data.top_radiologists.map((row) => (
                    <tr key={row.radiologist_label} className="border-t border-ps-blue/5">
                      <td className="py-2 pr-2 font-medium text-css-navy">{row.radiologist_label}</td>
                      <td className="py-2 pr-2 font-mono">{row.rfm_code}</td>
                      <td className="py-2 pr-2">{formatNumber(row.study_count)}</td>
                      <td className="py-2 pr-2">{row.avg_points_per_study.toFixed(1)}</td>
                      <td className="py-2">{formatPercent(row.combined_score)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </ChartSuspense>
    </div>
  );
}

export function RfmPage() {
  const [tab, setTab] = useState<RfmTab>("procedures");

  return (
    <div className="space-y-6">
      <RfmTabs active={tab} onChange={setTab} />
      {tab === "procedures" ? <ProceduresView /> : <RadiologistsView />}
    </div>
  );
}
