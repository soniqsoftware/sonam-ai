# Training Guide (Colab / Kaggle)

1. Pick a small base model; **record its license** in `ai/model_registry/` and check commercial-use terms.
2. Prepare JSONL: `{"instruction": "...", "output": "..."}` (+ optional `input`).
   Run it through `POST /api/v1/datasets/validate` (dedup, language, length checks).
3. Colab: open `notebooks/colab/01_environment.ipynb` … `05_evaluation.ipynb` in order.
   Kaggle mirror: `notebooks/kaggle/`.
4. LoRA defaults for free GPUs: r=16, alpha=32, lr=2e-4, 2–3 epochs, seq_len=1024,
   gradient_accumulation=8. Adjust to your GPU; validate with the API first.
5. Save adapter + tokenizer to HF Hub (never git). Register version via API/DB.
6. Evaluate on held-out Sinhala + English sets (`ai/benchmarks/`); publish model card.

CPU fallback exists for smoke tests only — real LoRA training needs GPU.
Never overwrite an existing model version; bump the version instead.
