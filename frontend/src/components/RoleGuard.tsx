import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { DEFAULT_INFORME_PATH } from "@/config/navigation";
import type { UserRole } from "@/types/api";

export function RoleGuard({ roles }: { roles: UserRole[] }) {
  const { hasRole, isLoading } = useAuth();

  if (isLoading) return null;

  if (!hasRole(...roles)) {
    return <Navigate to={DEFAULT_INFORME_PATH} replace />;
  }

  return <Outlet />;
}
