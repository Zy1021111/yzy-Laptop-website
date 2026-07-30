from __future__ import annotations

import secrets
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from crawler.coordination.keys import RedisKeyspace

_ACQUIRE = """
local now = redis.call('TIME')
local now_ms = tonumber(now[1]) * 1000 + math.floor(tonumber(now[2]) / 1000)
local rate = tonumber(ARGV[1])
local capacity = math.max(1, tonumber(ARGV[2]))
local ttl = tonumber(ARGV[3])
local tokens = tonumber(redis.call('get', KEYS[1]))
local updated = tonumber(redis.call('get', KEYS[2]))
if tokens == nil then tokens = capacity end
if updated == nil then updated = now_ms end
tokens = math.min(capacity, tokens + ((now_ms - updated) / 1000) * rate)
local concurrency = tonumber(redis.call('get', KEYS[3])) or 0
if tokens >= 1 and concurrency < tonumber(ARGV[4]) then
  redis.call('set', KEYS[1], tokens - 1, 'px', ttl)
  redis.call('set', KEYS[2], now_ms, 'px', ttl)
  redis.call('incr', KEYS[3])
  redis.call('pexpire', KEYS[3], ttl)
  redis.call('set', KEYS[4], ARGV[5], 'px', ttl)
  return {1, 0}
end
local wait_ms = 100
if tokens < 1 then wait_ms = math.max(100, math.ceil(((1 - tokens) / rate) * 1000)) end
return {0, wait_ms}
"""

_RELEASE = """
if redis.call('get', KEYS[2]) == ARGV[1] then
  redis.call('del', KEYS[2])
  local current = tonumber(redis.call('get', KEYS[1])) or 0
  if current > 0 then redis.call('decr', KEYS[1]) end
  return current
end
return 0
"""

_RENEW = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('pexpire', KEYS[1], ARGV[2])
end
return 0
"""


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    rate_per_second: float
    max_concurrency: int
    burst: int = 1
    lease_seconds: float = 60.0

    def __post_init__(self) -> None:
        if self.rate_per_second <= 0 or self.max_concurrency <= 0 or self.burst <= 0:
            raise ValueError("rate, concurrency, and burst must be positive")
        if self.lease_seconds <= 0:
            raise ValueError("lease_seconds must be positive")


@dataclass(slots=True)
class RateLimitPermit:
    _client: Any
    _concurrency_key: str
    _permit_key: str
    token: str
    ttl_ms: int

    def renew(self, lease_seconds: float | None = None) -> bool:
        ttl_ms = self.ttl_ms if lease_seconds is None else max(1, int(lease_seconds * 1000))
        renewed = bool(self._client.eval(_RENEW, 1, self._permit_key, self.token, ttl_ms))
        if renewed:
            self.ttl_ms = ttl_ms
        return renewed

    def release(self) -> bool:
        return bool(
            self._client.eval(_RELEASE, 2, self._concurrency_key, self._permit_key, self.token)
        )


class RedisDomainLimiter:
    def __init__(self, client: Any, keyspace: RedisKeyspace) -> None:
        self._client = client
        self._keyspace = keyspace

    @contextmanager
    def acquire(
        self,
        domain: str,
        policy: RateLimitPolicy,
        timeout_seconds: float = 30.0,
    ) -> Iterator[RateLimitPermit]:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        rate_key = self._keyspace.rate_domain(domain)
        updated_key = f"{rate_key}:updated"
        concurrency_key = self._keyspace.semaphore_domain(domain)
        permit_key = f"{concurrency_key}:permit:{secrets.token_urlsafe(16)}"
        token = secrets.token_urlsafe(24)
        deadline = time.monotonic() + timeout_seconds
        acquired = False
        while time.monotonic() < deadline:
            result = self._client.eval(
                _ACQUIRE,
                4,
                rate_key,
                updated_key,
                concurrency_key,
                permit_key,
                policy.rate_per_second,
                policy.burst,
                int(policy.lease_seconds * 1000),
                policy.max_concurrency,
                token,
            )
            if int(result[0]) == 1:
                acquired = True
                break
            time.sleep(min(float(result[1]) / 1000, max(0.01, deadline - time.monotonic())))
        if not acquired:
            raise TimeoutError(f"rate limit wait timed out for domain {domain!r}")
        permit = RateLimitPermit(
            self._client,
            concurrency_key,
            permit_key,
            token,
            int(policy.lease_seconds * 1000),
        )
        try:
            yield permit
        finally:
            permit.release()
