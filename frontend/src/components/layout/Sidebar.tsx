import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Clock,
  LayoutDashboard,
  ScrollText,
  Settings,
  Users,
  Wrench,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/context/AuthContext";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  cn(
    "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition",
    isActive
      ? "bg-ps-teal text-white shadow-sm"
      : "text-white/80 hover:bg-white/10 hover:text-white",
  );

export function Sidebar({ collapsed }: { collapsed: boolean }) {
  const { isAdmin, isManager } = useAuth();
  const canViewStaffProductivity = isAdmin || isManager;

  return (
    <aside
      className={cn(
        "flex h-full flex-col bg-gradient-to-b from-ps-navy to-ps-blue text-white transition-all",
        collapsed ? "w-[72px]" : "w-64",
      )}
    >
      <div className="border-b border-white/10 p-4">
        <img
          src="/logo_web_main.svg"
          alt="Pacífica Salud"
          className={cn("mx-auto brightness-0 invert", collapsed ? "h-8 w-8 object-contain" : "h-10")}
        />
        {!collapsed && (
          <p className="mt-2 text-center text-xs font-medium text-white/70">
            Radiología · Dashboard
          </p>
        )}
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        <p className={cn("px-3 py-1 text-[10px] uppercase tracking-wider text-white/50", collapsed && "sr-only")}>
          Analítica
        </p>
        <NavLink to="/app/dashboard/ejecutivo" className={navLinkClass} title="Ejecutivo">
          <LayoutDashboard size={20} />
          {!collapsed && <span>Ejecutivo</span>}
        </NavLink>
        <NavLink to="/app/dashboard/operativo" className={navLinkClass} title="Operativo">
          <Activity size={20} />
          {!collapsed && <span>Operativo</span>}
        </NavLink>
        <NavLink to="/app/dashboard/tiempos" className={navLinkClass} title="Tiempos">
          <Clock size={20} />
          {!collapsed && <span>Tiempos</span>}
        </NavLink>
        {canViewStaffProductivity && (
          <NavLink to="/app/dashboard/productividad" className={navLinkClass} title="Productividad">
            <BarChart3 size={20} />
            {!collapsed && <span>Productividad</span>}
          </NavLink>
        )}
        <NavLink to="/app/dashboard/utilizacion" className={navLinkClass} title="Utilización">
          <Wrench size={20} />
          {!collapsed && <span>Utilización</span>}
        </NavLink>

        {isAdmin && (
          <>
            <p className={cn("mt-4 px-3 py-1 text-[10px] uppercase tracking-wider text-white/50", collapsed && "sr-only")}>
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
    </aside>
  );
}
