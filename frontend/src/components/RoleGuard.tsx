import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import type { UserRole } from "@/types/api";

export function RoleGuard({ roles }: { roles: UserRole[] }) {
  const { hasRole, isLoading } = useAuth();

  if (isLoading) return null;

  if (!hasRole(...roles)) {
    return <Navigate to="/app/dashboard/ejecutivo" replace />;
  }

  return <Outlet />;
}
