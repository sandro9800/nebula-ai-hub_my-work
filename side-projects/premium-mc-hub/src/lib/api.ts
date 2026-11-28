/** API client with type-safe endpoints. */

import type {
  Server,
  VoteSite,
  VoteResponse,
  StatsResponse,
  AuthResponse,
  LoginRequest,
  RegisterRequest,
  ApiError,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code?: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...options.headers,
  };

  // Attach auth token if available
  const token = localStorage.getItem("auth_token");
  if (token) {
    (headers as Record<string, string>)["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(url, { ...options, headers });

  if (!res.ok) {
    let error: ApiError = { error: "Request failed", code: "UNKNOWN" };
    try {
      error = await res.json();
    } catch {
      // ignore
    }
    throw new ApiError(error.error || "Request failed", res.status, error.code);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json();
}

export const api = {
  // Servers
  getServers: (params?: { featured?: boolean; search?: string }) => {
    const search = new URLSearchParams();
    if (params?.featured) search.set("featured", "true");
    if (params?.search) search.set("search", params.search);
    const qs = search.toString() ? `?${search}` : "";
    return request<Server[]>(`/servers${qs}`);
  },

  getServer: (id: string) => request<Server>(`/servers/${id}`),

  // Vote sites
  getVoteSites: () => request<VoteSite[]>(`/vote-sites`),

  vote: (siteId: string, username: string) =>
    request<VoteResponse>(`/vote/${siteId}`, {
      method: "POST",
      body: JSON.stringify({ username }),
    }),

  // Stats
  getStats: () => request<StatsResponse>(`/stats`),

  // Auth
  login: (data: LoginRequest) => request<AuthResponse>(`/auth/login`, {
    method: "POST",
    body: JSON.stringify(data),
  }),

  register: (data: RegisterRequest) => request<AuthResponse>(`/auth/register`, {
    method: "POST",
    body: JSON.stringify(data),
  }),

  me: () => request<AuthResponse["user"]>(`/auth/me`),

  logout: () => request<void>(`/auth/logout`, { method: "POST" }),
};

// Token management
export function setAuthToken(token: string) {
  localStorage.setItem("auth_token", token);
}

export function clearAuthToken() {
  localStorage.removeItem("auth_token");
}

export function getAuthToken(): string | null {
  return localStorage.getItem("auth_token");
}

export function isAuthenticated(): boolean {
  return !!getAuthToken();
}
