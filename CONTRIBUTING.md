# Contributing to SonaM.1

1. Fork + branch: `feat/...` or `fix/...`
2. Backend: `pip install -r backend/requirements.txt && pytest backend/tests`
3. Frontend: `cd frontend && npm install && npm run build`
4. Never commit `.env`, tokens, datasets with unclear licenses, or model weights.
5. New DB change = new file in `supabase/migrations/` (never edit applied migrations).
6. PRs must state: what changed, how tested, license check for any model/dataset.
