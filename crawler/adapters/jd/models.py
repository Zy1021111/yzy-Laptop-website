from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class VerificationStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Availability(StrEnum):
    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    UNKNOWN = "unknown"


class MatchStatus(StrEnum):
    MATCHED = "matched"
    CANDIDATE = "candidate"
    UNMATCHED = "unmatched"
    CONFLICT = "conflict"


@dataclass
class JdStore:
    store_id: str
    store_name: str
    brand: str
    homepage_url: str
    verification_evidence: str
    verification_status: VerificationStatus = VerificationStatus.PENDING
    verified_at: datetime | None = None
    reviewer: str | None = None


@dataclass(frozen=True)
class JdCatalogItem:
    store_id: str
    product_id: str
    sku_id: str
    title: str
    product_url: str
    discovered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    page_hash: str = ""


@dataclass(frozen=True)
class JdPrice:
    display_price: Decimal | None
    list_price: Decimal | None
    coupon_price: Decimal | None
    installment_price: Decimal | None
    currency: str = "CNY"
    price_scope: str = "page_display_price"


@dataclass(frozen=True)
class JdProductPage:
    platform: str
    store_id: str
    product_id: str
    sku_id: str
    title: str
    product_url: str
    store_name: str
    price: JdPrice
    availability: Availability
    spec_text: dict[str, str]
    images: tuple[str, ...] = ()
    observed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class ExistingVariant:
    product_id: str
    variant_id: str
    brand: str
    model_number: str | None = None
    source_sku: str | None = None
    cpu: str | None = None
    memory: str | None = None
    storage: str | None = None
    screen: str | None = None


@dataclass(frozen=True)
class MatchResult:
    status: MatchStatus
    product_id: str | None = None
    variant_id: str | None = None
    method: str | None = None
    confidence_score: float = 0.0


@dataclass(frozen=True)
class JdOffer:
    platform: str
    store_id: str
    store_name: str
    product_id: str
    sku_id: str
    source_url: str
    sale_price: Decimal | None
    availability: Availability
    match_status: MatchStatus
    variant_id: str | None
    observed_at: datetime
    is_active: bool = False
    offer_id: UUID = field(default_factory=uuid4)
    source_id: str | None = None
    price_scope: str = "page_display_price"
    metadata: dict[str, str] = field(default_factory=dict)
    currency: str = "CNY"
