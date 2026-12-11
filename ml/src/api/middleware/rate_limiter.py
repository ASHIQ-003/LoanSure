"""Sliding-window rate limiting middleware for LoanTrack API."""

import os
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests_per_min: int = 60):
        super().__init__(app)
        self.max_requests = int(os.environ.get("LOANTRACK_RATE_LIMIT_PER_MIN", max_requests_per_min))
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith("/v1/"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - 60.0
        q = self._hits[client_ip]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= self.max_requests:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please retry shortly."},
            )
        q.append(now)
        return await call_next(request)
