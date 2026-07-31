from __future__ import annotations

from datetime import datetime

from .models import JdOffer
from ...pricing.price_history import PriceHistoryStore


class OfferStore:
    """In-memory offers repository with price snapshot semantics."""

    def __init__(self) -> None:
        self._offers: dict[tuple[str, str, str], JdOffer] = {}
        self.price_history = PriceHistoryStore()
        self.warnings: list[str] = []

    def upsert(self, offer: JdOffer, captured_at: datetime | None = None) -> JdOffer:
        key = (offer.store_id, offer.product_id, offer.sku_id)
        current = self._offers.get(key)
        stable_offer = offer if current is None else offer.__class__(
            **{**offer.__dict__, "offer_id": current.offer_id}
        )
        accepted, warning = self.price_history.validate_change(current, stable_offer)
        if not accepted:
            self.warnings.append(warning)
            return current or stable_offer
        self._offers[key] = stable_offer
        self.price_history.record(current, stable_offer, captured_at)
        return stable_offer

    def get(self, store_id: str, product_id: str, sku_id: str) -> JdOffer | None:
        return self._offers.get((store_id, product_id, sku_id))

    def __len__(self) -> int:
        return len(self._offers)

    def history(self, variant_id: str, source_id: str | None = None, range: str = "all") -> dict:
        return self.price_history.history(variant_id, source_id, range)

    def summary(self, variant_id: str, source_id: str | None = None, now: datetime | None = None) -> dict:
        return self.price_history.summary(variant_id, source_id, now)
