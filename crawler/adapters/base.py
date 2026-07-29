from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from crawler.contracts.jobs import FetchMode, SourceType


@dataclass(frozen=True, slots=True)
class SourceManifest:
    source_id: str
    source_type: SourceType
    allowed_domains: tuple[str, ...]
    parser_version: str
    normalizer_version: str
    enabled: bool = True

    def __post_init__(self) -> None:
        if not self.source_id:
            raise ValueError("source_id must not be empty")
        if not self.allowed_domains or any(not domain for domain in self.allowed_domains):
            raise ValueError("allowed_domains must contain non-empty domains")
        if not self.parser_version or not self.normalizer_version:
            raise ValueError("parser and normalizer versions must not be empty")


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
