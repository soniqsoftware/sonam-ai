"""Validated LoRA/QLoRA training configuration (Pydantic)."""
from pydantic import BaseModel, Field, model_validator


class TrainingConfig(BaseModel):
    base_model: str = Field(min_length=1, description="HF model id, e.g. org/model-name")
    dataset_id: str | None = None
    environment: str = Field(default="colab", pattern="^(colab|kaggle|local|external)$")
    sequence_length: int = Field(default=1024, ge=128, le=16384)
    epochs: float = Field(default=3, ge=0.1, le=50)
    learning_rate: float = Field(default=2e-4, gt=0, le=1e-2)
    batch_size: int = Field(default=2, ge=1, le=256)
    gradient_accumulation_steps: int = Field(default=8, ge=1, le=256)
    lora_r: int = Field(default=16, ge=1, le=512)
    lora_alpha: int = Field(default=32, ge=1, le=1024)
    lora_dropout: float = Field(default=0.05, ge=0, lt=1)
    load_in_4bit: bool = True
    output_dir: str = "sonam-output"

    @model_validator(mode="after")
    def _alpha_gt_r(self):
        if self.lora_alpha < self.lora_r:
            raise ValueError("lora_alpha should be >= lora_r (common LoRA practice)")
        return self
