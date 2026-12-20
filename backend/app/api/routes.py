"""API v1 routes.

Persistence: when SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY are set on the
server, reads/writes go to Supabase PostgREST (service_role, server-only,
always filtered by user_id). When not configured, list endpoints return
empty + configured=false and mutations return 503 — never fake rows.
"""
import secrets
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.security import get_current_user, get_current_user_or_api_key, hash_api_key
from app.database.supabase_client import DatabaseError, SupabaseClient, get_supabase_client
from app.datasets.validation import validate_jsonl_text
from app.inference.adapter import ModelUnavailable, get_adapter
from app.training.config import TrainingConfig

router = APIRouter(prefix="/api/v1")


def get_db() -> SupabaseClient | None:
    return get_supabase_client()


def require_db(db: SupabaseClient | None) -> SupabaseClient:
    if db is None:
        raise HTTPException(503, "Supabase not configured on server (SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY)")
    return db


def user_uuid(user: dict) -> str:
    try:
        return str(uuid.UUID(str(user["id"])))
    except Exception:
        raise HTTPException(401, "Authenticated user id must be a UUID for database writes")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def audit(db, user_id: str, action: str, entity: str | None = None, entity_id=None, meta=None):
    if db is None:
        return
    try:
        db.insert_row("audit_logs", {
            "user_id": user_id, "action": action, "entity": entity,
            "entity_id": str(entity_id) if entity_id else None, "meta": meta or {},
        })
    except Exception:
        pass  # audit must never break the main request


def db_list(db, table, filters=None, **kw):
    try:
        return db.list_rows(table, filters=filters, **kw)
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))


# --- schemas ---------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=1, le=4096)
    conversation_id: str | None = None
    model: str | None = None


class ValidateDatasetRequest(BaseModel):
    name: str = "dataset"
    jsonl_text: str = Field(max_length=5_000_000)


class CreateModelRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=120, pattern="^[a-z0-9][a-z0-9-]*$")
    description: str | None = None
    base_model: str | None = None
    license: str | None = None
    is_public: bool = False


class CreateConversationRequest(BaseModel):
    title: str = Field(default="New conversation", max_length=200)
    model_name: str | None = None


class CreateDatasetRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    format: str = Field(pattern="^(json|jsonl|csv|txt|parquet)$")
    description: str | None = None
    storage_path: str | None = None
    row_count: int | None = Field(default=None, ge=0)
    language: str | None = None
    license: str | None = None
    license_verified: bool = False
    version: str = "1.0.0"
    stats: dict = Field(default_factory=dict)


class CreateTrainingJobRequest(BaseModel):
    config: TrainingConfig
    model_id: str | None = None
    dataset_id: str | None = None


class UpdateTrainingJobRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(queued|running|succeeded|failed|cancelled)$")
    checkpoint_path: str | None = None
    logs_url: str | None = None
    metrics: dict | None = None  # merged into config["metrics"] for notebook sync


class CreateExperimentRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    hypothesis: str | None = None
    notes: str | None = None
    training_job_id: str | None = None
    metrics: dict = Field(default_factory=dict)


class CreateEvaluationRequest(BaseModel):
    benchmark: str = Field(min_length=1, max_length=200)
    language: str | None = None
    metrics: dict = Field(default_factory=dict)
    model_version_id: str | None = None
    report_path: str | None = None


class CreateApiKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    scopes: list[str] = Field(default_factory=list)


# --- system ------------------------------------------------------------------
@router.get("/system/health")
def health():
    return {"status": "ok", "service": "sonam-1", "version": "0.1.0"}


@router.get("/system/info")
def info():
    return {
        "service": "SonaM.1",
        "version": "0.1.0",
        "env": settings.env,
        "supabase_configured": settings.supabase_configured,
        "auth_jwks_configured": bool(settings.supabase_url),
        "rate_limit_per_minute": settings.rate_limit_per_minute,
        "model_configured": settings.model_configured,
        "model_id": settings.model_id or None,
    }


# --- auth --------------------------------------------------------------------
@router.get("/auth/me")
def me(user: dict = Depends(get_current_user)):
    return {"id": user["id"], "email": user.get("email"), "auth_source": user["source"]}


# --- chat --------------------------------------------------------------------
@router.post("/chat")
def chat(payload: ChatRequest, user: dict = Depends(get_current_user),
         db: SupabaseClient | None = Depends(get_db)):
    adapter = get_adapter()
    try:
        reply = adapter.generate(payload.message, payload.max_tokens, payload.temperature)
    except ModelUnavailable as exc:
        raise HTTPException(503, {"code": "model_unavailable", "detail": str(exc)})

    result = {"reply": reply, "model": settings.model_id or payload.model,
              "user_id": user["id"], "persisted": False, "conversation_id": payload.conversation_id}
    if db is not None:
        try:
            uid = user_uuid(user)
            conv_id = payload.conversation_id
            if conv_id:
                found = db.list_rows("conversations", filters={"id": conv_id, "user_id": uid}, limit=1)
                if not found:
                    raise HTTPException(404, "Conversation not found")
            else:
                conv = db.insert_row("conversations", {
                    "user_id": uid, "title": payload.message[:80],
                    "model_name": settings.model_id or payload.model})
                conv_id = conv["id"]
            db.insert_row("messages", {"conversation_id": conv_id, "user_id": uid,
                                       "role": "user", "content": payload.message})
            db.insert_row("messages", {"conversation_id": conv_id, "user_id": uid,
                                       "role": "assistant", "content": reply})
            result["persisted"] = True
            result["conversation_id"] = conv_id
        except HTTPException:
            raise
        except Exception:
            result["warning"] = "reply generated but could not be saved to history"
    return result


@router.post("/conversations", status_code=201)
def create_conversation(payload: CreateConversationRequest, user: dict = Depends(get_current_user),
                        db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    try:
        row = db.insert_row("conversations", {"user_id": user_uuid(user), "title": payload.title,
                                              "model_name": payload.model_name})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    return row


@router.get("/conversations")
def list_conversations(user: dict = Depends(get_current_user),
                       db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False}
    return {"items": db_list(db, "conversations", {"user_id": user_uuid(user)}), "configured": True}


@router.get("/conversations/{conversation_id}/messages")
def list_messages(conversation_id: str, user: dict = Depends(get_current_user),
                  db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    found = db_list(db, "conversations", {"id": conversation_id, "user_id": uid}, limit=1)
    if not found:
        raise HTTPException(404, "Conversation not found")
    return {"items": db_list(db, "messages", {"conversation_id": conversation_id, "user_id": uid},
                             order="created_at.asc", limit=200)}


# --- models / registry ---------------------------------------------------------
@router.get("/models")
def list_models(db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False}
    return {"items": db_list(db, "models"), "configured": True}


@router.post("/models", status_code=201)
def create_model(payload: CreateModelRequest, user: dict = Depends(get_current_user),
                 db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    try:
        row = db.insert_row("models", {"user_id": uid, **payload.model_dump()})
    except DatabaseError as exc:
        raise HTTPException(409 if exc.status == 409 else 503, str(exc))
    audit(db, uid, "model.created", "models", row.get("id"))
    return row


@router.get("/models/{slug}/versions")
def list_model_versions(slug: str, db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    models = db_list(db, "models", {"slug": slug}, limit=1)
    if not models:
        raise HTTPException(404, "Model not found")
    return {"model": models[0],
            "items": db_list(db, "model_versions", {"model_id": models[0]["id"]})}


# --- datasets ------------------------------------------------------------------
@router.post("/datasets/validate")
def validate_dataset(payload: ValidateDatasetRequest, user: dict = Depends(get_current_user)):
    report = validate_jsonl_text(payload.jsonl_text)
    return {"name": payload.name, "validated_by": user["id"], **report}


@router.post("/datasets", status_code=201)
def register_dataset(payload: CreateDatasetRequest, user: dict = Depends(get_current_user),
                     db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    try:
        row = db.insert_row("datasets", {"user_id": uid, **payload.model_dump()})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    audit(db, uid, "dataset.registered", "datasets", row.get("id"))
    return row


@router.get("/datasets")
def list_datasets(user: dict = Depends(get_current_user),
                  db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False}
    return {"items": db_list(db, "datasets", {"user_id": user_uuid(user)}), "configured": True}


# --- training ------------------------------------------------------------------
@router.post("/training/configs/validate")
def validate_training_config(payload: TrainingConfig, user: dict = Depends(get_current_user)):
    return {"valid": True, "config": payload.model_dump(), "validated_by": user["id"]}


@router.post("/training/jobs", status_code=201)
def create_training_job(payload: CreateTrainingJobRequest, user: dict = Depends(get_current_user),
                        db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    try:
        row = db.insert_row("training_jobs", {
            "user_id": uid, "model_id": payload.model_id, "dataset_id": payload.dataset_id,
            "environment": payload.config.environment, "status": "queued",
            "config": payload.config.model_dump()})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    audit(db, uid, "training_job.created", "training_jobs", row.get("id"))
    return row


@router.get("/training/jobs")
def list_training_jobs(user: dict = Depends(get_current_user),
                       db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False,
                "note": "Jobs run in Colab/Kaggle; register results here (see notebooks/)."}
    return {"items": db_list(db, "training_jobs", {"user_id": user_uuid(user)}), "configured": True}


@router.patch("/training/jobs/{job_id}")
def update_training_job(job_id: str, payload: UpdateTrainingJobRequest,
                        user: dict = Depends(get_current_user_or_api_key),
                        db: SupabaseClient | None = Depends(get_db)):
    """Result sync for notebooks (JWT or API key). Owner-scoped."""
    db = require_db(db)
    uid = user_uuid(user)
    found = db_list(db, "training_jobs", {"id": job_id, "user_id": uid}, limit=1)
    if not found:
        raise HTTPException(404, "Training job not found")
    updates = payload.model_dump(exclude_unset=True)
    metrics = updates.pop("metrics", None)
    if metrics:
        cfg = dict(found[0].get("config") or {})
        cfg["metrics"] = metrics
        updates["config"] = cfg
    if updates.get("status") == "running" and not found[0].get("started_at"):
        updates["started_at"] = _now_iso()
    if updates.get("status") in ("succeeded", "failed", "cancelled"):
        updates["finished_at"] = _now_iso()
    if not updates:
        return found[0]
    try:
        rows = db.update_rows("training_jobs", {"id": job_id, "user_id": uid}, updates)
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    audit(db, uid, "training_job.updated", "training_jobs", job_id, {"status": payload.status})
    return rows[0] if rows else {**found[0], **updates}


# --- experiments / evaluations / documents -------------------------------------
@router.post("/experiments", status_code=201)
def create_experiment(payload: CreateExperimentRequest, user: dict = Depends(get_current_user),
                      db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    try:
        return db.insert_row("experiments", {"user_id": uid, **payload.model_dump()})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))


@router.get("/experiments")
def list_experiments(user: dict = Depends(get_current_user),
                     db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False}
    return {"items": db_list(db, "experiments", {"user_id": user_uuid(user)}), "configured": True}


@router.post("/evaluations", status_code=201)
def create_evaluation(payload: CreateEvaluationRequest, user: dict = Depends(get_current_user),
                      db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    try:
        row = db.insert_row("evaluations", {"user_id": uid, **payload.model_dump()})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    audit(db, uid, "evaluation.created", "evaluations", row.get("id"))
    return row


@router.get("/evaluations")
def list_evaluations(user: dict = Depends(get_current_user),
                     db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False}
    return {"items": db_list(db, "evaluations", {"user_id": user_uuid(user)}), "configured": True}


@router.get("/documents")
def list_documents(user: dict = Depends(get_current_user),
                   db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False,
                "note": "RAG documents arrive in Phase 10 (FAISS/pgvector)."}
    return {"items": db_list(db, "documents", {"user_id": user_uuid(user)}), "configured": True}


# --- API keys (hashes only in DB; plaintext returned once) ---------------------
@router.post("/api-keys", status_code=201)
def create_api_key(payload: CreateApiKeyRequest, user: dict = Depends(get_current_user),
                   db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    plaintext = "sonam_" + secrets.token_urlsafe(32)
    try:
        row = db.insert_row("api_keys", {
            "user_id": uid, "name": payload.name, "key_hash": hash_api_key(plaintext),
            "scopes": payload.scopes})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    audit(db, uid, "api_key.created", "api_keys", row.get("id"))
    return {"id": row["id"], "name": row["name"], "scopes": row["scopes"],
            "created_at": row.get("created_at"), "api_key": plaintext,
            "warning": "Store this key now (e.g. Colab secret). Only its hash is saved; it cannot be shown again."}


@router.get("/api-keys")
def list_api_keys(user: dict = Depends(get_current_user),
                  db: SupabaseClient | None = Depends(get_db)):
    if db is None:
        return {"items": [], "configured": False}
    rows = db_list(db, "api_keys", {"user_id": user_uuid(user)},
                   select="id,name,scopes,last_used_at,revoked_at,created_at")
    # Defense in depth: whitelist fields so key_hash can never leak, even if
    # a DB layer ignores `select`.
    safe = [{k: r.get(k) for k in ("id", "name", "scopes", "last_used_at", "revoked_at", "created_at")}
            for r in rows]
    return {"items": safe, "configured": True}


@router.delete("/api-keys/{key_id}")
def revoke_api_key(key_id: str, user: dict = Depends(get_current_user),
                   db: SupabaseClient | None = Depends(get_db)):
    db = require_db(db)
    uid = user_uuid(user)
    try:
        rows = db.update_rows("api_keys", {"id": key_id, "user_id": uid},
                              {"revoked_at": _now_iso()})
    except DatabaseError as exc:
        raise HTTPException(503, str(exc))
    if not rows:
        raise HTTPException(404, "API key not found")
    audit(db, uid, "api_key.revoked", "api_keys", key_id)
    return {"id": key_id, "revoked": True}


# --- agents ----------------------------------------------------------------------
@router.get("/agents/tools")
def list_agent_tools(user: dict = Depends(get_current_user)):
    return {"items": [
        {"name": "dataset_validate", "description": "Validate a JSONL dataset", "destructive": False},
        {"name": "training_config_validate", "description": "Validate LoRA training config", "destructive": False},
        {"name": "training_job_create", "description": "Queue a training job record", "destructive": False},
        {"name": "training_result_sync", "description": "Notebook reports job status/metrics (API key)", "destructive": False},
    ], "note": "Destructive tools require explicit user confirmation (Phase 10)."}
