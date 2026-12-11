"""Pseudonymous structured request logging middleware (never logs PII or invoice contents)."""

import logging
import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("loantrack.api")


class PseudonymousLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        t0 = time.perf_counter()
        response = await call_next(request)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        logger.info(
            "method=%s path=%s status=%s latency_ms=%.2f",
            request.method,
            request.url.path,
            response.status_code,
            dt_ms,
        )
        return response
