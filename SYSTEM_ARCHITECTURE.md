# SonaM.1 — System Architecture

```
┌──────────────────────── SonaM.1 Web Studio (React/TS, GitHub Pages) ────────────────────────┐
│  Dashboard · Chat Studio · Model Playground · Registry · Training · Datasets · Research     │
└──────────────┬──────────────────────────────────────────────────────────────┬─────────────────┘
               │ HTTPS /api/v1                                            Supabase JS (anon key)
┌──────────────▼──────────────────────┐                        ┌─────────────▼────────────────┐
│ AI Orchestration Backend (FastAPI)  │                        │ Supabase PostgreSQL + Auth   │
│  auth · chat · models · datasets    │── service_role (srv) ─▶│  profiles, conversations,    │
│  training · experiments · evals     │                        │  models, datasets, jobs ...  │
│  rate-limit · audit · validation    │                        │  RLS on every user table     │
└──────────────┬──────────────────────┘                        └──────────────────────────────┘
               │ lazy import, only when configured
┌──────────────▼──────────────────────┐        ┌────────────────────────────────────────────┐
│ Model Engine (optional, local/GPU)  │        │ External free labs (no direct control)     │
│  transformers · PEFT/LoRA · FAISS   │        │  Colab notebooks · Kaggle notebooks        │
│  returns 503 when unavailable       │        │  → results synced via API / HF Hub         │
└─────────────────────────────────────┘        └────────────────────────────────────────────┘
               │
        Hugging Face Hub: base model ref, adapters, tokenizer, model cards (never in git/DB)
```

## Decisions
- **GitHub Pages hosts only the static frontend.** It cannot run FastAPI — backend
  needs any small Python host, or browser-side inference for tiny models.
- **Supabase never hosts model weights or GPU inference.** DB ≤ free limits; pause after inactivity.
- **Training is notebook-driven.** Arena/user runs Colab/Kaggle; results are registered
  through `/api/v1/training` + `/api/v1/evaluations`. No fake live control is claimed.
- **Inference adapter interface** (`backend/app/inference/`): real transformers backend
  when `SONAM_MODEL_ID` is set and torch is installed; otherwise honest `503`.
- **RAG ≠ weights.** FAISS/pgvector knowledge is managed separately from learned parameters.

## Request flow (chat)
1. Frontend → `POST /api/v1/chat` with Supabase JWT (`Authorization: Bearer …`).
2. Backend validates JWT (HS256 vs `SUPABASE_JWT_SECRET`, or via Supabase Auth), rate-limits.
3. Inference adapter streams or returns text; conversation saved via Supabase (service key, server-only).
4. Audit log row written. Errors never leak paths/secrets.
