# Architecture
See [../SYSTEM_ARCHITECTURE.md](../SYSTEM_ARCHITECTURE.md) — single source of truth.
Key points: GitHub Pages = static UI only; Supabase = DB/Auth (no weights/GPU);
Colab/Kaggle = training labs synced via API; HF Hub = weights/adapters;
inference adapter returns honest 503 when no model is configured.
