"""Pseudonymous structured request logging middleware (never logs PII or invoice contents)."""

import json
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
        payload = {
            "severity": "INFO" if response.status_code < 400 else "WARNING",
            "service": "loantrack-api",
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "latency_ms": dt_ms,
        }
        logger.info(json.dumps(payload))
        return response
