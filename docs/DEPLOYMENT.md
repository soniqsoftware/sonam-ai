# Deployment

## Frontend → GitHub Pages
Push to GitHub → Actions `frontend.yml` builds `frontend/` and deploys Pages.
Set repo secrets/vars: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (publishable only).

## Backend → any small Python host (not GitHub Pages)
`uvicorn app.main:app --host 0.0.0.0 --port $PORT` (see `backend/Dockerfile`).
Set `SUPABASE_SERVICE_ROLE_KEY` + `SUPABASE_JWT_SECRET` as host secrets. Keep CORS to your Pages origin.

## Supabase
Migration already versioned in `supabase/migrations/`. Auth: enable Email provider;
add your Pages URL to redirect allow-list. Keep project active (free tier pauses when idle).

## Verify after deploy
- `GET /api/v1/system/health` → `{"status":"ok"}`
- Frontend loads, login works, `/api/v1/auth/me` returns your user id.
- Chat returns a *real* answer only if a model is configured; otherwise a clear 503 message.
