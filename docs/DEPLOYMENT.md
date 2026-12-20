# Deployment

## Topology
```
Browser → GitHub Pages (frontend, static)
        → FastAPI backend (any Python host) ── service_role ──▶ Supabase
        → Supabase Auth directly (publishable key, from the browser)
```
GitHub Pages **cannot** run Python — the backend needs its own host. There is no
free *guaranteed* 24/7 option; check each provider's current free-tier limits.

## 1. Backend (choose one)
- **Render** (blueprint included): push the repo, then Render → New → Blueprint →
  select `sonam-ai`. `render.yaml` builds `backend/` and health-checks
  `/api/v1/system/health`. Free web services sleep when idle (cold starts).
- **Hugging Face Spaces**: create a Docker Space, copy `backend/` + its
  `Dockerfile`, set the same env vars as Space secrets.
- **Any VPS/Docker host**: `docker build -f backend/Dockerfile backend/`.

Backend env (`SONAM_ENV=production`):
| Var | Value |
|---|---|
| `SUPABASE_URL` | `https://rmdgwdyryrrdntofougx.supabase.co` |
| `SUPABASE_SERVICE_ROLE_KEY` | Dashboard → API keys (**secret, host secrets only**) |
| `SUPABASE_JWT_SECRET` | only for legacy HS256; otherwise JWKS from `SUPABASE_URL` is used |
| `SONAM_CORS_ORIGINS` | `https://soniqsoftware.github.io` |
| `SONAM_MODEL_ID` | leave empty until a GPU host/model exists (chat returns honest 503) |

## 2. Frontend (GitHub Pages — already deployed)
Already live: https://soniqsoftware.github.io/sonam-ai/
Set in **repo Settings → Secrets and variables → Actions**:
| Kind | Name | Value |
|---|---|---|
| Secret | `VITE_SUPABASE_URL` | Supabase project URL |
| Secret | `VITE_SUPABASE_ANON_KEY` | **publishable** key only (`sonam_frontend_publishable`) |
| Variable | `VITE_API_BASE_URL` | your deployed backend origin, e.g. `https://sonam-api.onrender.com` |

Then re-run the Frontend workflow (Actions → Frontend → Run workflow) or push.

## 3. Supabase Auth redirects
Done for this project: site URL = Pages URL, allow-list includes
`https://soniqsoftware.github.io/sonam-ai/**` and localhost dev URLs.
Email signup requires confirmation (mailer_autoconfirm=false) — users must
click the emailed link first, then sign in.

## 4. Verify after deploy
- `GET https://<backend>/api/v1/system/health` → `{"status":"ok"}`
- `GET /api/v1/system/info` → `supabase_configured: true`, `auth_jwks_configured: true`
- Pages site: sign up → confirm email → sign in works; Chat/Datasets show
  real backend errors (503 model / empty lists) instead of fake data.
- Notebooks (Colab): `scripts/register_training_result.py` with an API key
  from API Management (`POST /api/v1/api-keys`, plaintext shown once).

## Free-tier caveats
Supabase free projects pause after inactivity; Render free sleeps; Colab/Kaggle
GPU is quota-limited and not guaranteed. Document incidents — never silently
enable paid plans.
