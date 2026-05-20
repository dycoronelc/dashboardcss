import { useState } from "react";
import { Download } from "lucide-react";
import { downloadExportCsv, type ExportReport } from "@/api/exports";
import { useFilters } from "@/context/FilterContext";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/Button";

type Props = {
  report: ExportReport;
  label?: string;
};

export function ExportButton({ report, label = "Exportar CSV" }: Props) {
  const { apiParams } = useFilters();
  const { hasRole } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canExport = hasRole("admin", "radiologia_manager");
  if (!canExport) return null;

  const handleExport = async () => {
    setError(null);
    setLoading(true);
    try {
      await downloadExportCsv(report, apiParams);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al exportar.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="inline-flex flex-col items-end">
      <Button
        type="button"
        variant="secondary"
        className="!px-2 !py-1 text-xs"
        onClick={handleExport}
        disabled={loading}
        title={label}
      >
        <Download size={14} />
        {loading ? "Exportando…" : label}
      </Button>
      {error && <span className="mt-1 text-xs text-ps-red">{error}</span>}
    </div>
  );
}
