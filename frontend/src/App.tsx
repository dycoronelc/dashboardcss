import { lazy, Suspense, type ComponentType } from "react";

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

import { DEFAULT_INFORME_PATH, INFORME_SECTIONS } from "@/config/navigation";

import { CapacidadPage } from "@/pages/informe/CapacidadPage";

import { EscenariosPage } from "@/pages/informe/EscenariosPage";

import { MamasPage } from "@/pages/informe/MamasPage";

import { ProductividadPuntosPage } from "@/pages/informe/ProductividadPuntosPage";

import { RfmPage } from "@/pages/informe/RfmPage";

import { TiemposMamasPage } from "@/pages/informe/TiemposMamasPage";

import { TuberculosisPage } from "@/pages/informe/TuberculosisPage";

import { TurnosPage } from "@/pages/informe/TurnosPage";



const INFORME_PAGES: Record<string, ComponentType> = {

  capacidad: CapacidadPage,

  escenarios: EscenariosPage,

  rfm: RfmPage,

  turnos: TurnosPage,

  mamas: MamasPage,

  tuberculosis: TuberculosisPage,

  "productividad-puntos": ProductividadPuntosPage,

  "tiempos-mamas": TiemposMamasPage,

};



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

            <Route index element={<Navigate to={DEFAULT_INFORME_PATH.replace("/app/", "")} replace />} />



            {INFORME_SECTIONS.map((section) => {

              const Page = INFORME_PAGES[section.id];

              return (

                <Route

                  key={section.id}

                  path={section.path.replace("/app/", "")}

                  element={Page ? <Page /> : <Navigate to={DEFAULT_INFORME_PATH} replace />}

                />

              );

            })}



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



        <Route path="/" element={<Navigate to={DEFAULT_INFORME_PATH} replace />} />

        <Route path="*" element={<Navigate to={DEFAULT_INFORME_PATH} replace />} />

      </Routes>

    </BrowserRouter>

  );

}


