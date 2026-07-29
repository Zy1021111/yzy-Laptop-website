import httpx
import pytest
import respx

from crawler.adapters.base import FetchRequest
from crawler.contracts.jobs import PageState
from crawler.fetching.errors import BlockedFetchError, RetryableFetchError
from crawler.fetching.http import HttpFetcher
from crawler.fetching.policy import FetchPolicy


def policy() -> FetchPolicy:
    return FetchPolicy(user_agent="Bot/1 (+mailto:ops@example.com)")


@pytest.mark.asyncio
@respx.mock
async def test_304_is_returned_without_body() -> None:
    respx.get("https://example.test/robots.txt").mock(
        return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n")
    )
    route = respx.get("https://example.test/p/1").mock(
        return_value=httpx.Response(304, headers={"ETag": '"v1"'})
    )
    async with HttpFetcher(policy()) as fetcher:
        result = await fetcher.fetch(
            FetchRequest(url="https://example.test/p/1"),
            previous_state=PageState(etag='"v1"'),
        )
    assert route.called and result.not_modified is True and result.content == b""


@pytest.mark.asyncio
@respx.mock
async def test_429_is_retryable_and_robots_can_block() -> None:
    respx.get("https://example.test/robots.txt").mock(
        return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n")
    )
    respx.get("https://example.test/p/1").mock(return_value=httpx.Response(429))
    async with HttpFetcher(policy()) as fetcher:
        with pytest.raises(RetryableFetchError):
            await fetcher.fetch(FetchRequest(url="https://example.test/p/1"))
        with pytest.raises(BlockedFetchError):
            await fetcher.fetch(FetchRequest(url="https://example.test/p/1", robots_allowed=False))
