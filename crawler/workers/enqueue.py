from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from crawler.contracts.jobs import CrawlMode, FetchMode, ProductJob, SourceJob
from crawler.workers.queues import SOURCE_DEFAULT, SOURCE_HIGH, SOURCE_LOW


@dataclass(frozen=True, slots=True)
class EnqueueReceipt:
    task_id: str
    queue: str


class TaskPublisher:
    """Service-neutral publisher used by FastAPI after its DB transaction commits."""

    def __init__(self, celery: Any) -> None:
        self._celery = celery

    def source(self, job: SourceJob, *, high_priority: bool = False) -> EnqueueReceipt:
        if high_priority:
            queue = SOURCE_HIGH
        elif job.mode is CrawlMode.FULL:
            queue = SOURCE_LOW
        else:
            queue = SOURCE_DEFAULT
        self._celery.send_task(
            "crawler.v1.run_source",
            args=[job.model_dump(mode="json")],
            task_id=job.job_id,
            queue=queue,
        )
        return EnqueueReceipt(job.job_id, queue)

    def product(self, job: ProductJob) -> EnqueueReceipt:
        is_http = job.fetch_mode is FetchMode.HTTP
        queue = "crawl-product-http" if is_http else "crawl-product-browser"
        task_name = "crawler.v1.run_product_http" if is_http else "crawler.v1.run_product_browser"
        self._celery.send_task(
            task_name,
            args=[job.model_dump(mode="json")],
            task_id=job.task_id,
            queue=queue,
        )
        return EnqueueReceipt(job.task_id, queue)
