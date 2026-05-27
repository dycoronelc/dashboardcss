import type { ApiError } from "@/types/api";

const TOKEN_KEY = "ps_dashboard_token";
const TOKEN_STORAGE = sessionStorage;

export function getApiBase(): string {
  const env = import.meta.env.VITE_API_URL?.trim();
  return env || "";
}

export function getStoredToken(): string | null {
  return TOKEN_STORAGE.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    TOKEN_STORAGE.setItem(TOKEN_KEY, token);
  } else {
    TOKEN_STORAGE.removeItem(TOKEN_KEY);
  }
}

export class ApiRequestError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiRequestError";
  }
}

function parseErrorMessage(body: unknown, fallback: string): string {
  if (!body || typeof body !== "object") return fallback;
  const err = body as ApiError;
  if (typeof err.detail === "string") return err.detail;
  if (Array.isArray(err.detail) && err.detail[0]?.msg) {
    return err.detail[0].msg;
  }
  return fallback;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  auth = true,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  if (auth) {
    const token = getStoredToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${getApiBase()}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const text = await res.text();
  const data = text ? (JSON.parse(text) as unknown) : null;

  if (!res.ok) {
    if (res.status === 401 && auth) {
      setStoredToken(null);
      window.dispatchEvent(new Event("ps-auth-expired"));
    }
    if (res.status === 403 && auth) {
      const detail = parseErrorMessage(data, "");
      if (detail.toLowerCase().includes("cambiar la contraseña")) {
        window.dispatchEvent(new Event("ps-must-change-password"));
        if (!window.location.pathname.startsWith("/change-password")) {
          window.location.assign("/change-password");
        }
      }
    }
    throw new ApiRequestError(
      res.status,
      parseErrorMessage(data, res.statusText || "Error de solicitud"),
    );
  }

  return data as T;
}

export function buildQuery(params: Record<string, string | number | undefined>): string {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      qs.set(key, String(value));
    }
  }
  const s = qs.toString();
  return s ? `?${s}` : "";
}
