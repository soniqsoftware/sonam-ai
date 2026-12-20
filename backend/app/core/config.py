"""Settings from environment. No secrets in code, ever."""
import os
from dataclasses import dataclass


def _csv(name: str, default: str = "") -> list[str]:
    raw = os.getenv(name, default)
    return [v.strip() for v in raw.split(",") if v.strip()]


@dataclass(frozen=True)
class Settings:
    env: str = os.getenv("SONAM_ENV", "development")
    debug: bool = os.getenv("SONAM_DEBUG", "false").lower() == "true"
    cors_origins: tuple[str, ...] = tuple(_csv("SONAM_CORS_ORIGINS", "http://localhost:5173"))
    rate_limit_per_minute: int = int(os.getenv("SONAM_RATE_LIMIT_PER_MINUTE", "60"))

    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_anon_key: str = os.getenv("SUPABASE_ANON_KEY", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    supabase_jwt_secret: str = os.getenv("SUPABASE_JWT_SECRET", "")

    model_id: str = os.getenv("SONAM_MODEL_ID", "")
    model_device: str = os.getenv("SONAM_MODEL_DEVICE", "cpu")

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def model_configured(self) -> bool:
        return bool(self.model_id)


settings = Settings()
