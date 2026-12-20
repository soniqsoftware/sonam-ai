# Implementation Plan — SonaM.1 v0.1.0

| Phase | Scope | Status |
|---|---|---|
| 1 | Repo foundation, architecture, docs | ✅ this commit |
| 2 | Premium frontend + navigation (React/TS/Vite) | ✅ shell + modules; pages wired to real API/health |
| 3 | Supabase schema, Auth, RLS | ✅ migration file + applied to project `rmdgwdyryrrdntofougx` (verify in dashboard) |
| 4 | FastAPI backend + API integration | ✅ routers, validation, health, tests |
| 5 | Pretrained model + working chat | 🔶 adapter implemented; needs a chosen base model id + GPU/host |
| 6 | Dataset manager | 🔶 validation/dedup/split logic + metadata API; upload via Supabase Storage (next) |
| 7 | Colab/Kaggle notebooks | ✅ runnable notebooks (env, data, baseline, LoRA, eval) |
| 8 | LoRA fine-tuning pipeline | ✅ notebook + config validation; first real run pending user GPU session |
| 9 | Model registry + evaluation | ✅ DB tables + API stubs + benchmark dataset |
| 10 | RAG / Research / Agent | ⬜ backlog (FAISS adapter interface present) |
| 11 | Vision / Audio | ⬜ backlog (separate models, separate eval) |
| 12 | Security, perf, testing, deploy | 🔶 tests + CI + secret-scan; deploy steps in docs/DEPLOYMENT.md |

Definition of done per phase: tests pass, docs updated, no secrets committed,
no feature claimed without being exercised.
