import { useState } from "react";

import { Outlet, useLocation } from "react-router-dom";

import { ChevronLeft, ChevronRight, LogOut, Menu } from "lucide-react";

import { useAuth } from "@/context/AuthContext";

import { FilterProvider } from "@/context/FilterContext";

import { FilterBar } from "@/components/FilterBar";

import { BrandLogo } from "@/components/BrandLogo";

import { Sidebar } from "@/components/layout/Sidebar";

import { Button } from "@/components/ui/Button";

import { APP_BRAND, findSectionByPath } from "@/config/navigation";



const ADMIN_TITLES: Record<string, string> = {

  "/app/admin/usuarios": "Administración de usuarios",

  "/app/admin/etl": "Administración ETL",

  "/app/admin/auditoria": "Auditoría de seguridad",

};



function LayoutShell() {

  const [collapsed, setCollapsed] = useState(false);

  const [mobileOpen, setMobileOpen] = useState(false);

  const { user, logout } = useAuth();

  const location = useLocation();



  const isInforme = location.pathname.startsWith("/app/informe");

  const section = findSectionByPath(location.pathname);



  const title =

    section?.label ??

    ADMIN_TITLES[location.pathname] ??

    APP_BRAND.title;



  return (

    <div className="flex min-h-screen flex-col bg-css-surface">

      <div className="css-brand-bar" />

      <div className="flex min-h-0 flex-1">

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

          <header className="app-shell-header sticky top-0 z-20 justify-between gap-4 border-b border-css-blue/15 shadow-sm">

            <div className="flex min-w-0 flex-1 items-center justify-between gap-4">

              <div className="flex min-w-0 items-center gap-3">

                <button

                  type="button"

                  className="rounded-lg p-2 text-css-navy hover:bg-css-aqua lg:hidden"

                  onClick={() => setMobileOpen(true)}

                >

                  <Menu size={20} />

                </button>

                <button

                  type="button"

                  className="hidden rounded-lg p-2 text-css-navy hover:bg-css-aqua lg:block"

                  onClick={() => setCollapsed((c) => !c)}

                >

                  {collapsed ? <ChevronRight size={20} /> : <ChevronLeft size={20} />}

                </button>

                <div className="hidden shrink-0 sm:block">

                  <BrandLogo variant="header" />

                </div>

                <div className="min-w-0 border-l border-css-blue/10 pl-3">

                  <h1 className="truncate text-lg font-semibold text-css-navy">{title}</h1>

                  <p className="truncate text-xs text-ps-gray700/60">

                    {APP_BRAND.subtitle}

                    {isInforme && " · Datos vía ETL nocturno"}

                  </p>

                </div>

              </div>

              <div className="flex items-center gap-3">

                <div className="hidden text-right sm:block">

                  <p className="text-sm font-medium text-css-navy">{user?.full_name}</p>

                  <p className="text-xs text-ps-gray700/60">{user?.role}</p>

                </div>

                <Button variant="ghost" onClick={() => logout()} title="Cerrar sesión">

                  <LogOut size={18} />

                </Button>

              </div>

            </div>

          </header>



          <main className="flex-1 space-y-4 p-4 lg:p-6">

            {isInforme && <FilterBar />}

            <Outlet />

          </main>

        </div>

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


