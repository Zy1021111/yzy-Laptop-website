from __future__ import annotations

from dataclasses import dataclass
from time import monotonic
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from crawler.fetching.errors import BlockedFetchError, RetryableFetchError


@dataclass(frozen=True, slots=True)
class FetchPolicy:
    user_agent: str
    timeout_seconds: float = 30.0
    max_response_bytes: int = 10_000_000
    allowed_content_types: tuple[str, ...] = ("text/html", "application/json", "text/plain")
    robots_ttl_seconds: float = 3600.0


class RobotsChecker:
    def __init__(self, client: httpx.AsyncClient, ttl_seconds: float = 3600.0) -> None:
        self._client = client
        self._ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[float, RobotFileParser]] = {}

    async def allowed(self, url: str, user_agent: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        cached = self._cache.get(origin)
        if cached and monotonic() - cached[0] < self._ttl_seconds:
            return cached[1].can_fetch(user_agent, url)
        robots_url = f"{origin}/robots.txt"
        try:
            response = await self._client.get(robots_url)
        except httpx.RequestError as exc:
            raise RetryableFetchError("robots.txt request failed") from exc
        if response.status_code == 404:
            parser = RobotFileParser()
            parser.parse(["User-agent: *", "Allow: /"])
        elif response.status_code >= 500:
            raise RetryableFetchError("robots.txt service unavailable")
        elif response.status_code >= 400:
            raise BlockedFetchError(f"robots.txt rejected with {response.status_code}")
        else:
            parser = RobotFileParser()
            parser.parse(response.text.splitlines())
        self._cache[origin] = (monotonic(), parser)
        return parser.can_fetch(user_agent, url)
