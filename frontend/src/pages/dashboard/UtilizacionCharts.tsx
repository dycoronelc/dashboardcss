import { ChartCard } from "@/components/ChartCard";
import { ChartsLoadingPlaceholder } from "@/components/charts/ChartsLoadingPlaceholder";
import { useRecharts } from "@/components/charts/useRecharts";
import type { EquipmentUtilizationRow } from "@/types/api";

type Props = {
  rows: EquipmentUtilizationRow[];
  byModality: { modality: string; count: number }[];
  monthlyData: { periodo: string; realizados: number; informados: number }[];
};

export default function UtilizacionCharts({ rows, byModality, monthlyData }: Props) {
  const recharts = useRecharts();
  if (!recharts) return <ChartsLoadingPlaceholder />;

  const { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } =
    recharts;

  return (
    <>
      <ChartCard title="Estudios por equipo">
        <ResponsiveContainer width="100%" height={360}>
          <BarChart data={rows.slice(0, 15)}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
            <XAxis dataKey="equipment_name" tick={{ fontSize: 9 }} interval={0} angle={-25} textAnchor="end" height={80} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Bar dataKey="performed_count" fill="#00a6a6" name="Estudios" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Modalidad vs volumen">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={byModality}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="modality" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#003b71" name="Estudios" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Tendencia mensual">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={monthlyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="periodo" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="realizados" fill="#00a6a6" name="Realizados" />
              <Bar dataKey="informados" fill="#003b71" name="Informados" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </>
  );
}
