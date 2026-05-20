import { apiRequest } from "./client";
import type { UserCreate, UserListResponse, UserPublic, UserUpdate } from "@/types/api";

export function fetchUsers(): Promise<UserListResponse> {
  return apiRequest("/api/v1/users");
}

export function createUser(body: UserCreate): Promise<UserPublic> {
  return apiRequest("/api/v1/users", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function updateUser(userId: string, body: UserUpdate): Promise<UserPublic> {
  return apiRequest(`/api/v1/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function deactivateUser(userId: string): Promise<UserPublic> {
  return apiRequest(`/api/v1/users/${userId}/deactivate`, { method: "PATCH" });
}

export function activateUser(userId: string): Promise<UserPublic> {
  return apiRequest(`/api/v1/users/${userId}/activate`, { method: "PATCH" });
}

export function forcePasswordReset(userId: string): Promise<{
  message: string;
  dev_reset_token?: string | null;
}> {
  return apiRequest(`/api/v1/users/${userId}/force-password-reset`, {
    method: "POST",
  });
}
