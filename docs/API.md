# API — /api/v1

Auth: `Authorization: Bearer <Supabase JWT>` (except `/system/health`, `/system/info`).

| Group | Endpoints | Notes |
|---|---|---|
| system | `GET /health`, `GET /info` | health = liveness only, no secrets |
| auth | `GET /me` | returns JWT subject; profile lives in Supabase |
| chat | `POST /chat`, `GET /conversations`, `POST /conversations` | 503 if no model configured |
| models | `GET /models`, `POST /models`, `GET /models/{slug}/versions` | registry (public read via RLS) |
| datasets | `POST /datasets/validate`, `GET /datasets` | validate JSONL/CSV text payloads in-memory |
| training | `POST /training/configs/validate`, `GET /training/jobs` | config validation; jobs recorded in DB |
| experiments | `GET /experiments`, `POST /experiments` | |
| evaluations | `GET /evaluations`, `POST /evaluations` | benchmark results |
| documents | `GET /documents` | RAG metadata (Phase 10) |
| agents | `GET /agents/tools` | lists declared tools; execution requires confirmation |

Interactive docs: `GET /docs` on the running backend (FastAPI/Swagger).
