from __future__ import annotations

import json
from typing import Any


class JsonCache:
    """Small cache-aside primitive; cache failures are intentionally observable."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def get(self, key: str) -> Any | None:
        raw = self._client.get(key)
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        return json.loads(raw)

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        self._client.setex(key, ttl_seconds, payload)

    def delete(self, *keys: str) -> int:
        return int(self._client.delete(*keys)) if keys else 0
