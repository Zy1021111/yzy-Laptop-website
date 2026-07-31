"""Source-aware task payload builder; Celery integration can consume this DTO."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from uuid import uuid4

from ..adapters.base import SourceStatus
from .source_policy import DEFAULT_POLICIES, SourcePolicy
from .source_registry import SourceRegistry


@dataclass(frozen=True)
class CrawlTask:
    job_id: str
    source_id: str
    mode: str = "incremental"
    schema_version: int = 1

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


class SourceScheduler:
    def __init__(self, registry: SourceRegistry, policies: dict[str, SourcePolicy] | None = None) -> None:
        self.registry = registry
        self.policies = policies or DEFAULT_POLICIES

    def queue_name(self, source_id: str) -> str:
        return self.policies[source_id].queue_name

    def create_task(self, source_id: str, mode: str = "incremental") -> CrawlTask:
        record = self.registry.get(source_id)
        if record.status is not SourceStatus.ACTIVE:
            raise RuntimeError(f"source is not active: {source_id} ({record.status})")
        return CrawlTask(str(uuid4()), source_id, mode)

