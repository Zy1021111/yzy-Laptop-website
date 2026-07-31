from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_ENVIRONMENT = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")


def fingerprint(value: str) -> str:
    """Return a stable, non-sensitive identifier for arbitrary input."""

    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:32]


@dataclass(frozen=True, slots=True)
class RedisKeyspace:
    environment: str
    prefix: str = "laptop"

    def __post_init__(self) -> None:
        if not _ENVIRONMENT.fullmatch(self.environment):
            raise ValueError("environment must contain lowercase letters, digits, or hyphens")
        if not self.prefix or ":" in self.prefix:
            raise ValueError("prefix must be a non-empty component without ':'")

    def _key(self, *parts: str) -> str:
        if any(not part or ":" in part for part in parts):
            raise ValueError("key components must be non-empty and cannot contain ':'")
        return ":".join((self.prefix, self.environment, *parts))

    def lock_source(self, source_id: str) -> str:
        return self._key("lock", "source", fingerprint(source_id))

    def lock_product(self, source_id: str, source_product_id: str) -> str:
        return self._key("lock", "product", fingerprint(source_id), fingerprint(source_product_id))

    def rate_domain(self, domain: str) -> str:
        return self._key("rate", "domain", fingerprint(domain))

    def semaphore_domain(self, domain: str) -> str:
        return self._key("semaphore", "domain", fingerprint(domain))

    def idempotency(self, request_key: str) -> str:
        return self._key("idempotency", "crawl", fingerprint(request_key))

    def cache(self, name: str, identifier: str | None = None, version: int = 1) -> str:
        if not name or ":" in name:
            raise ValueError("cache name must be a single key component")
        parts = ["cache", f"v{version}", name]
        if identifier is not None:
            parts.append(fingerprint(identifier))
        return self._key(*parts)
