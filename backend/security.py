"""Open /chat access with single-process, per-client rate limiting.

There are no accounts: anyone who can reach the server can chat. The limiter
still protects the free Gemini quota. Clients are identified by the socket's
peer address only; client-supplied headers (X-Forwarded-For etc.) are ignored.
"""

import math
import os
import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import HTTPException, Request

RATE_CONFIG_ERROR = "Chat rate limit is not configured correctly. Contact the administrator."


class ClientRateLimiter:
    """Atomic sliding window, scoped to this process and one client key."""

    def __init__(
        self, requests: int, window_seconds: int, clock: Callable[[], float]
    ) -> None:
        self.requests = requests
        self.window_seconds = window_seconds
        self.clock = clock
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, client: str) -> None:
        with self._lock:
            now = self.clock()
            events = self._events.setdefault(client, deque())
            cutoff = now - self.window_seconds
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.requests:
                retry_after = max(1, math.ceil(events[0] + self.window_seconds - now))
                raise HTTPException(
                    status_code=429,
                    detail="Your request limit has been reached. Please try again later.",
                    headers={"Retry-After": str(retry_after), "Cache-Control": "no-store"},
                )
            events.append(now)


class ChatSecurity:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.limiter: ClientRateLimiter | None = None
        try:
            requests = int(os.getenv("CHAT_RATE_LIMIT_REQUESTS", "10"))
            window = int(os.getenv("CHAT_RATE_LIMIT_WINDOW_SECONDS", "60"))
            if not 1 <= requests <= 10_000 or not 1 <= window <= 86_400:
                raise ValueError
            self.limiter = ClientRateLimiter(requests, window, clock)
        except (TypeError, ValueError):
            # Fail closed rather than silently running without a limit.
            pass

    async def check_request(self, request: Request) -> None:
        if getattr(request.state, "chat_security_checked", False):
            return
        if self.limiter is None:
            raise HTTPException(status_code=503, detail=RATE_CONFIG_ERROR)
        self.limiter.check(request.client.host if request.client else "unknown")
        request.state.chat_security_checked = True
