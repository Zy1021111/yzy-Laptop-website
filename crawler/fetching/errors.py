class FetchError(Exception):
    """Base class for classified fetch failures."""


class RetryableFetchError(FetchError):
    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class BlockedFetchError(FetchError):
    pass


class PermanentFetchError(FetchError):
    pass


class ResponseTooLargeError(PermanentFetchError):
    pass
