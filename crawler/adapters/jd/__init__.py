"""JD platform adapter: one parser shared by all approved brand stores."""

from .catalog_discovery import discover_catalog
from .manifest import JD_MANIFEST
from .models import JdOffer, JdProductPage, JdStore, MatchResult
from .product_matcher import match_product
from .product_parser import parse_product
from .store_validator import StoreValidationResult, validate_store


class JdPlatformAdapter:
    manifest = JD_MANIFEST

    def validate_store(self, store: JdStore, html: str) -> StoreValidationResult:
        return validate_store(store, html)

    def discover(self, html: str, store: JdStore) -> list:
        return discover_catalog(html, store)

    def parse(self, html: str, product_url: str) -> JdProductPage:
        return parse_product(html, product_url)

    def match(self, product: JdProductPage, variants: list) -> MatchResult:
        return match_product(product, variants)

    def normalize_offer(self, product: JdProductPage, match: MatchResult) -> JdOffer:
        from .normalizer import normalize_offer

        return normalize_offer(product, match)


__all__ = ["JdPlatformAdapter", "JD_MANIFEST"]

