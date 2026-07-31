from __future__ import annotations

import time


class SourceRateLimiter:
    def __init__(self) -> None:
        self._last_request: dict[str, float] = {}

    def wait_seconds(self, source_id: str, interval_seconds: float) -> float:
        elapsed = time.monotonic() - self._last_request.get(source_id, 0)
        return max(0.0, interval_seconds - elapsed)

    def mark_request(self, source_id: str) -> None:
        self._last_request[source_id] = time.monotonic()

