import { useReducer } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  activateUser,
  createUser,
  deactivateUser,
  fetchUsers,
  forcePasswordReset,
  updateUser,
} from "@/api/users";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageLoading } from "@/components/LoadingSkeleton";
import type { UserRole } from "@/types/api";
import { formatDateTime } from "@/lib/utils";

type FormState = {
  showForm: boolean;
  email: string;
  fullName: string;
  password: string;
  role: UserRole;
  message: string | null;
  error: string | null;
};

type FormAction =
  | { type: "toggle_form" }
  | { type: "set_email"; value: string }
  | { type: "set_full_name"; value: string }
  | { type: "set_password"; value: string }
  | { type: "set_role"; value: UserRole }
  | { type: "reset_form" }
  | { type: "set_message"; value: string | null }
  | { type: "set_error"; value: string | null };

const initialForm: FormState = {
  showForm: false,
  email: "",
  fullName: "",
  password: "",
  role: "viewer",
  message: null,
  error: null,
};

function formReducer(state: FormState, action: FormAction): FormState {
  switch (action.type) {
    case "toggle_form":
      return { ...state, showForm: !state.showForm, error: null };
    case "set_email":
      return { ...state, email: action.value };
    case "set_full_name":
      return { ...state, fullName: action.value };
    case "set_password":
      return { ...state, password: action.value };
    case "set_role":
      return { ...state, role: action.value };
    case "reset_form":
      return {
        ...state,
        showForm: false,
        email: "",
        fullName: "",
        password: "",
        role: "viewer",
        message: "Usuario creado.",
        error: null,
      };
    case "set_message":
      return { ...state, message: action.value, error: null };
    case "set_error":
      return { ...state, error: action.value, message: null };
    default:
      return state;
  }
}

export function UsuariosPage() {
  const qc = useQueryClient();
  const [form, dispatch] = useReducer(formReducer, initialForm);

  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: fetchUsers,
  });

  const createMutation = useMutation({
    mutationFn: () =>
      createUser({
        email: form.email,
        full_name: form.fullName,
        password: form.password,
        role: form.role,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["users"] });
      dispatch({ type: "reset_form" });
    },
    onError: (e: Error) => dispatch({ type: "set_error", value: e.message }),
  });

  const toggleMutation = useMutation({
    mutationFn: ({ id, active }: { id: string; active: boolean }) =>
      active ? activateUser(id) : deactivateUser(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
  });

  const resetMutation = useMutation({
    mutationFn: (id: string) => forcePasswordReset(id),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["users"] });
      const text = res.dev_reset_token
        ? `${res.message} Token dev: ${res.dev_reset_token}`
        : res.message;
      dispatch({ type: "set_message", value: text });
    },
  });

  const roleMutation = useMutation({
    mutationFn: ({ id, role }: { id: string; role: UserRole }) =>
      updateUser(id, { role }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
  });

  if (usersQuery.isLoading) return <PageLoading />;
  if (usersQuery.error) {
    return <ErrorBanner message="No se pudo cargar la lista de usuarios." />;
  }

  return (
    <div className="space-y-4">
      {form.message && (
        <p className="rounded-lg bg-ps-aqua px-4 py-2 text-sm text-ps-navy">{form.message}</p>
      )}
      {form.error && <ErrorBanner message={form.error} />}

      <div className="flex justify-end">
        <Button onClick={() => dispatch({ type: "toggle_form" })}>
          {form.showForm ? "Cancelar" : "Nuevo usuario"}
        </Button>
      </div>

      {form.showForm && (
        <Card>
          <h3 className="mb-4 font-semibold text-ps-navy">Crear usuario</h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              placeholder="Correo"
              value={form.email}
              onChange={(e) => dispatch({ type: "set_email", value: e.target.value })}
            />
            <Input
              placeholder="Nombre completo"
              value={form.fullName}
              onChange={(e) => dispatch({ type: "set_full_name", value: e.target.value })}
            />
            <Input
              type="password"
              placeholder="Contraseña (mín. 10)"
              value={form.password}
              onChange={(e) => dispatch({ type: "set_password", value: e.target.value })}
            />
            <Select
              value={form.role}
              onChange={(e) =>
                dispatch({ type: "set_role", value: e.target.value as UserRole })
              }
            >
              <option value="viewer">Viewer</option>
              <option value="radiologia_manager">Radiología Manager</option>
              <option value="admin">Admin</option>
            </Select>
          </div>
          <Button
            className="mt-4"
            onClick={() => createMutation.mutate()}
            disabled={createMutation.isPending}
          >
            Guardar
          </Button>
        </Card>
      )}

      <Card className="overflow-x-auto !p-0">
        <table className="w-full text-sm">
          <thead className="bg-ps-aqua/40 text-left text-xs uppercase text-ps-gray700/70">
            <tr>
              <th className="px-4 py-3">Nombre</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Rol</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3">Actualizado</th>
              <th className="px-4 py-3">Acciones</th>
            </tr>
          </thead>
          <tbody>
            {usersQuery.data?.items.map((u) => (
              <tr key={u.user_id} className="border-t border-ps-aqua/30">
                <td className="px-4 py-3">{u.full_name}</td>
                <td className="px-4 py-3">{u.email}</td>
                <td className="px-4 py-3">
                  <Select
                    value={u.role}
                    onChange={(e) =>
                      roleMutation.mutate({ id: u.user_id, role: e.target.value as UserRole })
                    }
                    className="!py-1 text-xs"
                  >
                    <option value="viewer">viewer</option>
                    <option value="radiologia_manager">radiologia_manager</option>
                    <option value="admin">admin</option>
                  </Select>
                </td>
                <td className="px-4 py-3">
                  <span
                    className={
                      u.is_active ? "text-ps-teal font-medium" : "text-ps-red font-medium"
                    }
                  >
                    {u.is_active ? "Activo" : "Inactivo"}
                  </span>
                </td>
                <td className="px-4 py-3 text-xs">{formatDateTime(u.updated_at)}</td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-2">
                    <Button
                      variant="secondary"
                      className="!px-2 !py-1 text-xs"
                      onClick={() =>
                        toggleMutation.mutate({ id: u.user_id, active: !u.is_active })
                      }
                    >
                      {u.is_active ? "Desactivar" : "Activar"}
                    </Button>
                    <Button
                      variant="ghost"
                      className="!px-2 !py-1 text-xs"
                      onClick={() => resetMutation.mutate(u.user_id)}
                    >
                      Reset pwd
                    </Button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
