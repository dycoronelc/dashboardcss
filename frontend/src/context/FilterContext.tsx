import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { defaultMonthRange } from "@/lib/utils";
import type { DashboardFiltersParams } from "@/types/api";

export type FilterState = {
  month_from: string;
  month_to: string;
  site_id?: number;
  modality_id?: number;
  patient_class_id?: number;
  study_id?: number;
  equipment_id?: number;
  radiologist_id?: number;
  technologist_id?: number;
  status_group?: string;
  ue_id?: number;
  shift_code?: string;
};

type FilterContextValue = {
  filters: FilterState;
  apiParams: DashboardFiltersParams;
  setFilters: (patch: Partial<FilterState>) => void;
  resetFilters: () => void;
};

const defaults = defaultMonthRange();

const initial: FilterState = {
  month_from: defaults.monthFrom,
  month_to: defaults.monthTo,
};

const FilterContext = createContext<FilterContextValue | null>(null);

export function FilterProvider({ children }: { children: ReactNode }) {
  const [filters, setFilterState] = useState<FilterState>(initial);

  const setFilters = useCallback((patch: Partial<FilterState>) => {
    setFilterState((prev) => ({ ...prev, ...patch }));
  }, []);

  const resetFilters = useCallback(() => {
    const d = defaultMonthRange();
    setFilterState({
      month_from: d.monthFrom,
      month_to: d.monthTo,
    });
  }, []);

  const apiParams = useMemo<DashboardFiltersParams>(
    () => ({
      month_from: filters.month_from,
      month_to: filters.month_to,
      site_id: filters.site_id,
      modality_id: filters.modality_id,
      patient_class_id: filters.patient_class_id,
      study_id: filters.study_id,
      equipment_id: filters.equipment_id,
      radiologist_id: filters.radiologist_id,
      technologist_id: filters.technologist_id,
      status_group: filters.status_group,
      ue_id: filters.ue_id,
      shift_code: filters.shift_code,
    }),
    [filters],
  );

  const value = useMemo(
    () => ({ filters, apiParams, setFilters, resetFilters }),
    [filters, apiParams, setFilters, resetFilters],
  );

  return <FilterContext.Provider value={value}>{children}</FilterContext.Provider>;
}

export function useFilters() {
  const ctx = useContext(FilterContext);
  if (!ctx) throw new Error("useFilters debe usarse dentro de FilterProvider");
  return ctx;
}
