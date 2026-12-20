# Model registry (file mirror — live registry is Supabase `models`/`model_versions`)

One JSON per released version, e.g. `sonam-1-core_v0.1.0.json`:

```json
{
  "name": "SonaM.1 Core", "version": "0.1.0",
  "base_model": "<hf-id>", "base_model_license": "<spdx-or-url>",
  "hf_repo": "<org/repo>", "adapter": "adapter/",
  "dataset": {"path": "...", "license": "...", "license_verified": true},
  "evaluation": {"benchmark": "baseline_si_en", "metrics": {}},
  "released_at": "2026-..."
}
```

Never overwrite a released version — add a new file/version.
