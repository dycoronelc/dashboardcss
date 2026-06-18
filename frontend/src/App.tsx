import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { RoleGuard } from "@/components/RoleGuard";
import { PageLoading } from "@/components/LoadingSkeleton";
import { AppLayout } from "@/components/layout/AppLayout";
import { AuthLayout } from "@/pages/auth/AuthLayout";
import { LoginPage } from "@/pages/auth/LoginPage";
import { ForgotPasswordPage } from "@/pages/auth/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/auth/ResetPasswordPage";
import { ChangePasswordPage } from "@/pages/auth/ChangePasswordPage";
import { ChangePasswordRoute } from "@/components/ChangePasswordRoute";
import { EjecutivoPage } from "@/pages/dashboard/EjecutivoPage";
import { OperativoPage } from "@/pages/dashboard/OperativoPage";
import { TiemposPage } from "@/pages/dashboard/TiemposPage";
import { ProductividadPage } from "@/pages/dashboard/ProductividadPage";
import { UtilizacionPage } from "@/pages/dashboard/UtilizacionPage";

const UsuariosPage = lazy(() =>
  import("@/pages/admin/UsuariosPage").then((m) => ({ default: m.UsuariosPage })),
);
const EtlPage = lazy(() =>
  import("@/pages/admin/EtlPage").then((m) => ({ default: m.EtlPage })),
);
const AuditoriaPage = lazy(() =>
  import("@/pages/admin/AuditoriaPage").then((m) => ({ default: m.AuditoriaPage })),
);

function AdminRouteFallback() {
  return (
    <div className="p-8">
      <PageLoading />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
        </Route>

        <Route element={<ChangePasswordRoute />}>
          <Route path="/change-password" element={<ChangePasswordPage />} />
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route path="/app" element={<AppLayout />}>
            <Route index element={<Navigate to="dashboard/ejecutivo" replace />} />
            <Route path="dashboard/ejecutivo" element={<EjecutivoPage />} />
            <Route path="dashboard/operativo" element={<OperativoPage />} />
            <Route path="dashboard/tiempos" element={<TiemposPage />} />
            <Route path="dashboard/utilizacion" element={<UtilizacionPage />} />

            <Route element={<RoleGuard roles={["admin", "radiologia_manager"]} />}>
              <Route path="dashboard/productividad" element={<ProductividadPage />} />
            </Route>

            <Route element={<RoleGuard roles={["admin"]} />}>
              <Route
                path="admin/usuarios"
                element={
                  <Suspense fallback={<AdminRouteFallback />}>
                    <UsuariosPage />
                  </Suspense>
                }
              />
              <Route
                path="admin/etl"
                element={
                  <Suspense fallback={<AdminRouteFallback />}>
                    <EtlPage />
                  </Suspense>
                }
              />
              <Route
                path="admin/auditoria"
                element={
                  <Suspense fallback={<AdminRouteFallback />}>
                    <AuditoriaPage />
                  </Suspense>
                }
              />
            </Route>
          </Route>
        </Route>

        <Route path="/" element={<Navigate to="/app/dashboard/ejecutivo" replace />} />
        <Route path="*" element={<Navigate to="/app/dashboard/ejecutivo" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
