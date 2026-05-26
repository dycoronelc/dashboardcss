import { apiRequest, setStoredToken } from "./client";
import type { TokenResponse, UserPublic } from "@/types/api";

export async function login(email: string, password: string): Promise<TokenResponse> {
  const data = await apiRequest<TokenResponse>(
    "/api/v1/auth/login",
    {
      method: "POST",
      body: JSON.stringify({ email, password }),
    },
    false,
  );
  setStoredToken(data.access_token);
  return data;
}

export async function logout(): Promise<void> {
  try {
    await apiRequest("/api/v1/auth/logout", { method: "POST" });
  } finally {
    setStoredToken(null);
  }
}

export async function fetchMe(): Promise<UserPublic> {
  return apiRequest<UserPublic>("/api/v1/auth/me");
}

export async function changePassword(
  current_password: string,
  new_password: string,
  confirm_password: string,
): Promise<{ message: string }> {
  return apiRequest("/api/v1/auth/change-password", {
    method: "POST",
    body: JSON.stringify({ current_password, new_password, confirm_password }),
  });
}

export async function forgotPassword(email: string): Promise<{ message: string }> {
  return apiRequest(
    "/api/v1/auth/forgot-password",
    {
      method: "POST",
      body: JSON.stringify({ email }),
    },
    false,
  );
}

export async function resetPassword(
  token: string,
  new_password: string,
  confirm_password: string,
): Promise<{ message: string }> {
  return apiRequest(
    "/api/v1/auth/reset-password",
    {
      method: "POST",
      body: JSON.stringify({ token, new_password, confirm_password }),
    },
    false,
  );
}
