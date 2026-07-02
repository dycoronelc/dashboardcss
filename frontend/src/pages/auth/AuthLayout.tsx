import { Outlet } from "react-router-dom";

import { BrandLogo } from "@/components/BrandLogo";

import { APP_BRAND } from "@/config/navigation";



export function AuthLayout() {

  return (

    <div className="flex min-h-screen flex-col">

      <div className="css-brand-bar" />

      <div className="flex min-h-0 flex-1">

        <div className="css-panel-blue hidden flex-1 flex-col justify-between p-10 text-white lg:flex">

          <BrandLogo variant="auth" />

          <div>

            <h1 className="font-display text-3xl font-semibold leading-tight">{APP_BRAND.title}</h1>

            <p className="mt-3 max-w-md text-white/85">

              Informes analíticos de imagenología para la red nacional de la Caja del Seguro Social.

              Acceso restringido a personal autorizado.

            </p>

          </div>

          <p className="text-sm text-white/55">Caja de Seguro Social de Panamá · Uso interno</p>

        </div>

        <div className="flex flex-1 flex-col bg-css-surface">

          <div className="border-b border-css-blue/10 bg-white px-6 py-4 lg:hidden">

            <BrandLogo variant="header" />

          </div>

          <div className="flex flex-1 items-center justify-center p-6">

            <div className="w-full max-w-md">

              <Outlet />

            </div>

          </div>

        </div>

      </div>

    </div>

  );

}


