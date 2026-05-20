import { useState } from "react";
import { Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { forgotPassword } from "@/api/auth";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ErrorBanner";

const schema = z.object({
  email: z.string().email("Ingrese un correo válido"),
});

type FormData = z.infer<typeof schema>;

export function ForgotPasswordPage() {
  const [sent, setSent] = useState(false);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    setError(null);
    try {
      const res = await forgotPassword(data.email.trim().toLowerCase());
      setSent(true);
      setDevToken(res.dev_reset_token ?? null);
    } catch {
      setSent(true);
    }
  };

  return (
    <Card>
      <h2 className="text-xl font-semibold text-ps-navy">Recuperar contraseña</h2>
      {sent ? (
        <div className="mt-4 space-y-3 text-sm text-ps-gray700">
          <p>
            Si el correo está registrado, recibirá instrucciones para restablecer su
            contraseña.
          </p>
          {devToken && (
            <p className="rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
              <strong>Modo desarrollo:</strong>{" "}
              <Link to={`/reset-password/${devToken}`} className="text-ps-teal underline">
                Restablecer ahora
              </Link>
            </p>
          )}
          <Link to="/login" className="text-ps-teal hover:underline">
            Volver al inicio de sesión
          </Link>
        </div>
      ) : (
        <form className="mt-6 space-y-4" onSubmit={handleSubmit(onSubmit)}>
          {error && <ErrorBanner message={error} />}
          <label className="block text-sm font-medium">
            Correo electrónico
            <Input type="email" className="mt-1" {...register("email")} />
            {errors.email && (
              <span className="mt-1 block text-xs text-ps-red">{errors.email.message}</span>
            )}
          </label>
          <Button type="submit" className="w-full" disabled={isSubmitting}>
            Enviar instrucciones
          </Button>
          <p className="text-center text-sm">
            <Link to="/login" className="text-ps-teal hover:underline">
              Volver
            </Link>
          </p>
        </form>
      )}
    </Card>
  );
}
