import base64
import hashlib
import hmac
import json
import time

import pytest
from pydantic import ValidationError

from app.core.security import hash_api_key, verify_supabase_jwt
from app.training.config import TrainingConfig


def test_training_config_valid():
    cfg = TrainingConfig(base_model="org/small-model")
    assert cfg.lora_r == 16 and cfg.epochs == 3


def test_training_config_rejects_bad_alpha():
    with pytest.raises(ValidationError):
        TrainingConfig(base_model="org/m", lora_r=32, lora_alpha=8)


def test_training_config_rejects_bad_env():
    with pytest.raises(ValidationError):
        TrainingConfig(base_model="org/m", environment="mars")


def test_hash_api_key_is_sha256():
    assert hash_api_key("secret-key") == hashlib.sha256(b"secret-key").hexdigest()


def _make_jwt(payload: dict, secret: str) -> str:
    def b64(b: bytes) -> str:
        return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps(payload).encode())
    sig = hmac.new(secret.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{b64(sig)}"


def test_verify_jwt_roundtrip_and_expiry():
    tok = _make_jwt({"sub": "user-1", "exp": int(time.time()) + 3600}, "s3cret")
    assert verify_supabase_jwt(tok, "s3cret")["sub"] == "user-1"
    with pytest.raises(ValueError):
        verify_supabase_jwt(tok, "wrong-secret")
    expired = _make_jwt({"sub": "user-1", "exp": 1}, "s3cret")
    with pytest.raises(ValueError):
        verify_supabase_jwt(expired, "s3cret")
