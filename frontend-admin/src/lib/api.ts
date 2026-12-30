export const API_BASE = "/api/v1";

const TOKEN_KEY = "emrs_admin_access_token";
const REFRESH_KEY = "emrs_admin_refresh_token";
const BRANCH_KEY = "emrs_admin_active_branch";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setTokens(access: string, refresh?: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem(TOKEN_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(BRANCH_KEY);
}

export function getStoredBranch(): string {
  if (typeof window === "undefined") return "ALL";
  return localStorage.getItem(BRANCH_KEY) || "ALL";
}

export function setStoredBranch(branchId: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem(BRANCH_KEY, branchId);
}

export async function apiFetch<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getAccessToken();
  const branch = getStoredBranch();
  const headers: Record<string, string> = {
    ...(init.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (branch) headers["X-Branch-Id"] = branch;
  if (!(init.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err?.error?.message || err?.detail?.error?.message || err?.detail || msg;
    } catch {}
    throw new Error(msg);
  }
  if (res.status === 204) return {} as T;
  return res.json();
}

export async function downloadFile(path: string, filename: string) {
  const token = getAccessToken();
  const branch = getStoredBranch();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (branch) headers["X-Branch-Id"] = branch;

  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) throw new Error("Download failed");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function formatUsd(n: number | string): string {
  const v = Number(n || 0);
  return `$${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatKhr(n: number | string): string {
  const v = Math.round(Number(n || 0));
  return `${v.toLocaleString("en-US")} ៛`;
}
