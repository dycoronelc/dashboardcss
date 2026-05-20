import { useId, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, Filter, RotateCcw } from "lucide-react";
import { fetchFilterOptions } from "@/api/dashboard";
import { useFilters, type FilterState } from "@/context/FilterContext";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { ExportButton } from "@/components/ExportButton";
import type { ExportReport } from "@/api/exports";
import { cn, defaultDateRange } from "@/lib/utils";

function countActiveFilters(filters: FilterState): number {
  const defaults = defaultDateRange();
  let count = 0;

  if (filters.date_from !== defaults.dateFrom || filters.date_to !== defaults.dateTo) {
    count += 1;
  }
  if (filters.site_id != null) count += 1;
  if (filters.modality_id != null) count += 1;
  if (filters.patient_class_id != null) count += 1;
  if (filters.study_id != null) count += 1;
  if (filters.equipment_id != null) count += 1;
  if (filters.radiologist_id != null) count += 1;
  if (filters.technologist_id != null) count += 1;
  if (filters.status_group) count += 1;

  return count;
}

function FilterSelect({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { id: number | string; label: string }[];
}) {
  const selectId = useId();
  return (
    <label htmlFor={selectId} className="flex flex-col gap-1 text-xs font-medium text-ps-gray700/80">
      {label}
      <Select id={selectId} value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Todos</option>
        {options.map((o) => (
          <option key={o.id} value={String(o.id)}>
            {o.label}
          </option>
        ))}
      </Select>
    </label>
  );
}

type FilterBarProps = {
  exportReport?: ExportReport;
};

export function FilterBar({ exportReport }: FilterBarProps) {
  const { filters, setFilters, resetFilters } = useFilters();
  const { isAdmin, isManager } = useAuth();
  const [expanded, setExpanded] = useState(true);

  const optionsQuery = useQuery({
    queryKey: ["dashboard", "filter-options"],
    queryFn: fetchFilterOptions,
    staleTime: 5 * 60_000,
  });

  const activeCount = useMemo(() => countActiveFilters(filters), [filters]);
  const hasActiveFilters = activeCount > 0;

  const opts = optionsQuery.data;
  const showStaff = isAdmin || isManager;
  const dateFromId = useId();
  const dateToId = useId();
  const statusId = useId();

  return (
    <div
      className={cn(
        "rounded-xl border bg-white shadow-card transition-colors",
        hasActiveFilters ? "border-ps-teal/40 ring-1 ring-ps-teal/20" : "border-ps-blue/10",
      )}
    >
      <div className="flex items-center justify-between gap-3 px-4 py-3">
        <div className="flex min-w-0 items-center gap-2">
          <span
            className={cn(
              "relative flex size-9 shrink-0 items-center justify-center rounded-lg",
              hasActiveFilters ? "bg-ps-teal/15 text-ps-teal" : "bg-ps-aqua text-ps-navy",
            )}
            title={hasActiveFilters ? `${activeCount} filtro(s) aplicado(s)` : "Sin filtros adicionales"}
          >
            <Filter size={18} />
            {hasActiveFilters && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-ps-teal px-1 text-[10px] font-bold text-white">
                {activeCount}
              </span>
            )}
          </span>
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-ps-navy">Filtros</h2>
            {!expanded && hasActiveFilters && (
              <p className="truncate text-xs text-ps-teal">
                {activeCount} filtro{activeCount !== 1 ? "s" : ""} aplicado
                {activeCount !== 1 ? "s" : ""}
              </p>
            )}
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1">
          {exportReport && <ExportButton report={exportReport} />}
          {hasActiveFilters && (
            <Button
              type="button"
              variant="ghost"
              className="!px-2 !py-1 text-xs"
              onClick={resetFilters}
              title="Restablecer filtros"
            >
              <RotateCcw size={14} />
              <span className="hidden sm:inline">Restablecer</span>
            </Button>
          )}
          <button
            type="button"
            className="flex size-9 items-center justify-center rounded-lg text-ps-navy transition hover:bg-ps-aqua"
            onClick={() => setExpanded((e) => !e)}
            aria-expanded={expanded}
            aria-label={expanded ? "Ocultar filtros" : "Mostrar filtros"}
            title={expanded ? "Ocultar filtros" : "Mostrar filtros"}
          >
            {expanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
          </button>
        </div>
      </div>

      {expanded && (
        <div className="grid gap-3 border-t border-ps-blue/10 px-4 pb-4 pt-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-6">
          <label htmlFor={dateFromId} className="flex flex-col gap-1 text-xs font-medium text-ps-gray700/80">
            Desde
            <Input
              id={dateFromId}
              type="date"
              value={filters.date_from}
              onChange={(e) => setFilters({ date_from: e.target.value })}
            />
          </label>
          <label htmlFor={dateToId} className="flex flex-col gap-1 text-xs font-medium text-ps-gray700/80">
            Hasta
            <Input
              id={dateToId}
              type="date"
              value={filters.date_to}
              onChange={(e) => setFilters({ date_to: e.target.value })}
            />
          </label>
          {opts && (
            <>
              <FilterSelect
                label="Sede"
                value={filters.site_id != null ? String(filters.site_id) : ""}
                onChange={(v) => setFilters({ site_id: v ? Number(v) : undefined })}
                options={opts.sites}
              />
              <FilterSelect
                label="Modalidad"
                value={filters.modality_id != null ? String(filters.modality_id) : ""}
                onChange={(v) => setFilters({ modality_id: v ? Number(v) : undefined })}
                options={opts.modalities}
              />
              <FilterSelect
                label="Tipo paciente"
                value={filters.patient_class_id != null ? String(filters.patient_class_id) : ""}
                onChange={(v) =>
                  setFilters({ patient_class_id: v ? Number(v) : undefined })
                }
                options={opts.patient_classes}
              />
              <FilterSelect
                label="Equipo"
                value={filters.equipment_id != null ? String(filters.equipment_id) : ""}
                onChange={(v) => setFilters({ equipment_id: v ? Number(v) : undefined })}
                options={opts.equipment}
              />
              {showStaff && (
                <>
                  <FilterSelect
                    label="Radiólogo"
                    value={filters.radiologist_id != null ? String(filters.radiologist_id) : ""}
                    onChange={(v) =>
                      setFilters({ radiologist_id: v ? Number(v) : undefined })
                    }
                    options={opts.radiologists}
                  />
                  <FilterSelect
                    label="Técnico"
                    value={filters.technologist_id != null ? String(filters.technologist_id) : ""}
                    onChange={(v) =>
                      setFilters({ technologist_id: v ? Number(v) : undefined })
                    }
                    options={opts.technologists}
                  />
                </>
              )}
              <label htmlFor={statusId} className="flex flex-col gap-1 text-xs font-medium text-ps-gray700/80">
                Estado
                <Select
                  id={statusId}
                  value={filters.status_group ?? ""}
                  onChange={(e) =>
                    setFilters({ status_group: e.target.value || undefined })
                  }
                >
                  <option value="">Todos</option>
                  {opts.status_groups.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </Select>
              </label>
            </>
          )}
        </div>
      )}
    </div>
  );
}
