import { supabase } from "./supabase";

const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";

async function authHeaders(): Promise<Record<string, string>> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const { data } = supabase
    ? await supabase.auth.getSession()
    : { data: { session: null } };
  if (data.session?.access_token) {
    headers.Authorization = `Bearer ${data.session.access_token}`;
  } else if (import.meta.env.DEV) {
    // Local dev only: backend accepts this when SONAM_ENV != production.
    headers["x-sonam-user-id"] = "web-dev-user";
  }
  return headers;
}

export async function apiGet<T>(path: string, auth = false): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: auth ? await authHeaders() : undefined,
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  return res.json() as Promise<T>;
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: await authHeaders(),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  return res.json() as Promise<T>;
}
