"""Source health metrics and automatic pause decisions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class SourceHealth:
    source_id: str
    last_success_at: datetime | None = None
    last_failure_at: datetime | None = None
    consecutive_failures: int = 0
    last_discovered_count: int = 0
    last_new_count: int = 0
    parse_success_rate: float = 1.0
    rate_limit_state: str = "normal"
    pause_reason: str | None = None


class SourceHealthStore:
    def __init__(self) -> None:
        self._health: dict[str, SourceHealth] = {}

    def get(self, source_id: str) -> SourceHealth:
        return self._health.setdefault(source_id, SourceHealth(source_id))

    def record_success(self, source_id: str, discovered: int, new: int, parse_success_rate: float) -> None:
        health = self.get(source_id)
        health.last_success_at = datetime.now(timezone.utc)
        health.consecutive_failures = 0
        health.last_discovered_count = discovered
        health.last_new_count = new
        health.parse_success_rate = parse_success_rate
        health.rate_limit_state = "normal"
        if parse_success_rate < 0.70:
            health.pause_reason = "parse success rate below 70%"

    def record_failure(self, source_id: str, status_code: int | None = None, reason: str = "task failed") -> bool:
        health = self.get(source_id)
        health.last_failure_at = datetime.now(timezone.utc)
        health.consecutive_failures += 1
        if status_code in (403, 429):
            health.rate_limit_state = str(status_code)
            health.pause_reason = f"HTTP {status_code} requires manual review"
        elif health.consecutive_failures >= 3:
            health.pause_reason = reason
        return self.should_pause(source_id)

    def should_pause(self, source_id: str) -> bool:
        health = self.get(source_id)
        return bool(
            health.consecutive_failures >= 3
            or health.pause_reason
            or health.rate_limit_state in {"403", "429"}
            or health.parse_success_rate < 0.70
        )

