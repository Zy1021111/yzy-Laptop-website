from datetime import UTC, datetime

from crawler.contracts.jobs import CrawlMode, FetchMode, ProductJob, SourceJob
from crawler.workers.enqueue import TaskPublisher


class FakeCelery:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def send_task(self, name: str, **kwargs: object) -> None:
        self.calls.append({"name": name, **kwargs})


def test_publisher_routes_source_and_product_jobs() -> None:
    celery = FakeCelery()
    publisher = TaskPublisher(celery)
    source = SourceJob(
        job_id="job-1",
        source_id="source-1",
        mode=CrawlMode.FULL,
        requested_at=datetime.now(UTC),
    )
    product = ProductJob(
        job_id="job-1",
        task_id="task-1",
        source_id="source-1",
        canonical_url="https://example.com/p/1",
        source_product_id="p-1",
        fetch_mode=FetchMode.BROWSER,
    )
    assert publisher.source(source).queue == "crawl-source-low"
    assert publisher.product(product).queue == "crawl-product-browser"
    assert celery.calls[0]["task_id"] == "job-1"
    assert celery.calls[1]["task_id"] == "task-1"
