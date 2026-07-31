from __future__ import annotations

import os
from typing import Any

from celery import Celery  # type: ignore[import-untyped]

from crawler.workers.queues import (
    MAINTENANCE,
    PRODUCT_BROWSER,
    PRODUCT_HTTP,
    QUEUES,
    SOURCE_DEFAULT,
)
from crawler.workers.schedules import build_beat_schedule


def create_celery_app(broker_url: str | None = None, visibility_timeout: int = 7200) -> Celery:
    if visibility_timeout <= 0:
        raise ValueError("visibility_timeout must be positive")
    app = Celery(
        "laptop_crawler",
        broker=broker_url or os.getenv("CRAWLER_REDIS_URL", "redis://localhost:6379/0"),
        include=["crawler.workers.tasks"],
    )
    app.conf.update(
        task_serializer="json",
        accept_content=("json",),
        result_backend=None,
        task_track_started=False,
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        task_default_queue=SOURCE_DEFAULT,
        task_queues=QUEUES,
        broker_transport_options={"visibility_timeout": visibility_timeout},
        result_expires=None,
        beat_schedule=build_beat_schedule(),
        task_routes={
            "crawler.v1.run_source": {"queue": SOURCE_DEFAULT},
            "crawler.v1.run_product_http": {"queue": PRODUCT_HTTP},
            "crawler.v1.run_product_browser": {"queue": PRODUCT_BROWSER},
            "crawler.v1.reconcile_queued": {"queue": MAINTENANCE},
        },
    )
    return app


celery_app = create_celery_app()


def celery_health(app: Celery) -> dict[str, Any]:
    """Return broker configuration without forcing a network call."""

    return {
        "broker": app.conf.broker_url,
        "result_backend": app.conf.result_backend,
        "queues": [queue.name for queue in app.conf.task_queues],
    }
