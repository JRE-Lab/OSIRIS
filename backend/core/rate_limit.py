"""Simple in-memory rate limiter for OSIRIS API."""
from __future__ import annotations

import time
from collections import defaultdict

from fastapi import HTTPException, Request

class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self, requests_per_minute: int = 60):
        self.rpm = requests_per_minute
        self._buckets: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str) -> bool:
        """Check if request is allowed. Raises 429 if rate limited."""
        now = time.time()
        window = now - 60
        # Clean old entries
        self._buckets[key] = [t for t in self._buckets[key] if t > window]
        if len(self._buckets[key]) >= self.rpm:
            return False
        self._buckets[key].append(now)
        return True

# Global instance
rate_limiter = RateLimiter(requests_per_minute=120)

async def rate_limit_middleware(request: Request, call_next):
    """FastAPI middleware for rate limiting."""
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(client_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again in a minute.")
    response = await call_next(request)
    return response
