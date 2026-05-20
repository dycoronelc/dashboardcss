import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchAuditEvents } from "@/api/audit";
import { Card } from "@/components/ui/Card";
import { Select } from "@/components/ui/Select";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import { formatDateTime } from "@/lib/utils";

const EVENT_TYPE_OPTIONS = [
  "login_success",
  "login_failed",
  "logout",
  "user_created",
  "user_updated",
  "user_deactivated",
  "user_activated",
  "user_password_reset_forced",
  "export_csv",
  "etl_triggered",
] as const;

export function AuditoriaPage() {
  const [eventType, setEventType] = useState("");
  const [page, setPage] = useState(0);
  const limit = 30;

  const query = useQuery({
    queryKey: ["audit", "events", eventType, page],
    queryFn: () =>
      fetchAuditEvents({
        limit,
        offset: page * limit,
        event_type: eventType || undefined,
      }),
  });

  if (query.isLoading) return <PageLoading />;
  if (query.error) {
    return <ErrorBanner message="No se pudo cargar la auditoría." />;
  }

  const total = query.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <div className="space-y-4">
      <Card>
        <div className="flex flex-wrap items-end gap-4">
          <label className="text-sm font-medium text-ps-navy">
            Tipo de evento
            <Select
              className="mt-1 w-56"
              value={eventType}
              onChange={(e) => {
                setEventType(e.target.value);
                setPage(0);
              }}
            >
              <option value="">Todos</option>
              {EVENT_TYPE_OPTIONS.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </Select>
          </label>
          <p className="text-sm text-ps-gray700/70">{total} evento(s)</p>
        </div>
      </Card>

      <Card className="overflow-x-auto !p-0">
        <table className="w-full text-sm">
          <thead className="bg-ps-aqua/40 text-left text-xs uppercase text-ps-gray700/70">
            <tr>
              <th className="px-4 py-3">Fecha</th>
              <th className="px-4 py-3">Evento</th>
              <th className="px-4 py-3">Usuario</th>
              <th className="px-4 py-3">IP</th>
              <th className="px-4 py-3">Recurso</th>
              <th className="px-4 py-3">Detalle</th>
            </tr>
          </thead>
          <tbody>
            {query.data?.items.map((e) => (
              <tr key={e.event_id} className="border-t border-ps-aqua/30 align-top">
                <td className="whitespace-nowrap px-4 py-3 text-xs">
                  {formatDateTime(e.created_at)}
                </td>
                <td className="px-4 py-3 font-medium text-ps-navy">{e.event_type}</td>
                <td className="px-4 py-3 text-xs">{e.user_id ?? "—"}</td>
                <td className="px-4 py-3 text-xs">{e.ip_address ?? "—"}</td>
                <td className="px-4 py-3 text-xs">
                  {e.resource_type ? `${e.resource_type}:${e.resource_id ?? ""}` : "—"}
                </td>
                <td className="max-w-xs px-4 py-3 text-xs text-ps-gray700/80">
                  <pre className="whitespace-pre-wrap break-all">
                    {JSON.stringify(e.details, null, 0)}
                  </pre>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <div className="flex items-center justify-between">
        <button
          type="button"
          className="rounded-lg px-3 py-1 text-sm text-ps-navy hover:bg-ps-aqua disabled:opacity-40"
          disabled={page === 0}
          onClick={() => setPage((p) => p - 1)}
        >
          Anterior
        </button>
        <span className="text-sm text-ps-gray700/70">
          Página {page + 1} de {totalPages}
        </span>
        <button
          type="button"
          className="rounded-lg px-3 py-1 text-sm text-ps-navy hover:bg-ps-aqua disabled:opacity-40"
          disabled={page + 1 >= totalPages}
          onClick={() => setPage((p) => p + 1)}
        >
          Siguiente
        </button>
      </div>
    </div>
  );
}
