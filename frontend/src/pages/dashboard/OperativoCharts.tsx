import { ChartCard } from "@/components/ChartCard";
import { ChartsLoadingPlaceholder } from "@/components/charts/ChartsLoadingPlaceholder";
import { useRecharts } from "@/components/charts/useRecharts";
import type { EquipmentUtilizationRow, SiteMetric } from "@/types/api";

type Props = {
  sites: SiteMetric[];
  dailyBySite: { fecha: string; realizados: number; informados: number }[];
  topEquipment: EquipmentUtilizationRow[];
};

export default function OperativoCharts({ sites, dailyBySite, topEquipment }: Props) {
  const recharts = useRecharts();
  if (!recharts) return <ChartsLoadingPlaceholder />;

  const { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } = recharts;

  return (
    <>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="Productividad por sede">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={sites}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="site_name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="performed_count" fill="#00a6a6" name="Realizados" radius={[4, 4, 0, 0]} />
              <Bar dataKey="reported_count" fill="#003b71" name="Informados" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Tendencia diaria">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={dailyBySite}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis dataKey="fecha" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="realizados" fill="#00a6a6" name="Realizados" />
              <Bar dataKey="informados" fill="#003b71" name="Informados" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <ChartCard title="Utilización por equipo (top 10)">
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={topEquipment} layout="vertical" margin={{ left: 120 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
            <XAxis type="number" tick={{ fontSize: 11 }} />
            <YAxis type="category" dataKey="equipment_name" tick={{ fontSize: 10 }} width={110} />
            <Tooltip />
            <Bar dataKey="performed_count" fill="#0066a4" name="Estudios" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>
    </>
  );
}
