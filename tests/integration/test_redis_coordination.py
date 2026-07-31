import os

import pytest
from redis import Redis

from crawler.coordination.keys import RedisKeyspace
from crawler.coordination.locks import LeaseLock
from crawler.fetching.limiter import RateLimitPolicy, RedisDomainLimiter


@pytest.fixture
def redis_client() -> Redis:
    url = os.getenv("CRAWLER_TEST_CORE_REDIS_URL")
    if not url:
        pytest.skip("set CRAWLER_TEST_CORE_REDIS_URL to run Redis integration tests")
    client = Redis.from_url(url, decode_responses=True)
    client.ping()
    return client


def test_lease_lock_is_token_owned(redis_client: Redis) -> None:
    key = RedisKeyspace("integration").lock_source("lock-test")
    redis_client.delete(key)
    first = LeaseLock(redis_client, key, ttl_seconds=10)
    second = LeaseLock(redis_client, key, ttl_seconds=10)
    assert first.acquire()
    assert not second.acquire()
    assert first.renew()
    assert not second.release()
    assert first.release()
    assert second.acquire()
    second.release()


def test_domain_limiter_uses_token_owned_permits(redis_client: Redis) -> None:
    keys = RedisKeyspace("integration")
    limiter = RedisDomainLimiter(redis_client, keys)
    policy = RateLimitPolicy(rate_per_second=100, max_concurrency=1, lease_seconds=10)
    with limiter.acquire("example.test", policy) as permit:
        assert permit.renew()
        assert permit.release()
