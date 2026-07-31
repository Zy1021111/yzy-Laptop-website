from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol, runtime_checkable

from crawler.contracts.jobs import FetchMode, SourceType


@dataclass(frozen=True, slots=True)
class SourceManifest:
    source_id: str
    brand: str
    source_type: SourceType
    allowed_domains: tuple[str, ...]
    parser_version: str = "legacy-1"
    normalizer_version: str = "1"
    enabled: bool = True
    crawl_interval_minutes: int = 60
    max_requests_per_minute: int = 20
    max_concurrent_requests: int = 1

    def __post_init__(self) -> None:
        if not self.source_id:
            raise ValueError("source_id must not be empty")
        if not self.allowed_domains or any(not domain for domain in self.allowed_domains):
            raise ValueError("allowed_domains must contain non-empty domains")
        if not self.parser_version or not self.normalizer_version:
            raise ValueError("parser and normalizer versions must not be empty")


class SourceStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    ACTIVE = "active"
    PAUSED = "paused"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class ProductObservation:
    source_id: str
    brand: str
    name: str
    official_url: str
    model_number: str | None = None
    source_sku: str | None = None
    cpu: dict[str, object] | None = None
    gpu: dict[str, object] | None = None
    memory: dict[str, object] | None = None
    storage: dict[str, object] | None = None
    screen: dict[str, object] | None = None
    price_raw: str | None = None
    availability: str | None = None
    image_url: str | None = None
    raw_fields: dict[str, str] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()


class BaseAdapter:
    manifest: SourceManifest

    def discover(self, list_html: str, base_url: str) -> list[str]:
        raise NotImplementedError

    def parse(self, detail_html: str, source_url: str) -> dict[str, object]:
        raise NotImplementedError

    def normalize(self, raw: dict[str, object]) -> ProductObservation:
        raise NotImplementedError


@dataclass(frozen=True, slots=True)
class DiscoveredProduct:
    canonical_url: str
    source_product_id: str
    fetch_mode: FetchMode


@dataclass(frozen=True, slots=True)
class FetchRequest:
    url: str
    fetch_mode: FetchMode = FetchMode.HTTP
    headers: dict[str, str] = field(default_factory=dict)
    wait_for_selector: str | None = None
    max_bytes: int | None = None
    robots_allowed: bool = True


@dataclass(frozen=True, slots=True)
class ParsedOffer:
    price_text: str | None = None
    availability_text: str | None = None


@dataclass(frozen=True, slots=True)
class ParsedVariant:
    source_sku: str | None
    specifications: dict[str, str]
    offers: tuple[ParsedOffer, ...] = ()


@dataclass(frozen=True, slots=True)
class ParsedObservation:
    name: str
    model_number: str | None
    variants: tuple[ParsedVariant, ...]


@runtime_checkable
class SourceAdapter(Protocol):
    manifest: SourceManifest

    def discover(self) -> AsyncIterator[DiscoveredProduct]:
        raise NotImplementedError

    def build_fetch_request(self, product: DiscoveredProduct) -> FetchRequest:
        raise NotImplementedError

    def parse(self, content: bytes) -> ParsedObservation:
        raise NotImplementedError
