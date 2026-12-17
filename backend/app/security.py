"""Request protection: rate limits, body size limit, security headers, safe errors and logs.

Limits are kept in memory, so they apply per server process. That suits the single
free instance we deploy; use a shared store (e.g. Redis) before running several.
"""

from __future__ import annotations

import asyncio
import logging
import re
import threading
import time
from collections import deque

from starlette.responses import JSONResponse

from . import settings

log = logging.getLogger("uvicorn.error")
# uvicorn's own access log prints full paths, which contain the private farm tokens.
logging.getLogger("uvicorn.access").disabled = True

MAX_BODY_BYTES = 16 * 1024
# Date photos: the phone shrinks them to well under this (see ripeness.MAX_PHOTO_BYTES).
MAX_PHOTO_BODY_BYTES = 2 * 1024 * 1024 + MAX_BODY_BYTES
_PHOTO_PATH = re.compile(r"^/api/farms/[^/]+/ripeness$")
BODY_TIMEOUT_S = 20
MAX_TRACKED_KEYS = 10_000

# Farm links are private, so the token must never reach the logs.
_TOKEN = re.compile(r"(/api/farms/)[^/]+")

HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "cache-control": "no-store",
    "strict-transport-security": "max-age=31536000",
}


class RateLimiter:
    """Sliding window counter. hit() returns 0 if allowed, else seconds to wait."""

    def __init__(self) -> None:
        self._hits: dict[tuple, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: tuple, limit: int, window_s: int, count: bool = True) -> int:
        now = time.monotonic()
        with self._lock:
            q = self._hits.get(key, deque())
            while q and q[0] <= now - window_s:
                q.popleft()
            if len(q) >= limit:
                return int(q[0] + window_s - now) + 1
            if count:
                q.append(now)
                if key not in self._hits and len(self._hits) >= MAX_TRACKED_KEYS:
                    self._hits.pop(next(iter(self._hits)))  # keeps memory bounded
                self._hits[key] = q
            return 0

    def reset(self) -> None:
        self._hits.clear()


limiter = RateLimiter()


def client_ip(scope) -> str:
    """Visitor address. CLIENT_IP_HEADER is set only behind a proxy that overwrites it."""
    if settings.CLIENT_IP_HEADER:
        for name, value in scope["headers"]:
            if name == settings.CLIENT_IP_HEADER.lower().encode():
                return value.decode("latin-1").strip()
    return scope["client"][0] if scope.get("client") else "unknown"


def body_limit(scope) -> int:
    photo = scope["method"] == "POST" and _PHOTO_PATH.match(scope["path"])
    return MAX_PHOTO_BODY_BYTES if photo else MAX_BODY_BYTES


async def read_body(receive, max_bytes: int = MAX_BODY_BYTES) -> bytes | None:
    """Whole request body, or None when it is over the limit."""
    body, more = bytearray(), True
    while more:
        message = await receive()
        body += message.get("body", b"")
        if len(body) > max_bytes:
            return None
        more = message.get("more_body", False)
    return bytes(body)


class ProtectionMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == "/api/health":
            return await self.app(scope, receive, send)

        started, status, body = time.monotonic(), 0, None
        line = scope["method"] + " " + _TOKEN.sub(r"\1***", scope["path"])

        async def send_with_headers(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"] = [
                    *message["headers"], *((k.encode(), v.encode()) for k, v in HEADERS.items())
                ]
            await send(message)

        async def replay():
            """Give the app the body we already read, then the live connection."""
            nonlocal body
            if body is None:
                return await receive()
            message, body = {"type": "http.request", "body": body}, None
            return message

        async def refuse(code: int, detail: str, headers: dict | None = None):
            await JSONResponse({"detail": detail}, code, headers)(scope, receive, send_with_headers)

        try:
            wait = limiter.hit(("all", client_ip(scope)), settings.RATE_LIMIT_PER_MINUTE, 60)
            if wait:
                return await refuse(429, "too many requests", {"Retry-After": str(wait)})
            try:
                body = await asyncio.wait_for(read_body(receive, body_limit(scope)), BODY_TIMEOUT_S)
            except asyncio.TimeoutError:
                return await refuse(408, "request timed out")
            if body is None:
                return await refuse(413, "request too large")
            await self.app(scope, replay, send_with_headers)
        except Exception:
            log.exception("unhandled error: %s", line)
            if not status:
                await refuse(500, "server error")
        finally:
            log.info("%s %s %.0fms", line, status, 1000 * (time.monotonic() - started))
