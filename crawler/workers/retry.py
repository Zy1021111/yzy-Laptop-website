from __future__ import annotations

from dataclasses import dataclass

from crawler.fetching.errors import BlockedFetchError, PermanentFetchError, RetryableFetchError

_BACKOFF = (300, 1800, 7200)


@dataclass(frozen=True, slots=True)
class RetryDecision:
    retryable: bool
    countdown_seconds: int | None
    reason: str


def decide_retry(error: Exception, attempt: int, max_retries: int = 3) -> RetryDecision:
    if attempt < 0 or max_retries < 0:
        raise ValueError("attempt and max_retries must be non-negative")
    if isinstance(error, (BlockedFetchError, PermanentFetchError)):
        return RetryDecision(False, None, type(error).__name__)
    if not isinstance(error, RetryableFetchError):
        return RetryDecision(False, None, "unknown_error")
    if attempt >= max_retries:
        return RetryDecision(False, None, "retry_exhausted")
    delay = _BACKOFF[min(attempt, len(_BACKOFF) - 1)]
    if error.retry_after is not None:
        delay = max(delay, int(error.retry_after))
    return RetryDecision(True, delay, type(error).__name__)
