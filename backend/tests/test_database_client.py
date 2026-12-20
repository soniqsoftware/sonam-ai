import json

import httpx

from app.database.supabase_client import DatabaseError, SupabaseClient


def _client(handler):
    return SupabaseClient("https://example.supabase.co", "test-service-key",
                          transport=httpx.MockTransport(handler))


def test_list_rows_builds_postgrest_query():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["apikey"] = request.headers.get("apikey")
        return httpx.Response(200, json=[{"id": "1", "name": "SonaM.1 Core"}])

    rows = _client(handler).list_rows("models", filters={"user_id": "u1"})
    assert rows[0]["name"] == "SonaM.1 Core"
    assert "/rest/v1/models" in seen["url"]
    assert "user_id=eq.u1" in seen["url"]
    assert seen["apikey"] == "test-service-key"


def test_insert_row_posts_payload():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, json=[{"id": "m1", **seen["body"]}])

    row = _client(handler).insert_row("models", {"name": "X", "slug": "x"})
    assert row["id"] == "m1" and row["slug"] == "x"


def test_http_error_becomes_database_error_without_key_leak():
    def handler(request):
        return httpx.Response(401, json={"message": "bad key"})

    try:
        _client(handler).list_rows("models")
        raise AssertionError("should have raised")
    except DatabaseError as exc:
        assert exc.status == 401
        assert "test-service-key" not in str(exc)
