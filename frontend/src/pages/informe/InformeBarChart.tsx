import { ChartCard } from "@/components/ChartCard";
import { ChartsLoadingPlaceholder } from "@/components/charts/ChartsLoadingPlaceholder";
import { useRecharts } from "@/components/charts/useRecharts";
import { formatNumber } from "@/lib/utils";
import type { SeriesPoint } from "@/api/informe";

type Props = {
  title: string;
  description?: string;
  data: SeriesPoint[];
  dataKey?: string;
  name?: string;
  color?: string;
  className?: string;
};

export function InformeBarChart({
  title,
  description,
  data,
  dataKey = "value",
  name = "Valor",
  color = "#1C457E",
  className,
}: Props) {
  const recharts = useRecharts();
  if (!recharts) return <ChartsLoadingPlaceholder />;

  const { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } = recharts;
  const chartData = data.map((d) => ({ label: d.label, [dataKey]: d.value }));

  return (
    <ChartCard title={title} description={description} className={className}>
      {data.length === 0 ? (
        <p className="py-12 text-center text-sm text-ps-gray700/60">Sin datos para los filtros.</p>
      ) : (
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={chartData} margin={{ bottom: 40 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
            <XAxis dataKey="label" tick={{ fontSize: 10 }} interval={0} angle={-18} textAnchor="end" height={60} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip formatter={(value: number) => formatNumber(value)} />
            <Bar dataKey={dataKey} fill={color} name={name} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  );
}
