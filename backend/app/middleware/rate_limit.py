"""Simple in-memory rate-limiting middleware."""

import time
from collections import defaultdict
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.config import settings
from app.exceptions import RateLimitError


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Per-IP rate limiter using an in-memory dictionary.

    Tracks request counts per client IP within a sliding 60-second window.
    Returns HTTP 429 when the configured limit is exceeded.
    """

    def __init__(self, app, requests_per_minute: int | None = None):
        super().__init__(app)
        self.requests_per_minute = (
            requests_per_minute
            if requests_per_minute is not None
            else settings.RATE_LIMIT_PER_MINUTE
        )
        # {client_ip: [(timestamp, ), ...]}
        self._requests: dict[str, list[float]] = defaultdict(list)

    def _cleanup(self, client_ip: str, now: float) -> None:
        """Remove timestamps older than 60 seconds for the given IP."""
        cutoff = now - 60.0
        self._requests[client_ip] = [
            ts for ts in self._requests[client_ip] if ts > cutoff
        ]

    def _is_rate_limited(self, client_ip: str) -> bool:
        """Return True if the IP has exceeded the rate limit."""
        now = time.monotonic()
        self._cleanup(client_ip, now)
        if len(self._requests[client_ip]) >= self.requests_per_minute:
            return True
        self._requests[client_ip].append(now)
        return False

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        client_ip = request.client.host if request.client else "unknown"

        if self._is_rate_limited(client_ip):
            raise RateLimitError(
                detail=f"Rate limit exceeded: max {self.requests_per_minute} requests per minute"
            )

        response = await call_next(request)
        return response
