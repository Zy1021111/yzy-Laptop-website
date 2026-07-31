"""Independent source lifecycle registry."""

from __future__ import annotations

from dataclasses import dataclass

from ..adapters.base import SourceManifest, SourceStatus


@dataclass
class SourceRecord:
    manifest: SourceManifest
    status: SourceStatus = SourceStatus.PENDING_REVIEW
    pause_reason: str | None = None


class SourceRegistry:
    def __init__(self, manifests: list[SourceManifest] | None = None) -> None:
        self._records: dict[str, SourceRecord] = {}
        for manifest in manifests or []:
            self.add(manifest)

    def add(self, manifest: SourceManifest) -> None:
        if manifest.source_id in self._records:
            raise ValueError(f"source already registered: {manifest.source_id}")
        self._records[manifest.source_id] = SourceRecord(manifest)

    def get(self, source_id: str) -> SourceRecord:
        return self._records[source_id]

    def pause(self, source_id: str, reason: str, blocked: bool = False) -> None:
        record = self.get(source_id)
        record.status = SourceStatus.BLOCKED if blocked else SourceStatus.PAUSED
        record.pause_reason = reason

    def activate(self, source_id: str) -> None:
        record = self.get(source_id)
        record.status = SourceStatus.ACTIVE
        record.pause_reason = None

    def source_ids(self) -> tuple[str, ...]:
        return tuple(self._records)

