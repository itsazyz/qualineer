"""Device-token ownership, public identifiers, rate limiting and request-size guards."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import settings

DEVICE_HEADER = "X-Device-Token"
_TOKEN_RE = re.compile(r"^[A-Za-z0-9_\-]{16,128}$")


def new_public_id() -> str:
    """Unguessable, URL-safe identifier (128 bits of entropy)."""
    return secrets.token_urlsafe(16).replace("-", "a").replace("_", "b")


def hash_token(token: str) -> str:
    return hmac.new(settings.secret_key.encode(), token.encode(), hashlib.sha256).hexdigest()


def require_device(x_device_token: str | None = Header(default=None, alias=DEVICE_HEADER)) -> str:
    """Returns the hashed owner token or rejects the request."""
    if not x_device_token or not _TOKEN_RE.match(x_device_token):
        raise HTTPException(status_code=401, detail={"code": "device_token_required"})
    return hash_token(x_device_token)


def owns(owner_hash: str, record_owner_hash: str) -> bool:
    return hmac.compare_digest(owner_hash, record_owner_hash)


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, bucket: str, limit: int, window: float = 60.0) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[(key, bucket)]
            while hits and now - hits[0] > window:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()


def _bucket_for(path: str, method: str) -> tuple[str, int]:
    if path.startswith("/api/ai/"):
        return "ai", settings.rate_limit_ai
    if method == "POST" and (path.endswith("/run") or path.startswith("/api/parse") or path.endswith("/validate")):
        return "heavy", settings.rate_limit_heavy
    if "/export" in path:
        return "heavy", settings.rate_limit_heavy
    return "general", settings.rate_limit_general


class GuardMiddleware(BaseHTTPMiddleware):
    """Rejects oversized bodies and applies per-client sliding-window rate limits."""

    async def dispatch(self, request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > settings.max_request_bytes:
            return JSONResponse({"detail": {"code": "request_too_large"}}, status_code=413)
        if request.url.path.startswith("/api/"):
            client = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
            bucket, limit = _bucket_for(request.url.path, request.method)
            if not rate_limiter.allow(client, bucket, limit):
                return JSONResponse({"detail": {"code": "rate_limited"}}, status_code=429, headers={"Retry-After": "60"})
        return await call_next(request)
