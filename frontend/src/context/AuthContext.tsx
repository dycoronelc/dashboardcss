import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import * as authApi from "@/api/auth";
import { getStoredToken } from "@/api/client";
import type { UserPublic, UserRole } from "@/types/api";

type AuthContextValue = {
  user: UserPublic | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<{ mustChangePassword: boolean }>;
  logout: () => Promise<void>;
  hasRole: (...roles: UserRole[]) => boolean;
  isAdmin: boolean;
  isManager: boolean;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(() => getStoredToken());

  const meQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: authApi.fetchMe,
    enabled: !!token,
    retry: false,
  });

  useEffect(() => {
    const onExpired = () => {
      setToken(null);
      queryClient.clear();
    };
    window.addEventListener("ps-auth-expired", onExpired);
    return () => window.removeEventListener("ps-auth-expired", onExpired);
  }, [queryClient]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await authApi.login(email, password);
      setToken(res.access_token);
      await queryClient.invalidateQueries({ queryKey: ["auth", "me"] });
      return { mustChangePassword: res.must_change_password };
    },
    [queryClient],
  );

  const logout = useCallback(async () => {
    await authApi.logout();
    setToken(null);
    queryClient.clear();
  }, [queryClient]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user: meQuery.data ?? null,
      isLoading: !!token && meQuery.isLoading,
      isAuthenticated: !!token && !!meQuery.data,
      login,
      logout,
      hasRole: (...roles) => {
        const role = meQuery.data?.role;
        return !!role && roles.includes(role);
      },
      isAdmin: meQuery.data?.role === "admin",
      isManager: meQuery.data?.role === "radiologia_manager",
    }),
    [token, meQuery.data, meQuery.isLoading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de AuthProvider");
  return ctx;
}
