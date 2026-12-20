"""Auth helpers: Supabase JWT (HS256) verification + API-key hashing.

Stdlib-only HS256 verification (hmac/hashlib) keeps the default install light.
In non-production envs without a JWT secret, a dev header (x-sonam-user-id)
is accepted so local tests/UI can run — never enable this in production.
"""
import base64
import hashlib
import hmac
import json
import time

from fastapi import Header, HTTPException

from app.core.config import settings


def hash_api_key(plaintext: str) -> str:
    """Store only this hash in the DB (api_keys.key_hash)."""
    return hashlib.sha256(plaintext.encode()).hexdigest()


def _b64url_decode(segment: str) -> bytes:
    segment += "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment)


def verify_supabase_jwt(token: str, secret: str, now: int | None = None) -> dict:
    """Verify HS256 signature + exp. Raises ValueError on any problem."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("malformed token")
    header_b64, payload_b64, sig_b64 = parts
    header = json.loads(_b64url_decode(header_b64))
    if header.get("alg") != "HS256":
        raise ValueError("unexpected alg")
    signing_input = f"{header_b64}.{payload_b64}".encode()
    expected = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    provided = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected, provided):
        raise ValueError("bad signature")
    payload = json.loads(_b64url_decode(payload_b64))
    now = int(time.time()) if now is None else now
    if int(payload.get("exp", 0)) <= now:
        raise ValueError("token expired")
    if not payload.get("sub"):
        raise ValueError("missing sub")
    return payload


async def get_current_user(
    authorization: str | None = Header(default=None),
    x_sonam_user_id: str | None = Header(default=None, alias="x-sonam-user-id"),
) -> dict:
    """Return {'id': ..., 'source': 'jwt'|'dev-header'} or raise 401/503."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if not settings.supabase_jwt_secret:
            raise HTTPException(503, "Auth not configured: SUPABASE_JWT_SECRET missing")
        try:
            payload = verify_supabase_jwt(token, settings.supabase_jwt_secret)
        except Exception:
            raise HTTPException(401, "Invalid or expired token")
        return {"id": payload["sub"], "email": payload.get("email"), "source": "jwt"}
    if x_sonam_user_id and settings.env != "production":
        return {"id": x_sonam_user_id, "source": "dev-header"}
    raise HTTPException(401, "Authentication required")
