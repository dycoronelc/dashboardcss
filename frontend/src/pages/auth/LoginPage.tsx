import { useState } from "react";
import { Link, Navigate, useNavigate, useLocation } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useAuth } from "@/context/AuthContext";
import { DEFAULT_INFORME_PATH } from "@/config/navigation";
import { ApiRequestError } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { PasswordInput } from "@/components/PasswordInput";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ErrorBanner";

const schema = z.object({
  email: z.string().email("Ingrese un correo válido"),
  password: z.string().min(1, "La contraseña es requerida"),
});

type FormData = z.infer<typeof schema>;

export function LoginPage() {
  const { login, isAuthenticated, requiresPasswordChange } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  if (isAuthenticated) {
    if (requiresPasswordChange) {
      return <Navigate to="/change-password" replace />;
    }
    const from = (location.state as { from?: { pathname: string } })?.from?.pathname;
    return <Navigate to={from ?? DEFAULT_INFORME_PATH} replace />;
  }

  const onSubmit = async (data: FormData) => {
    setError(null);
    try {
      const { mustChangePassword } = await login(
        data.email.trim().toLowerCase(),
        data.password,
      );
      if (mustChangePassword) {
        navigate("/change-password", { replace: true });
        return;
      }
      navigate(DEFAULT_INFORME_PATH, { replace: true });
    } catch (e) {
      setError(
        e instanceof ApiRequestError
          ? "Credenciales inválidas o cuenta inactiva."
          : "No se pudo iniciar sesión. Intente nuevamente.",
      );
    }
  };

  return (
    <Card>
      <h2 className="text-xl font-semibold text-ps-navy">Iniciar sesión</h2>
      <p className="mt-1 text-sm text-ps-gray700/70">
        Acceso restringido al personal autorizado de Radiología.
      </p>

      <form className="mt-6 space-y-4" onSubmit={handleSubmit(onSubmit)}>
        {error && <ErrorBanner message={error} />}
        <label className="block text-sm font-medium">
          Correo electrónico
          <Input type="email" autoComplete="email" className="mt-1" {...register("email")} />
          {errors.email && (
            <span className="mt-1 block text-xs text-ps-red">{errors.email.message}</span>
          )}
        </label>
        <label className="block text-sm font-medium">
          Contraseña
          <PasswordInput autoComplete="current-password" className="mt-1" {...register("password")} />
          {errors.password && (
            <span className="mt-1 block text-xs text-ps-red">{errors.password.message}</span>
          )}
        </label>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? "Ingresando…" : "Ingresar"}
        </Button>
      </form>

      <p className="mt-4 text-center text-sm">
        <Link to="/forgot-password" className="text-css-blue hover:underline">
          ¿Olvidó su contraseña?
        </Link>
      </p>
    </Card>
  );
}
