import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { resetPassword } from "@/api/auth";
import { ApiRequestError } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { PasswordInput } from "@/components/PasswordInput";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ErrorBanner";

const schema = z
  .object({
    new_password: z
      .string()
      .min(10, "Mínimo 10 caracteres")
      .regex(/[A-Z]/, "Incluya al menos una mayúscula")
      .regex(/[0-9]/, "Incluya al menos un número"),
    confirm_password: z.string(),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Las contraseñas no coinciden",
    path: ["confirm_password"],
  });

type FormData = z.infer<typeof schema>;

export function ResetPasswordPage() {
  const { token } = useParams<{ token: string }>();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    if (!token) return;
    setError(null);
    try {
      await resetPassword(token, data.new_password, data.confirm_password);
      setDone(true);
      setTimeout(() => navigate("/login"), 2000);
    } catch (e) {
      setError(
        e instanceof ApiRequestError ? e.message : "No se pudo restablecer la contraseña.",
      );
    }
  };

  if (!token) {
    return (
      <Card>
        <ErrorBanner message="Enlace inválido." />
        <Link to="/login" className="mt-4 inline-block text-sm text-ps-teal">
          Ir al login
        </Link>
      </Card>
    );
  }

  return (
    <Card>
      <h2 className="text-xl font-semibold text-ps-navy">Nueva contraseña</h2>
      {done ? (
        <p className="mt-4 text-sm text-ps-teal">
          Contraseña actualizada. Redirigiendo al inicio de sesión…
        </p>
      ) : (
        <form className="mt-6 space-y-4" onSubmit={handleSubmit(onSubmit)}>
          {error && <ErrorBanner message={error} />}
          <label className="block text-sm font-medium">
            Nueva contraseña
            <PasswordInput className="mt-1" {...register("new_password")} />
            {errors.new_password && (
              <span className="mt-1 block text-xs text-ps-red">
                {errors.new_password.message}
              </span>
            )}
          </label>
          <label className="block text-sm font-medium">
            Confirmar contraseña
            <PasswordInput className="mt-1" {...register("confirm_password")} />
            {errors.confirm_password && (
              <span className="mt-1 block text-xs text-ps-red">
                {errors.confirm_password.message}
              </span>
            )}
          </label>
          <Button type="submit" className="w-full" disabled={isSubmitting}>
            Guardar contraseña
          </Button>
        </form>
      )}
    </Card>
  );
}
