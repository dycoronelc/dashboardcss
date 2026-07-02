import { useId, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchEtlRuns, triggerEtl } from "@/api/etl";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import { formatDateTime, formatNumber } from "@/lib/utils";

const ETL_ERROR_MESSAGE =
  "Ocurrió un error al ejecutar el proceso ETL. Por favor, contacte a soporte.";

function statusColor(status: string) {
  const s = status.toUpperCase();
  if (s === "SUCCESS" || s === "COMPLETED") return "text-ps-teal";
  if (s === "FAILED") return "text-ps-red";
  if (s === "RUNNING" || s === "PARTIAL") return "text-ps-gold";
  return "text-ps-gray700";
}

export function EtlPage() {
  const qc = useQueryClient();
  const lookbackId = useId();
  const [lookback, setLookback] = useState(45);
  const [result, setResult] = useState<string | null>(null);

  const runsQuery = useQuery({
    queryKey: ["etl", "runs"],
    queryFn: () => fetchEtlRuns(30),
    refetchInterval: 30_000,
  });

  const runMutation = useMutation({
    mutationFn: (asyncRun: boolean) => triggerEtl(lookback, asyncRun),
    onSuccess: (res) => {
      const msg =
        res.status.toUpperCase() === "FAILED" ? ETL_ERROR_MESSAGE : `${res.status}: ${res.message}`;
      setResult(msg);
      qc.invalidateQueries({ queryKey: ["etl", "runs"] });
      qc.invalidateQueries({ queryKey: ["informe", "filter-options"] });
      qc.invalidateQueries({ queryKey: ["capacity", "filter-options"] });
    },
    onError: () => {
      setResult(ETL_ERROR_MESSAGE);
    },
  });

  if (runsQuery.isLoading) return <PageLoading />;
  if (runsQuery.error) {
    return <ErrorBanner message="No se pudo cargar el historial ETL." />;
  }

  const last = runsQuery.data?.items[0];

  return (
    <div className="space-y-4">
      <Card>
        <h3 className="font-semibold text-ps-navy">Ejecutar ETL</h3>
        <p className="mt-1 text-sm text-ps-gray700/70">
          Reprocesa datos desde Oracle hacia PostgreSQL.
        </p>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <label htmlFor={lookbackId} className="text-sm">
            Días lookback
            <Input
              id={lookbackId}
              type="number"
              min={1}
              max={365}
              className="mt-1 w-28"
              value={lookback}
              onChange={(e) => setLookback(Number(e.target.value))}
            />
          </label>
          <Button onClick={() => runMutation.mutate(false)} disabled={runMutation.isPending}>
            Ejecutar ahora
          </Button>
          <Button variant="secondary" onClick={() => runMutation.mutate(true)} disabled={runMutation.isPending}>
            Ejecutar en segundo plano
          </Button>
        </div>
        {result && <p className="mt-3 text-sm text-ps-teal">{result}</p>}
      </Card>

      {last && (
        <Card>
          <h3 className="font-semibold text-ps-navy">Última corrida</h3>
          <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-ps-gray700/60">Estado</dt>
              <dd className={`font-medium ${statusColor(last.status)}`}>{last.status}</dd>
            </div>
            <div>
              <dt className="text-ps-gray700/60">Finalizado</dt>
              <dd>{formatDateTime(last.finished_at)}</dd>
            </div>
            <div>
              <dt className="text-ps-gray700/60">Extraídos</dt>
              <dd>{formatNumber(last.extracted_count ?? undefined)}</dd>
            </div>
            <div>
              <dt className="text-ps-gray700/60">Insertados</dt>
              <dd>{formatNumber(last.inserted_count ?? undefined)}</dd>
            </div>
            <div>
              <dt className="text-ps-gray700/60">Omitidos</dt>
              <dd>{formatNumber(last.skipped_count ?? undefined)}</dd>
            </div>
            {last.status.toUpperCase() === "FAILED" && (
              <div className="sm:col-span-2">
                <dt className="text-ps-red">Error</dt>
                <dd className="text-ps-red">{ETL_ERROR_MESSAGE}</dd>
              </div>
            )}
          </dl>
        </Card>
      )}

      <Card className="overflow-x-auto !p-0">
        <table className="w-full text-sm">
          <thead className="bg-ps-aqua/40 text-left text-xs uppercase text-ps-gray700/70">
            <tr>
              <th className="px-4 py-3">Inicio</th>
              <th className="px-4 py-3">Fin</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3">Extraídos</th>
              <th className="px-4 py-3">Insertados</th>
              <th className="px-4 py-3">Omitidos</th>
            </tr>
          </thead>
          <tbody>
            {runsQuery.data?.items.map((r) => (
              <tr key={r.run_id} className="border-t border-ps-aqua/30">
                <td className="px-4 py-3 text-xs">{formatDateTime(r.started_at)}</td>
                <td className="px-4 py-3 text-xs">{formatDateTime(r.finished_at)}</td>
                <td className={`px-4 py-3 font-medium ${statusColor(r.status)}`}>{r.status}</td>
                <td className="px-4 py-3">{formatNumber(r.extracted_count ?? undefined)}</td>
                <td className="px-4 py-3">{formatNumber(r.inserted_count ?? undefined)}</td>
                <td className="px-4 py-3">{formatNumber(r.skipped_count ?? undefined)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
