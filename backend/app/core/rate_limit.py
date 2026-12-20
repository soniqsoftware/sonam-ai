"""In-memory sliding-window rate limiter (single-instance; swap for Redis later)."""
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    def __init__(self, limit_per_minute: int = 60, window_seconds: float = 60.0):
        self.limit = max(1, limit_per_minute)
        self.window = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        q = self._hits[key]
        cutoff = now - self.window
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


class RateLimitMiddleware:
    """Pure ASGI middleware: limits matching paths per client IP."""

    def __init__(self, app, limiter: SlidingWindowRateLimiter, prefix: str = "/api/v1/chat"):
        self.app = app
        self.limiter = limiter
        self.prefix = prefix

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http" and scope.get("path", "").startswith(self.prefix):
            client = (scope.get("client") or ("unknown",))[0]
            if not self.limiter.allow(f"{client}:{scope['path']}"):
                body = b'{"detail":"Rate limit exceeded. Slow down and retry shortly."}'
                await send({"type": "http.response.start", "status": 429,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)
