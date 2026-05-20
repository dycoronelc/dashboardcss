import { useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, LogOut, Menu } from "lucide-react";
import { fetchFilterOptions } from "@/api/dashboard";
import { useAuth } from "@/context/AuthContext";
import { FilterProvider } from "@/context/FilterContext";
import { FilterBar } from "@/components/FilterBar";
import type { ExportReport } from "@/api/exports";
import { Sidebar } from "@/components/layout/Sidebar";
import { Button } from "@/components/ui/Button";
import { formatDateTime } from "@/lib/utils";

const EXPORT_BY_PATH: Record<string, ExportReport> = {
  "/app/dashboard/ejecutivo": "summary",
  "/app/dashboard/operativo": "sites",
  "/app/dashboard/tiempos": "timeliness",
  "/app/dashboard/productividad": "productivity-radiologists",
  "/app/dashboard/utilizacion": "equipment-utilization",
};

const PAGE_TITLES: Record<string, string> = {
  "/app/dashboard/ejecutivo": "Dashboard Ejecutivo",
  "/app/dashboard/operativo": "Dashboard Operativo",
  "/app/dashboard/tiempos": "Tiempos y SLA",
  "/app/dashboard/productividad": "Productividad",
  "/app/dashboard/utilizacion": "Utilización de equipos",
  "/app/admin/usuarios": "Administración de usuarios",
  "/app/admin/etl": "Administración ETL",
  "/app/admin/auditoria": "Auditoría de seguridad",
};

function LayoutShell() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const location = useLocation();

  const optionsQuery = useQuery({
    queryKey: ["dashboard", "filter-options"],
    queryFn: fetchFilterOptions,
    staleTime: 5 * 60_000,
  });

  const title = PAGE_TITLES[location.pathname] ?? "Radiología";
  const lastEtl = optionsQuery.data?.last_etl_run;

  return (
    <div className="flex min-h-screen bg-ps-gray50">
      <div
        className={`fixed inset-y-0 left-0 z-40 transform transition-transform lg:relative lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <Sidebar collapsed={collapsed} />
      </div>
      {mobileOpen && (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={() => setMobileOpen(false)}
          aria-label="Cerrar menú"
        />
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 border-b border-ps-blue/10 bg-white/95 backdrop-blur">
          <div className="flex items-center justify-between gap-4 px-4 py-3 lg:px-6">
            <div className="flex items-center gap-2">
              <button
                type="button"
                className="rounded-lg p-2 text-ps-navy hover:bg-ps-aqua lg:hidden"
                onClick={() => setMobileOpen(true)}
              >
                <Menu size={20} />
              </button>
              <button
                type="button"
                className="hidden rounded-lg p-2 text-ps-navy hover:bg-ps-aqua lg:block"
                onClick={() => setCollapsed((c) => !c)}
              >
                {collapsed ? <ChevronRight size={20} /> : <ChevronLeft size={20} />}
              </button>
              <div>
                <h1 className="text-lg font-semibold text-ps-navy">{title}</h1>
                <p className="text-xs text-ps-gray700/60">
                  Última ETL:{" "}
                  {lastEtl?.finished_at
                    ? formatDateTime(lastEtl.finished_at)
                    : "Sin datos"}
                  {lastEtl?.status && ` · ${lastEtl.status}`}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="hidden text-right sm:block">
                <p className="text-sm font-medium text-ps-navy">{user?.full_name}</p>
                <p className="text-xs text-ps-gray700/60">{user?.role}</p>
              </div>
              <Button variant="ghost" onClick={() => logout()} title="Cerrar sesión">
                <LogOut size={18} />
              </Button>
            </div>
          </div>
        </header>

        <main className="flex-1 space-y-4 p-4 lg:p-6">
          {!location.pathname.startsWith("/app/admin") && (
            <FilterBar exportReport={EXPORT_BY_PATH[location.pathname]} />
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export function AppLayout() {
  return (
    <FilterProvider>
      <LayoutShell />
    </FilterProvider>
  );
}
