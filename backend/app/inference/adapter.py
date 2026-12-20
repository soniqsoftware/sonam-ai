"""Inference adapter interface.

Real transformers backend when SONAM_MODEL_ID is set AND torch/transformers
are installed (GPU host / Colab). Otherwise raises ModelUnavailable so the API
returns an honest 503 — it never fabricates a response.
"""
import importlib.util

from app.core.config import settings


class ModelUnavailable(RuntimeError):
    pass


class TransformersAdapter:
    def __init__(self, model_id: str, device: str = "cpu"):
        self.model_id = model_id
        self.device = device
        self._pipe = None

    def available(self) -> bool:
        return bool(self.model_id) and all(
            importlib.util.find_spec(m) is not None for m in ("torch", "transformers")
        )

    def _load(self):
        if self._pipe is None:
            from transformers import pipeline  # lazy: heavy import only when used

            self._pipe = pipeline("text-generation", model=self.model_id, device=self.device)
        return self._pipe

    def generate(self, prompt: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        if not self.available():
            raise ModelUnavailable(
                "No inference model configured. Set SONAM_MODEL_ID and install "
                "torch+transformers on a GPU-capable host (see docs/TRAINING_GUIDE.md)."
            )
        pipe = self._load()
        out = pipe(prompt, max_new_tokens=max_tokens, temperature=temperature,
                   do_sample=temperature > 0, return_full_text=False)
        return out[0]["generated_text"]


def get_adapter() -> TransformersAdapter:
    return TransformersAdapter(settings.model_id, settings.model_device)
