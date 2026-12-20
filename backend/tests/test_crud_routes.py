"""Route tests with an in-memory fake DB via FastAPI dependency overrides.
Dev-auth user id is a valid-format UUID so user_uuid() passes."""
import uuid

import pytest
from fastapi.testclient import TestClient

import app.api.routes as routes_module
from app.api.routes import get_db
from app.core.security import get_db_for_auth, hash_api_key
from app.main import app

UID = str(uuid.UUID(int=1))
OTHER = str(uuid.UUID(int=2))
H = {"x-sonam-user-id": UID}
client = TestClient(app)


class FakeDB:
    TABLES = ["models", "model_versions", "conversations", "messages", "datasets",
              "training_jobs", "experiments", "evaluations", "documents",
              "api_keys", "audit_logs"]

    def __init__(self):
        self.tables = {t: [] for t in self.TABLES}
        self._n = 0

    def _new_id(self):
        self._n += 1
        return str(uuid.UUID(int=self._n))

    def list_rows(self, table, filters=None, select="*", order=None, limit=100):
        rows = list(self.tables[table])
        for col, val in (filters or {}).items():
            rows = [r for r in rows if str(r.get(col)) == str(val)]
        return rows[:limit]

    def insert_row(self, table, payload):
        row = {"id": self._new_id(), "created_at": "2026-12-20T00:00:00Z", **payload}
        self.tables[table].append(row)
        return row

    def update_rows(self, table, filters, payload):
        out = []
        for r in self.tables[table]:
            if all(str(r.get(c)) == str(v) for c, v in filters.items()):
                r.update(payload)
                out.append(r)
        return out


@pytest.fixture()
def fake_db():
    fake = FakeDB()
    app.dependency_overrides[get_db] = lambda: fake
    app.dependency_overrides[get_db_for_auth] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_db_for_auth, None)


class StubAdapter:
    def generate(self, prompt, max_tokens=512, temperature=0.7):
        return "stub reply"


def test_create_and_list_model(fake_db):
    r = client.post("/api/v1/models", headers=H, json={
        "name": "SonaM.1 Core", "slug": "sonam-1-core", "base_model": "org/base",
        "license": "MIT"})
    assert r.status_code == 201, r.text
    assert r.json()["slug"] == "sonam-1-core"
    r2 = client.get("/api/v1/models")
    assert r2.json()["configured"] is True
    assert [m["slug"] for m in r2.json()["items"]] == ["sonam-1-core"]
    assert fake_db.tables["audit_logs"], "model creation should be audited"


def test_model_versions_by_slug(fake_db):
    model = fake_db.insert_row("models", {"user_id": UID, "name": "SonaM.1 Core",
                                          "slug": "sonam-1-core", "is_public": True})
    fake_db.insert_row("model_versions", {"model_id": model["id"], "version": "0.1.0"})
    r = client.get("/api/v1/models/sonam-1-core/versions")
    assert r.status_code == 200
    assert r.json()["items"][0]["version"] == "0.1.0"
    assert client.get("/api/v1/models/nope/versions").status_code == 404


def test_chat_persists_history(fake_db, monkeypatch):
    monkeypatch.setattr(routes_module, "get_adapter", lambda: StubAdapter())
    r1 = client.post("/api/v1/chat", headers=H, json={"message": "hello"})
    assert r1.status_code == 200, r1.text
    body = r1.json()
    assert body["reply"] == "stub reply" and body["persisted"] is True
    conv_id = body["conversation_id"]
    r2 = client.post("/api/v1/chat", headers=H,
                     json={"message": "again", "conversation_id": conv_id})
    assert r2.json()["conversation_id"] == conv_id
    msgs = client.get(f"/api/v1/conversations/{conv_id}/messages", headers=H).json()["items"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]
    other = client.get(f"/api/v1/conversations/{conv_id}/messages",
                       headers={"x-sonam-user-id": OTHER})
    assert other.status_code == 404


def test_training_job_create_and_api_key_sync(fake_db):
    r = client.post("/api/v1/training/jobs", headers=H, json={
        "config": {"base_model": "org/small-model", "environment": "colab"}})
    assert r.status_code == 201, r.text
    job_id = r.json()["id"]

    key = client.post("/api/v1/api-keys", headers=H,
                      json={"name": "colab-sync", "scopes": ["training:write"]}).json()
    plaintext = key["api_key"]
    patch = client.patch(f"/api/v1/training/jobs/{job_id}",
                         headers={"x-sonam-api-key": plaintext},
                         json={"status": "succeeded", "checkpoint_path": "hf://org/sonam-1",
                               "metrics": {"loss": 1.2}})
    assert patch.status_code == 200, patch.text
    assert patch.json()["config"]["metrics"] == {"loss": 1.2}
    assert patch.json()["finished_at"]


def test_api_key_hash_only_and_revocation(fake_db):
    created = client.post("/api/v1/api-keys", headers=H, json={"name": "k1"}).json()
    plaintext = created["api_key"]
    stored = fake_db.tables["api_keys"][0]
    assert stored["key_hash"] == hash_api_key(plaintext)
    assert plaintext not in str(stored.values())

    listed = client.get("/api/v1/api-keys", headers=H).json()
    assert "key_hash" not in str(listed) and plaintext not in str(listed)

    assert client.delete(f"/api/v1/api-keys/{created['id']}", headers=H).json()["revoked"] is True
    job = client.post("/api/v1/training/jobs", headers=H, json={
        "config": {"base_model": "org/m"}}).json()
    patch = client.patch(f"/api/v1/training/jobs/{job['id']}",
                         headers={"x-sonam-api-key": plaintext}, json={"status": "running"})
    assert patch.status_code == 401


def test_dataset_register_and_list(fake_db):
    r = client.post("/api/v1/datasets", headers=H, json={
        "name": "si-en-v1", "format": "jsonl", "language": "si+en",
        "license": "MIT", "license_verified": True, "row_count": 1200})
    assert r.status_code == 201, r.text
    items = client.get("/api/v1/datasets", headers=H).json()["items"]
    assert items[0]["name"] == "si-en-v1"
