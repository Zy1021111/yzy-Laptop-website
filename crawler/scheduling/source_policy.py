"""Default per-source queue and retry policy."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourcePolicy:
    source_id: str
    queue_name: str
    request_interval_seconds: int
    max_retries: int = 3
    lock_seconds: int = 1800

    def retry_delay_seconds(self, attempt: int) -> int:
        return min(3600, 2 ** max(0, attempt))


DEFAULT_POLICIES = {
    source_id: SourcePolicy(source_id, f"crawl-source-{source_id.removesuffix('-cn-official')}", interval)
    for source_id, interval in {
        "lenovo-cn-official": 3,
        "asus-cn-official": 3,
        "hp-cn-official": 3,
        "dell-cn-official": 4,
        "acer-cn-official": 3,
        "jd-public-catalog": 5,
    }.items()
}

