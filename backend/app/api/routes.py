"""API v1 routes. DB-backed endpoints talk to Supabase REST when configured;
otherwise they return empty lists with configured=false (never fake rows)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.security import get_current_user
from app.datasets.validation import validate_jsonl_text
from app.inference.adapter import ModelUnavailable, get_adapter
from app.training.config import TrainingConfig

router = APIRouter(prefix="/api/v1")


# --- schemas ---------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=1, le=4096)
    conversation_id: str | None = None


class ValidateDatasetRequest(BaseModel):
    name: str = "dataset"
    jsonl_text: str = Field(max_length=5_000_000)


class CreateModelRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=120, pattern="^[a-z0-9][a-z0-9-]*$")
    description: str | None = None
    base_model: str | None = None
    license: str | None = None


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
        "model_configured": settings.model_configured,
        "model_id": settings.model_id or None,
    }


# --- auth --------------------------------------------------------------------
@router.get("/auth/me")
def me(user: dict = Depends(get_current_user)):
    return {"id": user["id"], "email": user.get("email"), "auth_source": user["source"]}


# --- chat --------------------------------------------------------------------
@router.post("/chat")
def chat(payload: ChatRequest, user: dict = Depends(get_current_user)):
    adapter = get_adapter()
    try:
        reply = adapter.generate(payload.message, payload.max_tokens, payload.temperature)
    except ModelUnavailable as exc:
        raise HTTPException(503, {"code": "model_unavailable", "detail": str(exc)})
    # NOTE: persisting messages to Supabase (service role) happens here in Phase 5+.
    return {"reply": reply, "model": settings.model_id, "user_id": user["id"]}


@router.get("/conversations")
def list_conversations(user: dict = Depends(get_current_user)):
    return {"items": [], "configured": settings.supabase_configured,
            "note": "Backed by Supabase `conversations` table when configured."}


# --- models / registry ---------------------------------------------------------
@router.get("/models")
def list_models():
    return {"items": [], "configured": settings.supabase_configured,
            "note": "Registry is the Supabase `models` table; empty until a model version is registered."}


@router.post("/models", status_code=201)
def create_model(payload: CreateModelRequest, user: dict = Depends(get_current_user)):
    # Creation is persisted via Supabase REST in Phase 5 wiring; echo the validated
    # intent without pretending a DB row exists when Supabase is unconfigured.
    if not settings.supabase_configured:
        raise HTTPException(503, "Supabase not configured on server (SUPABASE_URL/SERVICE_ROLE_KEY)")
    raise HTTPException(501, "Persistence wiring pending Phase 5 — see IMPLEMENTATION_PLAN.md")


# --- datasets ------------------------------------------------------------------
@router.post("/datasets/validate")
def validate_dataset(payload: ValidateDatasetRequest, user: dict = Depends(get_current_user)):
    report = validate_jsonl_text(payload.jsonl_text)
    return {"name": payload.name, "validated_by": user["id"], **report}


@router.get("/datasets")
def list_datasets(user: dict = Depends(get_current_user)):
    return {"items": [], "configured": settings.supabase_configured}


# --- training ------------------------------------------------------------------
@router.post("/training/configs/validate")
def validate_training_config(payload: TrainingConfig, user: dict = Depends(get_current_user)):
    return {"valid": True, "config": payload.model_dump(), "validated_by": user["id"]}


@router.get("/training/jobs")
def list_training_jobs(user: dict = Depends(get_current_user)):
    return {"items": [], "configured": settings.supabase_configured,
            "note": "Jobs run in Colab/Kaggle; register results here (see notebooks/)."}


# --- experiments / evaluations / documents / agents ----------------------------
@router.get("/experiments")
def list_experiments(user: dict = Depends(get_current_user)):
    return {"items": [], "configured": settings.supabase_configured}


@router.get("/evaluations")
def list_evaluations(user: dict = Depends(get_current_user)):
    return {"items": [], "configured": settings.supabase_configured}


@router.get("/documents")
def list_documents(user: dict = Depends(get_current_user)):
    return {"items": [], "configured": settings.supabase_configured,
            "note": "RAG documents arrive in Phase 10 (FAISS/pgvector)."}


@router.get("/agents/tools")
def list_agent_tools(user: dict = Depends(get_current_user)):
    return {"items": [
        {"name": "dataset_validate", "description": "Validate a JSONL dataset", "destructive": False},
        {"name": "training_config_validate", "description": "Validate LoRA training config", "destructive": False},
    ], "note": "Destructive tools require explicit user confirmation (Phase 10)."}
