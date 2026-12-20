# Security Policy — SonaM.1

## Reporting
Do not open a public issue for vulnerabilities. Contact the maintainer privately
via GitHub. Acknowledge within 72h; fix or mitigate before public disclosure.

## Secrets — non-negotiables
- **Never commit:** `.env`, Supabase `service_role` key, Kaggle token, HF write token,
  GitHub Personal Access Tokens, private datasets, model checkpoints.
- If a token is ever pasted into chat/logs: **revoke + rotate immediately** and treat as compromised.
- Frontend uses only the publishable/anon key. `service_role` lives only on the backend.
- API keys: only SHA-256 hashes stored (`api_keys.key_hash`), shown once at creation.

## Controls implemented
- RLS enabled on all user-owned tables; least-privilege policies (`auth.uid() = user_id`).
- JWT validation, request validation (Pydantic), CORS allow-list, rate limiting on chat.
- Dataset upload validation (type/size/ownership) at API + Storage policies.
- Audit logging table; no internal paths/secrets in error responses.
- `scripts/check_no_secrets.py` + CI scan for token-shaped strings.
- Agent tools: explicit permissions; destructive actions require confirmation. No arbitrary code exec on server.

## Free-tier caveats
Supabase free projects pause after inactivity; Colab/Kaggle GPU is not guaranteed.
Document incidents; never silently enable paid services.
