"""Supabase PostgREST client (server-side only, service_role key).

Used only when SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY are set on the server.
The service_role key bypasses RLS, so every query here is additionally
filtered by user_id in code. Never expose this client/key to the frontend.
"""
import httpx

from app.core.config import settings


class DatabaseError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class SupabaseClient:
    def __init__(self, base_url: str, service_role_key: str, transport=None):
        self.base_url = base_url.rstrip("/")
        self._key = service_role_key
        self._transport = transport

    def _headers(self, extra=None):
        h = {
            "apikey": self._key,
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
        }
        if extra:
            h.update(extra)
        return h

    def _request(self, method: str, table: str, params=None, json_body=None, prefer=None):
        headers = self._headers({"Prefer": prefer} if prefer else None)
        url = f"{self.base_url}/rest/v1/{table}"
        try:
            with httpx.Client(transport=self._transport, timeout=15) as client:
                resp = client.request(method, url, params=params, json=json_body, headers=headers)
        except httpx.HTTPError as exc:
            raise DatabaseError(f"Supabase request failed: {exc}") from exc
        if resp.status_code >= 400:
            # Truncated body only — never leak keys/headers in errors.
            raise DatabaseError(f"Supabase {method} {table} -> {resp.status_code}: {resp.text[:200]}",
                                status=resp.status_code)
        if resp.status_code == 204 or not resp.content:
            return []
        data = resp.json()
        return data if isinstance(data, list) else [data]

    def list_rows(self, table: str, filters: dict | None = None, select: str = "*",
                  order: str | None = "created_at.desc", limit: int = 100) -> list[dict]:
        params: dict[str, str] = {"select": select, "limit": str(limit)}
        if order:
            params["order"] = order
        for col, val in (filters or {}).items():
            params[col] = f"eq.{val}"
        return self._request("GET", table, params=params)

    def insert_row(self, table: str, payload: dict) -> dict:
        rows = self._request("POST", table, json_body=payload, prefer="return=representation")
        return rows[0] if rows else payload

    def update_rows(self, table: str, filters: dict, payload: dict) -> list[dict]:
        params = {col: f"eq.{val}" for col, val in filters.items()}
        return self._request("PATCH", table, params=params, json_body=payload,
                             prefer="return=representation")


def get_supabase_client() -> SupabaseClient | None:
    """None when Supabase is not configured on this server (honest empty states)."""
    if not (settings.supabase_url and settings.supabase_service_role_key):
        return None
    return SupabaseClient(settings.supabase_url, settings.supabase_service_role_key)
