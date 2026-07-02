import { useId, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, Filter, RotateCcw } from "lucide-react";
import { fetchInformeFilterOptions } from "@/api/informe";
import { useFilters, type FilterState } from "@/context/FilterContext";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { cn, defaultMonthRange } from "@/lib/utils";

function countActiveFilters(filters: FilterState): number {
  const defaults = defaultMonthRange();
  let count = 0;

  if (filters.month_from !== defaults.monthFrom || filters.month_to !== defaults.monthTo) {
    count += 1;
  }
  if (filters.ue_id != null) count += 1;
  if (filters.modality_id != null) count += 1;
  if (filters.shift_code) count += 1;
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

export function FilterBar() {
  const { filters, setFilters, resetFilters } = useFilters();
  const [expanded, setExpanded] = useState(true);

  const optionsQuery = useQuery({
    queryKey: ["informe", "filter-options"],
    queryFn: fetchInformeFilterOptions,
    staleTime: 5 * 60_000,
  });

  const activeCount = useMemo(() => countActiveFilters(filters), [filters]);
  const hasActiveFilters = activeCount > 0;
  const monthFromId = useId();
  const monthToId = useId();

  return (
    <div
      className={cn(
        "rounded-xl border bg-white shadow-card transition-colors",
        hasActiveFilters ? "border-css-teal/40 ring-1 ring-css-teal/20" : "border-css-blue/10",
      )}
    >
      <div className="flex items-center justify-between gap-3 px-4 py-3">
        <div className="flex min-w-0 items-center gap-2">
          <span
            className={cn(
              "relative flex size-9 shrink-0 items-center justify-center rounded-lg",
              hasActiveFilters ? "bg-css-teal/15 text-css-teal" : "bg-css-aqua text-css-navy",
            )}
          >
            <Filter size={18} />
            {hasActiveFilters && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-css-teal px-1 text-[10px] font-bold text-white">
                {activeCount}
              </span>
            )}
          </span>
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-css-navy">Filtros</h2>
            {!expanded && hasActiveFilters && (
              <p className="truncate text-xs text-css-teal">
                {activeCount} filtro{activeCount !== 1 ? "s" : ""} aplicado
                {activeCount !== 1 ? "s" : ""}
              </p>
            )}
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1">
          {hasActiveFilters && (
            <Button type="button" variant="ghost" className="!px-2 !py-1 text-xs" onClick={resetFilters}>
              <RotateCcw size={14} />
              <span className="hidden sm:inline">Restablecer</span>
            </Button>
          )}
          <button
            type="button"
            className="flex size-9 items-center justify-center rounded-lg text-css-navy transition hover:bg-css-aqua"
            onClick={() => setExpanded((e) => !e)}
            aria-expanded={expanded}
          >
            {expanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
          </button>
        </div>
      </div>

      {expanded && (
        <div className="grid gap-3 border-t border-css-blue/10 px-4 pb-4 pt-3 sm:grid-cols-2 lg:grid-cols-5">
          <label htmlFor={monthFromId} className="flex flex-col gap-1 text-xs font-medium text-ps-gray700/80">
            Mes desde
            <Input
              id={monthFromId}
              type="month"
              value={filters.month_from}
              onChange={(e) => setFilters({ month_from: e.target.value })}
            />
          </label>
          <label htmlFor={monthToId} className="flex flex-col gap-1 text-xs font-medium text-ps-gray700/80">
            Mes hasta
            <Input
              id={monthToId}
              type="month"
              value={filters.month_to}
              onChange={(e) => setFilters({ month_to: e.target.value })}
            />
          </label>
          {optionsQuery.data && (
            <>
              <FilterSelect
                label="Unidad ejecutora"
                value={filters.ue_id != null ? String(filters.ue_id) : ""}
                onChange={(v) => setFilters({ ue_id: v ? Number(v) : undefined })}
                options={optionsQuery.data.executing_units}
              />
              <FilterSelect
                label="Modalidad"
                value={filters.modality_id != null ? String(filters.modality_id) : ""}
                onChange={(v) => setFilters({ modality_id: v ? Number(v) : undefined })}
                options={optionsQuery.data.modalities}
              />
              <FilterSelect
                label="Turno"
                value={filters.shift_code ?? ""}
                onChange={(v) => setFilters({ shift_code: v || undefined })}
                options={optionsQuery.data.shifts}
              />
            </>
          )}
        </div>
      )}
    </div>
  );
}
