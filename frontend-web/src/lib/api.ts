export const API_BASE = "/api/v1";

export async function publicFetch<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string>),
  };
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err?.error?.message || err?.detail?.error?.message || err?.detail || msg;
    } catch {}
    throw new Error(msg);
  }
  return res.json();
}

export function formatUsd(n: number | string): string {
  const v = Number(n || 0);
  return `$${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatKhr(n: number | string): string {
  const v = Math.round(Number(n || 0));
  return `${v.toLocaleString("en-US")} ៛`;
}
