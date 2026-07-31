from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from ..adapters.jd.models import Availability, JdOffer

MAX_PRICE_CHANGE = Decimal("0.80")
VALID_PRICE_SCOPES = {"page_display_price", "list_price", "promotion_price"}
RANGES = {"7d": timedelta(days=7), "30d": timedelta(days=30), "90d": timedelta(days=90)}


@dataclass(frozen=True)
class PriceSnapshot:
    id: UUID
    offer_id: UUID
    variant_id: str
    source_id: str
    price: Decimal | None
    currency: str
    availability: Availability
    price_scope: str
    captured_at: datetime
    created_at: datetime
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class PriceChange:
    kind: str
    absolute_change: Decimal | None
    percentage_change: Decimal | None


class PriceHistoryStore:
    def __init__(self) -> None:
        self._snapshots: list[PriceSnapshot] = []

    @property
    def snapshots(self) -> tuple[PriceSnapshot, ...]:
        return tuple(self._snapshots)

    def validate_change(self, old: JdOffer | None, new: JdOffer) -> tuple[bool, str]:
        if new.sale_price is not None and new.sale_price <= 0:
            return False, "price must be greater than zero"
        if new.price_scope not in VALID_PRICE_SCOPES:
            return False, "unknown price scope"
        if getattr(new, "currency", "CNY") != "CNY":
            return False, "currency must be CNY"
        if old and old.sale_price and new.sale_price:
            change = abs(new.sale_price - old.sale_price) / old.sale_price
            if change > MAX_PRICE_CHANGE:
                return False, "price change exceeds 80 percent"
        return True, ""

    def record(self, old: JdOffer | None, new: JdOffer, captured_at: datetime | None = None) -> PriceSnapshot | None:
        captured_at = captured_at or new.observed_at
        source_id = new.source_id or new.store_id
        last = self._last(new.variant_id, source_id)
        changed = old is None or old.sale_price != new.sale_price or old.availability != new.availability or old.price_scope != new.price_scope
        overdue = last is None or captured_at - last.captured_at >= timedelta(hours=24)
        if not (changed or overdue) or not new.variant_id:
            return None
        snapshot = PriceSnapshot(
            id=uuid4(), offer_id=new.offer_id, variant_id=new.variant_id, source_id=source_id,
            price=new.sale_price, currency=getattr(new, "currency", "CNY"), availability=new.availability,
            price_scope=new.price_scope, captured_at=captured_at, created_at=datetime.now(timezone.utc),
            metadata=dict(new.metadata),
        )
        self._snapshots.append(snapshot)
        return snapshot

    def _last(self, variant_id: str | None, source_id: str) -> PriceSnapshot | None:
        matches = [s for s in self._snapshots if s.variant_id == variant_id and s.source_id == source_id]
        return max(matches, key=lambda s: s.captured_at, default=None)

    def history(self, variant_id: str, source_id: str | None = None, range: str = "all") -> dict:
        if range not in (*RANGES, "all"):
            raise ValueError("range must be 7d, 30d, 90d, or all")
        snapshots = [s for s in self._snapshots if s.variant_id == variant_id and (source_id is None or s.source_id == source_id)]
        if range != "all":
            cutoff = datetime.now(timezone.utc) - RANGES[range]
            snapshots = [s for s in snapshots if s.captured_at >= cutoff]
        snapshots.sort(key=lambda s: s.captured_at)
        grouped: dict[str, list[PriceSnapshot]] = {}
        for snapshot in snapshots:
            grouped.setdefault(snapshot.source_id, []).append(snapshot)
        return {"variant_id": variant_id, "currency": "CNY", "series": [
            {"source_id": source, "source_name": source, "points": [
                {"price": _price(point.price), "availability": point.availability.value, "captured_at": point.captured_at}
                for point in points
            ]} for source, points in grouped.items()
        ]}

    def summary(self, variant_id: str, source_id: str | None = None, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        snapshots = [s for s in self._snapshots if s.variant_id == variant_id and (source_id is None or s.source_id == source_id)]
        current = self._last(variant_id, source_id) if source_id else max(snapshots, key=lambda s: s.captured_at, default=None)
        latest_by_source = {
            source: max((s for s in snapshots if s.source_id == source), key=lambda s: s.captured_at)
            for source in {s.source_id for s in snapshots}
        }
        current_prices = [s.price for s in latest_by_source.values() if s.price is not None]
        recent = [s for s in snapshots if s.captured_at >= now - timedelta(days=7) and s.price is not None]
        baseline = min(recent, key=lambda s: s.captured_at) if recent else None
        change = _change(baseline.price, current.price) if baseline and current and current.price is not None else None
        month = [s.price for s in snapshots if s.price is not None and s.captured_at >= now - timedelta(days=30)]
        return {"current_lowest_price": _price(min(current_prices)) if current_prices else None, "lowest_price_30d": _price(min(month)) if month else None,
                "change_7d": _price(change.absolute_change) if change else None, "change_7d_percent": _price(change.percentage_change) if change else None,
                "is_price_stale": current is None or now - current.captured_at > timedelta(hours=24)}


def _price(value: Decimal | None) -> str | None:
    return str(value.quantize(Decimal("0.01"))) if value is not None else None


def _change(old: Decimal, new: Decimal) -> PriceChange:
    absolute = new - old
    percentage = (absolute / old * 100).quantize(Decimal("0.01")) if old else None
    kind = "price_drop" if absolute < 0 else "price_increase" if absolute > 0 else "unchanged"
    return PriceChange(kind, absolute, percentage)


def calculate_price_change(old: Decimal | None, new: Decimal | None) -> PriceChange | None:
    """Return a typed change for API serializers; NULL prices have no delta."""
    if old is None or new is None:
        return None
    return _change(old, new)
