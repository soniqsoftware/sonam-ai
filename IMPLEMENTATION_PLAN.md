# Implementation Plan — SonaM.1 v0.1.0

| Phase | Scope | Status |
|---|---|---|
| 1 | Repo foundation, architecture, docs | ✅ |
| 2 | Premium frontend + navigation (React/TS/Vite) | ✅ Pages live; sign-in/up UI, mobile login |
| 3 | Supabase schema, Auth, RLS | ✅ migration applied (12 tables, RLS on); auth redirects set |
| 4 | FastAPI backend + API integration | ✅ Supabase persistence wiring (CRUD, chat history, API keys, job sync), JWKS auth, rate limit — tested w/ fakes; live run needs service_role on host |
| 5 | Pretrained model + working chat | 🔶 adapter ready; needs chosen base model id + GPU/host |
| 6 | Dataset management | 🔶 validate + metadata/register live; **file upload to Storage pending** |
| 7 | Colab/Kaggle notebooks | ✅ runnable notebooks + result-sync script |
| 8 | LoRA fine-tuning pipeline | ✅ notebook + config; first real run pending user GPU session |
| 9 | Model registry + evaluation | ✅ DB tables/API; expand benchmark + run baseline (pending model) |
| 10 | RAG / Research / Agent | 🔶 tool registry listed; retrieval/agent execution pending |
| 11 | Vision / Audio | ⬜ backlog (separate models, separate eval) |
| 12 | Security, tests, deploy | 🔶 CI green (3/3), Pages live; backend host deploy pending user account/secrets |

Definition of done per phase: tests pass, docs updated, no secrets committed,
no feature claimed without being exercised.
