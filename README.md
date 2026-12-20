# SonaM.1

**An independent, open-source-first AI model development and research platform.**

> සාමාන්‍ය ChatGPT wrapper එකක් නොවෙයි — තමන්ගේම model එක develop, train/fine-tune,
> evaluate, deploy කරලා වැඩිදියුණු කරන්න පුළුවන් All-in-One AI Model Platform එකක්.

![status](https://img.shields.io/badge/status-v0.1.0%20foundation-blue)
![license](https://img.shields.io/badge/license-MIT-green)

## What this is

SonaM.1 starts from a small, appropriately-licensed pretrained open-weight model and
builds an **own model family** on top of it:

```
Dataset → Validation/Cleaning → Baseline eval → LoRA/QLoRA fine-tuning
        → Checkpoint → Evaluation → Model card → Registry version → Deploy
```

Free-first infrastructure: GitHub (code/CI) · Supabase (DB/Auth) ·
Google Colab + Kaggle (GPU experiments) · Hugging Face Hub (model weights/adapters) ·
GitHub Pages (static frontend).

**Honest limits:** you cannot train a ChatGPT-scale foundation model from scratch on
free GPUs. Public 24/7 large-model inference and unlimited GPU training are *not*
guaranteed on free tiers. See [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) and
[docs/ROADMAP.md](docs/ROADMAP.md).

## Repository layout

| Path | Contents |
|---|---|
| `frontend/` | React + TypeScript + Vite web studio |
| `backend/` | Python + FastAPI API (`/api/v1/...`) |
| `supabase/migrations/` | PostgreSQL schema + RLS (version-controlled) |
| `notebooks/colab/`, `notebooks/kaggle/` | Reproducible training/eval notebooks |
| `ai/` | Model configs, prompts, benchmarks, registry |
| `docs/` | Architecture, API, training guide, security, roadmap |
| `.github/workflows/` | Frontend build, backend tests, security scan |

## Quick start

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env   # fill values, never commit .env
uvicorn app.main:app --reload --port 8000
# http://localhost:8000/api/v1/system/health
pytest
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local   # VITE_API_BASE_URL, VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY
npm run dev                  # http://localhost:5173
npm run build
```

### Supabase
Apply `supabase/migrations/20261220000000_initial_schema.sql` via the Supabase
SQL Editor or `supabase db push`. RLS is enabled on every user-owned table.
**Never** put the `service_role` key in frontend code.

### Training (Colab / Kaggle)
Open `notebooks/colab/01_environment.ipynb` → `05_evaluation.ipynb` in order.
GPU is detected automatically; CPU fallback works for tiny smoke tests only.

## Model modules (roadmap, independently evaluated)

Core · Reason · Code · Knowledge (RAG) · Research · Vision · Audio ·
Multilingual (Sinhala + English) · Agent — see `docs/ROADMAP.md`.
These are modular integrations, *not* claimed as learned by the base model.

## Security

Read [SECURITY.md](SECURITY.md) before deploying. Report vulnerabilities privately.

## License

MIT — see [LICENSE](LICENSE). Base-model and dataset licenses are separate and
must be verified per artifact before any commercial use (see `ai/model_registry/`).
