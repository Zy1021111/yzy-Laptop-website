import pytest

from crawler.coordination.keys import RedisKeyspace, fingerprint


def test_keyspace_hashes_untrusted_components() -> None:
    keys = RedisKeyspace("test")
    assert keys.lock_source("lenovo:official").startswith("laptop:test:lock:source:")
    assert ":official" not in keys.lock_source("lenovo:official")
    assert len(fingerprint("url")) == 32


def test_keyspace_rejects_invalid_environment_and_components() -> None:
    with pytest.raises(ValueError):
        RedisKeyspace("Prod")
    with pytest.raises(ValueError):
        RedisKeyspace("test").cache("bad:name")
