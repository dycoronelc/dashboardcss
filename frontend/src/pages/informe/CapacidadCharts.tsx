import { ChartCard } from "@/components/ChartCard";
import { ChartsLoadingPlaceholder } from "@/components/charts/ChartsLoadingPlaceholder";
import { useRecharts } from "@/components/charts/useRecharts";
import { formatNumber, formatPercent } from "@/lib/utils";

type ModalityRow = {
  modality: string;
  real: number;
  instalada: number;
  utilizacion: number | null;
  cuello: string;
};

type ResourceRow = {
  recurso: string;
  capacidad: number;
  isBottleneck: boolean;
};

type Props = {
  modalityRows: ModalityRow[];
  resourceRows: ResourceRow[];
};

export default function CapacidadCharts({ modalityRows, resourceRows }: Props) {
  const recharts = useRecharts();
  if (!recharts) return <ChartsLoadingPlaceholder />;

  const {
    Bar,
    BarChart,
    CartesianGrid,
    Cell,
    Legend,
    ReferenceLine,
    ResponsiveContainer,
    Tooltip,
    XAxis,
    YAxis,
  } = recharts;

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <ChartCard
        title="Real vs capacidad instalada"
        description="Por modalidad normativa (norma CSS × 80%)"
      >
        {modalityRows.length === 0 ? (
          <p className="py-12 text-center text-sm text-ps-gray700/60">
            Sin datos para los filtros seleccionados.
          </p>
        ) : (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={modalityRows} margin={{ bottom: 48 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis
                dataKey="modality"
                tick={{ fontSize: 10 }}
                interval={0}
                angle={-18}
                textAnchor="end"
                height={70}
              />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(value: number, name: string) => [formatNumber(value), name]} />
              <Legend />
              <Bar dataKey="real" fill="#00a6a6" name="Realizados" radius={[4, 4, 0, 0]} />
              <Bar
                dataKey="instalada"
                fill="#003b71"
                name="Capacidad instalada"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        )}
      </ChartCard>

      <ChartCard
        title="Capacidad por recurso"
        description="El recurso más bajo (dorado) define la capacidad instalada"
      >
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={resourceRows} layout="vertical" margin={{ left: 12, right: 24 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" horizontal={false} />
            <XAxis type="number" tick={{ fontSize: 11 }} />
            <YAxis type="category" dataKey="recurso" tick={{ fontSize: 12 }} width={80} />
            <Tooltip
              formatter={(value: number) => [formatNumber(Math.round(value)), "Capacidad"]}
            />
            <Bar dataKey="capacidad" name="Capacidad (estudios)" radius={[0, 4, 4, 0]}>
              {resourceRows.map((row) => (
                <Cell key={row.recurso} fill={row.isBottleneck ? "#c4a035" : "#003b71"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="Utilización por modalidad"
        description="Realizado ÷ capacidad instalada"
        className="lg:col-span-2"
      >
        {modalityRows.length === 0 ? (
          <p className="py-12 text-center text-sm text-ps-gray700/60">
            Sin datos para los filtros seleccionados.
          </p>
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={modalityRows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6f7f7" />
              <XAxis
                dataKey="modality"
                tick={{ fontSize: 10 }}
                interval={0}
                angle={-18}
                textAnchor="end"
                height={70}
              />
              <YAxis tick={{ fontSize: 11 }} unit="%" />
              <Tooltip
                formatter={(value) =>
                  formatPercent(typeof value === "number" ? value : Number(value))
                }
                labelFormatter={(label) => String(label)}
              />
              <ReferenceLine
                y={100}
                stroke="#c0392b"
                strokeDasharray="4 4"
                label={{ value: "100% norma", position: "right", fill: "#c0392b", fontSize: 10 }}
              />
              <Bar dataKey="utilizacion" name="Utilización %" radius={[4, 4, 0, 0]}>
                {modalityRows.map((row) => (
                  <Cell
                    key={row.modality}
                    fill={(row.utilizacion ?? 0) > 100 ? "#c0392b" : "#0066a4"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </ChartCard>
    </div>
  );
}
