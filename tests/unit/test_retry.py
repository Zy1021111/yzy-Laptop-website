from crawler.fetching.errors import BlockedFetchError, RetryableFetchError
from crawler.workers.retry import decide_retry


def test_retry_uses_default_backoff_and_retry_after() -> None:
    assert decide_retry(RetryableFetchError("timeout"), 0).countdown_seconds == 300
    assert decide_retry(RetryableFetchError("429", retry_after=2400), 1).countdown_seconds == 2400


def test_blocked_and_exhausted_errors_are_terminal() -> None:
    assert not decide_retry(BlockedFetchError("robots"), 0).retryable
    assert not decide_retry(RetryableFetchError("timeout"), 3).retryable
