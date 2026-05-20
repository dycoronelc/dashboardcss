import { ChartCard } from "@/components/ChartCard";
import { ChartsLoadingPlaceholder } from "@/components/charts/ChartsLoadingPlaceholder";
import { useRecharts } from "@/components/charts/useRecharts";
import { formatNumber, formatPercent } from "@/lib/utils";
import type {
  AddendumsResponse,
  ModalityMetric,
  SiteMetric,
  SlaComplianceResponse,
} from "@/types/api";

type Props = {
  trendData: { fecha: string; realizados: number; informados: number }[];
  modalities: ModalityMetric[];
  sites: SiteMetric[];
  sla: SlaComplianceResponse | undefined;
  addendums: AddendumsResponse | undefined;
};

export default function EjecutivoCharts({
  trendData,
  modalities,
  sites,
  sla,
  addendums,
}: Props) {
  const recharts = useRecharts();
  if (!recharts) return <ChartsLoadingPlaceholder />;

  const {
    Bar,
    BarChart,
    CartesianGrid,
    Legend,
    Line,
    LineChart,
    ResponsiveContainer,
    Tooltip,
    XAxis,
    YAxis,
  } = recharts;

  return (
    <>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Serie diaria" description="Realizados vs informados">
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="fecha" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="realizados" stroke="#00a6a6" strokeWidth={2} name="Realizados" />
              <Line type="monotone" dataKey="informados" stroke="#003b71" strokeWidth={2} name="Informados" />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Por modalidad" description="Volumen realizado">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={modalities}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="modality_name" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" height={60} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="performed_count" fill="#0066a4" name="Realizados" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Comparativo por sede">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={sites}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="site_name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="performed_count" fill="#00a6a6" name="Realizados" />
              <Bar dataKey="reported_count" fill="#003b71" name="Informados" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="SLA por modalidad">
          <div className="space-y-2">
            {(sla?.by_modality ?? []).map((row) => (
              <div key={row.group_name} className="flex items-center justify-between text-sm">
                <span>{row.group_name}</span>
                <span className="font-medium text-ps-navy">
                  {formatPercent(row.compliance_pct)}
                </span>
              </div>
            ))}
          </div>
          {addendums && (
            <p className="mt-4 border-t pt-3 text-xs text-ps-gray700/60">
              Total adendas: {formatNumber(addendums.total_addendums)} (
              {formatPercent(addendums.addendum_rate_pct)})
            </p>
          )}
        </ChartCard>
      </div>
    </>
  );
}
