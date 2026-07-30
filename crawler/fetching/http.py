from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

from crawler.adapters.base import FetchRequest
from crawler.contracts.jobs import PageState
from crawler.fetching.errors import (
    BlockedFetchError,
    PermanentFetchError,
    ResponseTooLargeError,
    RetryableFetchError,
)
from crawler.fetching.policy import FetchPolicy, RobotsChecker


@dataclass(frozen=True, slots=True)
class FetchResult:
    status: int
    content: bytes
    headers: dict[str, str]
    final_url: str
    raw_hash: str | None
    not_modified: bool


class HttpFetcher:
    def __init__(self, policy: FetchPolicy, client: httpx.AsyncClient | None = None) -> None:
        self.policy = policy
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=policy.timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": policy.user_agent},
        )
        self._robots = RobotsChecker(self._client, policy.robots_ttl_seconds)

    async def __aenter__(self) -> HttpFetcher:
        return self

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def fetch(
        self,
        request: FetchRequest,
        previous_state: PageState | None = None,
    ) -> FetchResult:
        if not request.robots_allowed:
            raise BlockedFetchError("request rejected by robots policy")
        if not await self._robots.allowed(request.url, self.policy.user_agent):
            raise BlockedFetchError("robots.txt disallows request")
        headers = dict(request.headers)
        if previous_state and previous_state.etag:
            headers["If-None-Match"] = previous_state.etag
        if previous_state and previous_state.last_modified:
            headers["If-Modified-Since"] = previous_state.last_modified
        try:
            response = await self._client.get(request.url, headers=headers)
        except httpx.TimeoutException as exc:
            raise RetryableFetchError("request timed out") from exc
        except httpx.RequestError as exc:
            raise RetryableFetchError("request failed") from exc
        if response.status_code == 304:
            return FetchResult(304, b"", dict(response.headers), str(response.url), None, True)
        if response.status_code in {408, 425, 429, 500, 502, 503, 504}:
            raise RetryableFetchError("remote response is retryable", self._retry_after(response))
        if response.status_code in {401, 403, 451}:
            raise BlockedFetchError(f"remote response blocks access: {response.status_code}")
        if response.status_code in {404, 410}:
            raise PermanentFetchError(f"product is unavailable: {response.status_code}")
        if response.status_code >= 400:
            raise PermanentFetchError(
                f"remote response is permanent failure: {response.status_code}"
            )
        content = response.content
        max_bytes = request.max_bytes or self.policy.max_response_bytes
        if len(content) > max_bytes:
            raise ResponseTooLargeError(f"response exceeds {max_bytes} bytes")
        media_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
        if media_type and media_type not in self.policy.allowed_content_types:
            raise PermanentFetchError(f"unsupported content type: {media_type}")
        return FetchResult(
            response.status_code,
            content,
            dict(response.headers),
            str(response.url),
            hashlib.sha256(content).hexdigest(),
            False,
        )

    @staticmethod
    def _retry_after(response: httpx.Response) -> float | None:
        value = response.headers.get("Retry-After")
        if not value:
            return None
        try:
            return max(0.0, float(value))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=UTC)
                return max(0.0, (retry_at - datetime.now(UTC)).total_seconds())
            except (KeyError, TypeError, ValueError, OverflowError):
                return None
