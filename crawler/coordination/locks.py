from __future__ import annotations

import secrets
from typing import Any

_RELEASE = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('del', KEYS[1])
end
return 0
"""

_RENEW = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('pexpire', KEYS[1], ARGV[2])
end
return 0
"""


class LeaseLock:
    """A token-owned Redis lease. The client is a synchronous redis-py client."""

    def __init__(self, client: Any, key: str, ttl_seconds: float = 1800.0) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self._client = client
        self.key = key
        self.ttl_ms = max(1, int(ttl_seconds * 1000))
        self.token: str | None = None

    def acquire(self) -> bool:
        if self.token is not None:
            return True
        token = secrets.token_urlsafe(24)
        acquired = self._client.set(self.key, token, nx=True, px=self.ttl_ms)
        if acquired:
            self.token = token
            return True
        return False

    def renew(self, ttl_seconds: float | None = None) -> bool:
        if self.token is None:
            return False
        ttl_ms = self.ttl_ms if ttl_seconds is None else max(1, int(ttl_seconds * 1000))
        result = self._client.eval(_RENEW, 1, self.key, self.token, ttl_ms)
        if result:
            self.ttl_ms = ttl_ms
            return True
        self.token = None
        return False

    def release(self) -> bool:
        if self.token is None:
            return False
        token = self.token
        self.token = None
        return bool(self._client.eval(_RELEASE, 1, self.key, token))

    def __enter__(self) -> LeaseLock:
        if not self.acquire():
            raise TimeoutError(f"could not acquire Redis lease: {self.key}")
        return self

    def __exit__(self, *_: object) -> None:
        self.release()


class SourceLockStore:
    """Small in-process lock store used by the scheduler and offline tests."""

    def __init__(self) -> None:
        self._held: set[str] = set()

    def acquire(self, source_id: str) -> bool:
        if source_id in self._held:
            return False
        self._held.add(source_id)
        return True

    def release(self, source_id: str) -> bool:
        if source_id not in self._held:
            return False
        self._held.remove(source_id)
        return True
