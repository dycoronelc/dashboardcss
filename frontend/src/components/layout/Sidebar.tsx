import { NavLink } from "react-router-dom";

import { ScrollText, Settings, Users } from "lucide-react";

import { cn } from "@/lib/utils";

import { useAuth } from "@/context/AuthContext";

import { BrandLogo } from "@/components/BrandLogo";

import { INFORME_SECTIONS } from "@/config/navigation";



const navLinkClass = ({ isActive }: { isActive: boolean }) =>

  cn(

    "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition",

    isActive

      ? "border-l-[3px] border-css-red bg-white/15 pl-[9px] text-white shadow-sm"

      : "border-l-[3px] border-transparent pl-3 text-white/85 hover:bg-white/10 hover:text-white",

  );



export function Sidebar({ collapsed }: { collapsed: boolean }) {

  const { isAdmin } = useAuth();



  return (

    <aside

      className={cn(

        "flex h-full flex-col bg-css-blue text-white shadow-brand transition-all",

        collapsed ? "w-[72px]" : "w-72",

      )}

    >

      <div

        className={cn(

          "app-shell-header border-b-4 border-css-red",

          collapsed && "justify-center px-3",

        )}

      >

        <BrandLogo variant={collapsed ? "compact" : "header"} className={collapsed ? "mx-auto" : undefined} />

      </div>



      <nav className="flex-1 space-y-1 overflow-y-auto p-3">

        <p

          className={cn(

            "px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-white/55",

            collapsed && "sr-only",

          )}

        >

          Informes

        </p>

        {INFORME_SECTIONS.map((section) => {

          const Icon = section.icon;

          return (

            <NavLink

              key={section.id}

              to={section.path}

              className={navLinkClass}

              title={section.label}

            >

              <Icon size={20} className="shrink-0" />

              {!collapsed && <span className="leading-snug">{section.label}</span>}

            </NavLink>

          );

        })}



        {isAdmin && (

          <>

            <p

              className={cn(

                "mt-4 px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-white/55",

                collapsed && "sr-only",

              )}

            >

              Administración

            </p>

            <NavLink to="/app/admin/usuarios" className={navLinkClass} title="Usuarios">

              <Users size={20} />

              {!collapsed && <span>Usuarios</span>}

            </NavLink>

            <NavLink to="/app/admin/etl" className={navLinkClass} title="ETL">

              <Settings size={20} />

              {!collapsed && <span>ETL</span>}

            </NavLink>

            <NavLink to="/app/admin/auditoria" className={navLinkClass} title="Auditoría">

              <ScrollText size={20} />

              {!collapsed && <span>Auditoría</span>}

            </NavLink>

          </>

        )}

      </nav>



      <div className="border-t border-white/15 px-3 py-3 text-center">

        {!collapsed && (

          <p className="text-[10px] leading-snug text-white/50">www.css.gob.pa · Uso interno</p>

        )}

      </div>

    </aside>

  );

}


