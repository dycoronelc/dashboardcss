import { ChartCard } from "@/components/ChartCard";
import { ChartsLoadingPlaceholder } from "@/components/charts/ChartsLoadingPlaceholder";
import { useRecharts } from "@/components/charts/useRecharts";
import { formatPercent } from "@/lib/utils";
import type { SlaComplianceResponse } from "@/types/api";

type Bucket = { name: string; value: number; fill: string };

type Props = {
  buckets: Bucket[];
  sla: SlaComplianceResponse | undefined;
};

export default function TiemposCharts({ buckets, sla }: Props) {
  const recharts = useRecharts();
  if (!recharts) return <ChartsLoadingPlaceholder />;

  const {
    Bar,
    BarChart,
    CartesianGrid,
    Cell,
    Pie,
    PieChart,
    ResponsiveContainer,
    Tooltip,
    XAxis,
    YAxis,
  } = recharts;

  return (
    <>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Distribución tiempo de informe">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={buckets}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="value" name="Estudios" radius={[4, 4, 0, 0]}>
                {buckets.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Cumplimiento SLA global">
          <div className="flex flex-col items-center justify-center py-6">
            <p className="text-4xl font-semibold text-ps-navy">
              {formatPercent(sla?.overall_compliance_pct)}
            </p>
            <p className="mt-2 text-sm text-ps-gray700/60">dentro de SLA</p>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie
                data={buckets}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={80}
                label
              >
                {buckets.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <ChartCard title="Cumplimiento por modalidad">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs uppercase text-ps-gray700/60">
                <th className="py-2">Modalidad</th>
                <th className="py-2">Dentro SLA</th>
                <th className="py-2">Fuera SLA</th>
                <th className="py-2">%</th>
              </tr>
            </thead>
            <tbody>
              {(sla?.by_modality ?? []).map((row) => (
                <tr key={row.group_name} className="border-b border-ps-aqua/40">
                  <td className="py-2">{row.group_name}</td>
                  <td className="py-2">{row.within_sla_count}</td>
                  <td className="py-2">{row.outside_sla_count}</td>
                  <td className="py-2 font-medium">{formatPercent(row.compliance_pct)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ChartCard>
    </>
  );
}
