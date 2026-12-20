from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/v1/system/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_info_does_not_leak_secrets():
    r = client.get("/api/v1/system/info")
    assert r.status_code == 200
    body = r.json()
    assert "service_role" not in str(body).lower()
    assert "jwt_secret" not in str(body).lower()


def test_chat_requires_auth():
    r = client.post("/api/v1/chat", json={"message": "hello"})
    assert r.status_code == 401


def test_chat_model_unavailable_is_honest_503():
    # Dev header works locally; with no model configured we must NOT fabricate a reply.
    r = client.post("/api/v1/chat", json={"message": "hello"},
                    headers={"x-sonam-user-id": "test-user"})
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "model_unavailable"
