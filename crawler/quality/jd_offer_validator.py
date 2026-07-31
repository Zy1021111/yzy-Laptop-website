from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from ..adapters.jd.models import JdOffer, MatchStatus, VerificationStatus, JdStore


@dataclass(frozen=True)
class JdOfferValidation:
    is_displayable: bool
    reasons: tuple[str, ...]


def validate_jd_offer(
    offer: JdOffer,
    store: JdStore,
    now: datetime | None = None,
    max_age_hours: int = 24,
) -> JdOfferValidation:
    now = now or datetime.now(timezone.utc)
    reasons: list[str] = []
    if store.verification_status is not VerificationStatus.VERIFIED:
        reasons.append("store is not verified")
    if offer.match_status is not MatchStatus.MATCHED or not offer.variant_id:
        reasons.append("offer is not matched to a product variant")
    if offer.sale_price is None:
        reasons.append("display price is missing")
    if not offer.is_active:
        reasons.append("offer is inactive")
    if offer.observed_at < now - timedelta(hours=max_age_hours):
        reasons.append("price observation is stale")
    return JdOfferValidation(not reasons, tuple(reasons))

