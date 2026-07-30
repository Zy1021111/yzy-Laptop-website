from __future__ import annotations

from collections.abc import Callable
import os
from typing import Any

from celery import Task  # type: ignore[import-untyped]

from crawler.contracts.jobs import ProductJob, SourceJob
from crawler.fetching.errors import RetryableFetchError
from crawler.workers.celery_app import celery_app
from crawler.workers.retry import decide_retry

SourceHandler = Callable[[SourceJob], Any]
ProductHandler = Callable[[ProductJob], Any]
ReconcileHandler = Callable[[], str]
_source_handler: SourceHandler | None = None
_product_handler: ProductHandler | None = None
_reconcile_handler: ReconcileHandler | None = None


def configure_handlers(source: SourceHandler, product: ProductHandler) -> None:
    global _source_handler, _product_handler
    _source_handler = source
    _product_handler = product


def configure_reconciler(handler: ReconcileHandler) -> None:
    global _reconcile_handler
    _reconcile_handler = handler


class ClassifiedTask(Task):  # type: ignore[misc]
    autoretry_for: tuple[type[Exception], ...] = ()
    max_retries = 3

    def retry_classified(self, error: Exception) -> Any:
        decision = decide_retry(error, self.request.retries, self.max_retries)
        if decision.retryable:
            raise self.retry(exc=error, countdown=decision.countdown_seconds)
        raise error


def _run_source(payload: dict[str, Any]) -> Any:
    job = SourceJob.model_validate(payload)
    if _source_handler is not None:
        return _source_handler(job)
    # The first integration run deliberately uses a deterministic local fixture.
    import httpx
    from crawler.adapters.mock import MockAdapter

    parsed = MockAdapter().parse(b"<html><title>ThinkBook 14 Preview 32 GB 1 TB</title></html>")
    api_url = os.getenv("CRAWLER_API_BASE_URL", "http://localhost:8000").rstrip("/")
    token = os.getenv("CRAWLER_API_TOKEN", "replace-me")
    response = httpx.post(
        f"{api_url}/api/v1/internal/crawl-observations",
        headers={"X-API-Key": token},
        json={
            "job_id": job.job_id,
            "source_id": job.source_id,
            "source_product_id": "mock-001",
            "source_url": "https://example.test/p/mock-001",
            "slug": "thinkbook-14-preview",
            "name": parsed.name or "ThinkBook 14 Preview",
            "model_number": "MOCK-001",
            "category": "business",
            "variant_name": "32GB / 1TB",
            "memory_gb": 32,
            "storage_gb": 1024,
            "fingerprint": "preview-001",
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def _run_product(payload: dict[str, Any]) -> Any:
    if _product_handler is None:
        raise RuntimeError("product handler is not configured")
    return _product_handler(ProductJob.model_validate(payload))


@celery_app.task(bind=True, base=ClassifiedTask, name="crawler.v1.run_source")  # type: ignore[untyped-decorator]
def run_source(self: ClassifiedTask, payload: dict[str, Any]) -> Any:
    try:
        return _run_source(payload)
    except RetryableFetchError as error:
        return self.retry_classified(error)


@celery_app.task(bind=True, base=ClassifiedTask, name="crawler.v1.run_product_http")  # type: ignore[untyped-decorator]
def run_product_http(self: ClassifiedTask, payload: dict[str, Any]) -> Any:
    try:
        return _run_product(payload)
    except RetryableFetchError as error:
        return self.retry_classified(error)


@celery_app.task(bind=True, base=ClassifiedTask, name="crawler.v1.run_product_browser")  # type: ignore[untyped-decorator]
def run_product_browser(self: ClassifiedTask, payload: dict[str, Any]) -> Any:
    try:
        return _run_product(payload)
    except RetryableFetchError as error:
        return self.retry_classified(error)


@celery_app.task(name="crawler.v1.reconcile_queued")  # type: ignore[untyped-decorator]
def reconcile_queued() -> str:
    """The API/database reconciler is injected by the service process."""

    if _reconcile_handler is None:
        raise RuntimeError("reconcile handler is not configured")
    return _reconcile_handler()
