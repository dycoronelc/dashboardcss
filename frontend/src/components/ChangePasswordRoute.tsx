import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { PageLoading } from "@/components/LoadingSkeleton";
import { DEFAULT_INFORME_PATH } from "@/config/navigation";

/** Requiere sesión activa y must_change_password=true. */
export function ChangePasswordRoute() {
  const { isAuthenticated, isLoading, requiresPasswordChange } = useAuth();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-ps-gray50 p-8">
        <PageLoading />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (!requiresPasswordChange) {
    return <Navigate to={DEFAULT_INFORME_PATH} replace />;
  }

  return <Outlet />;
}
