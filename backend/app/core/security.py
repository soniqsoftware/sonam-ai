"""Auth: Supabase JWT verification (JWKS/asymmetric preferred, HS256 legacy),
API-key hashing, and API-key auth for notebook sync.

- New Supabase projects sign tokens with asymmetric keys (ES256/RS256) served
  at {SUPABASE_URL}/auth/v1/.well-known/jwks.json — verified via PyJWT.
- Legacy HS256 projects use SUPABASE_JWT_SECRET (stdlib fallback if PyJWT absent).
- Dev header x-sonam-user-id accepted only when SONAM_ENV != production.
"""
import base64
import hashlib
import hmac
import json
import time

from fastapi import Depends, Header, HTTPException

from app.core.config import settings

_jwks_clients: dict[str, object] = {}


def hash_api_key(plaintext: str) -> str:
    """Store only this hash in the DB (api_keys.key_hash)."""
    return hashlib.sha256(plaintext.encode()).hexdigest()


def verify_api_key_hash(plaintext: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_api_key(plaintext), stored_hash or "")


def _b64url_decode(segment: str) -> bytes:
    segment += "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment)


def _verify_hs256_stdlib(token: str, secret: str, now: int) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("malformed token")
    header_b64, payload_b64, sig_b64 = parts
    if json.loads(_b64url_decode(header_b64)).get("alg") != "HS256":
        raise ValueError("unexpected alg")
    expected = hmac.new(secret.encode(), f"{header_b64}.{payload_b64}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, _b64url_decode(sig_b64)):
        raise ValueError("bad signature")
    payload = json.loads(_b64url_decode(payload_b64))
    if int(payload.get("exp", 0)) <= now:
        raise ValueError("token expired")
    if not payload.get("sub"):
        raise ValueError("missing sub")
    return payload


def verify_supabase_jwt(token: str, secret: str = "", jwks_url: str = "", now: int | None = None) -> dict:
    """Verify a Supabase access token. Raises ValueError on any problem.

    Order: JWKS (asymmetric, current Supabase default) when jwks_url given,
    then HS256 with `secret` when provided. Backward compatible: the old
    call verify_supabase_jwt(token, "s3cret") still works.
    """
    now = int(time.time()) if now is None else now
    errors: list[str] = []
    if jwks_url:
        try:
            import jwt as pyjwt
            from jwt import PyJWKClient

            client = _jwks_clients.get(jwks_url)
            if client is None:
                client = PyJWKClient(jwks_url, cache_keys=True)
                _jwks_clients[jwks_url] = client
            signing_key = client.get_signing_key_from_jwt(token)
            alg = getattr(signing_key, "algorithm", None) or "ES256"
            payload = pyjwt.decode(token, signing_key.key, algorithms=[alg],
                                   options={"require": ["exp", "sub"]},
                                   leeway=10)
            if int(payload.get("exp", 0)) <= now:
                raise ValueError("token expired")
            return payload
        except Exception as exc:  # noqa: BLE001 - normalized to ValueError below
            errors.append(f"jwks: {exc}")
    if secret:
        try:
            import jwt as pyjwt

            return pyjwt.decode(token, secret, algorithms=["HS256"],
                                options={"require": ["exp", "sub"]}, leeway=10)
        except ImportError:
            return _verify_hs256_stdlib(token, secret, now)
        except Exception as exc:  # noqa: BLE001
            # Fall back to stdlib verifier for clearer errors / no-crypto envs.
            try:
                return _verify_hs256_stdlib(token, secret, now)
            except Exception:
                errors.append(f"hs256: {exc}")
    raise ValueError("; ".join(errors) or "no jwt verification configured (set SUPABASE_URL or SUPABASE_JWT_SECRET)")


def _jwks_url() -> str:
    url = (settings.supabase_url or "").rstrip("/")
    return f"{url}/auth/v1/.well-known/jwks.json" if url else ""


async def _user_from_bearer(token: str) -> dict:
    jwks = _jwks_url()
    secret = settings.supabase_jwt_secret
    if not jwks and not secret:
        raise HTTPException(503, "Auth not configured: set SUPABASE_URL (JWKS) or SUPABASE_JWT_SECRET")
    try:
        payload = verify_supabase_jwt(token, secret, jwks)
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    return {"id": payload["sub"], "email": payload.get("email"), "source": "jwt"}


async def get_current_user(
    authorization: str | None = Header(default=None),
    x_sonam_user_id: str | None = Header(default=None, alias="x-sonam-user-id"),
) -> dict:
    if authorization and authorization.lower().startswith("bearer "):
        return await _user_from_bearer(authorization[7:].strip())
    if x_sonam_user_id and settings.env != "production":
        return {"id": x_sonam_user_id, "source": "dev-header"}
    raise HTTPException(401, "Authentication required")


def get_db_for_auth():
    """DB accessor for API-key auth (overrideable in tests)."""
    from app.database.supabase_client import get_supabase_client

    return get_supabase_client()


async def get_current_user_or_api_key(
    authorization: str | None = Header(default=None),
    x_sonam_user_id: str | None = Header(default=None, alias="x-sonam-user-id"),
    x_sonam_api_key: str | None = Header(default=None, alias="x-sonam-api-key"),
    db=Depends(get_db_for_auth),
) -> dict:
    """JWT/dev-header OR hashed API key (for Colab/Kaggle result sync scripts)."""
    if x_sonam_api_key:
        from app.database.supabase_client import DatabaseError
        if db is None:
            raise HTTPException(503, "Supabase not configured on server")
        try:
            rows = db.list_rows("api_keys", filters={"key_hash": hash_api_key(x_sonam_api_key)}, limit=1)
        except DatabaseError:
            raise HTTPException(503, "Database unavailable")
        if not rows or rows[0].get("revoked_at"):
            raise HTTPException(401, "Invalid or revoked API key")
        user_id = rows[0]["user_id"]
        try:
            db.update_rows("api_keys", {"id": rows[0]["id"]}, {"last_used_at": "now()"})
        except Exception:
            pass
        return {"id": user_id, "source": "api-key", "api_key_id": rows[0]["id"]}
    return await get_current_user(authorization=authorization, x_sonam_user_id=x_sonam_user_id)
