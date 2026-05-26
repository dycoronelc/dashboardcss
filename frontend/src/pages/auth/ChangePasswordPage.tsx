import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { changePassword } from "@/api/auth";
import { useAuth } from "@/context/AuthContext";
import { ApiRequestError } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { PasswordInput } from "@/components/PasswordInput";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ErrorBanner";

const schema = z
  .object({
    current_password: z.string().min(1, "Requerida"),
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

export function ChangePasswordPage() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    setError(null);
    try {
      await changePassword(
        data.current_password,
        data.new_password,
        data.confirm_password,
      );
      await logout();
      navigate("/login", {
        replace: true,
        state: { message: "Contraseña actualizada. Inicie sesión con su nueva clave." },
      });
    } catch (e) {
      setError(
        e instanceof ApiRequestError
          ? e.message
          : "No se pudo actualizar la contraseña.",
      );
    }
  };

  return (
    <Card>
      <h2 className="text-xl font-semibold text-ps-navy">Cambio de contraseña obligatorio</h2>
      <p className="mt-2 text-sm text-ps-gray600">
        Debe establecer una contraseña personal antes de usar el dashboard.
      </p>
      <form className="mt-6 space-y-4" onSubmit={handleSubmit(onSubmit)}>
        {error && <ErrorBanner message={error} />}
        <label className="block text-sm font-medium">
          Contraseña actual / temporal
          <PasswordInput className="mt-1" {...register("current_password")} />
          {errors.current_password && (
            <span className="mt-1 block text-xs text-ps-red">
              {errors.current_password.message}
            </span>
          )}
        </label>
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
          Guardar y continuar
        </Button>
      </form>
    </Card>
  );
}
