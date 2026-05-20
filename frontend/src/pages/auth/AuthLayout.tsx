import { Outlet } from "react-router-dom";

export function AuthLayout() {
  return (
    <div className="flex min-h-screen">
      <div className="hidden flex-1 flex-col justify-between bg-gradient-to-br from-ps-navy via-ps-blue to-ps-teal p-10 text-white lg:flex">
        <img src="/logo_web_main.svg" alt="Pacífica Salud" className="h-12 brightness-0 invert" />
        <div>
          <h1 className="text-3xl font-semibold leading-tight">
            Dashboard de Radiología
          </h1>
          <p className="mt-3 max-w-md text-white/80">
            Indicadores operativos y ejecutivos para el departamento de Radiología.
            Acceso restringido a personal autorizado.
          </p>
        </div>
        <p className="text-sm text-white/50">Pacífica Salud · Uso interno</p>
      </div>
      <div className="flex flex-1 items-center justify-center bg-ps-gray50 p-6">
        <div className="w-full max-w-md">
          <img
            src="/logo_web_main.svg"
            alt="Pacífica Salud"
            className="mx-auto mb-8 h-10 lg:hidden"
          />
          <Outlet />
        </div>
      </div>
    </div>
  );
}
