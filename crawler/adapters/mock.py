import re
from collections.abc import AsyncIterator

from selectolax.parser import HTMLParser

from crawler.adapters.base import (
    DiscoveredProduct,
    FetchRequest,
    ParsedObservation,
    ParsedVariant,
    SourceManifest,
)
from crawler.contracts.jobs import FetchMode, SourceType


class MockAdapter:
    manifest = SourceManifest(
        source_id="mock-official",
        source_type=SourceType.OFFICIAL_WEBSITE,
        allowed_domains=("example.test",),
        parser_version="mock-1",
        normalizer_version="1",
    )

    async def discover(self) -> AsyncIterator[DiscoveredProduct]:
        yield DiscoveredProduct(
            canonical_url="https://example.test/p/mock-001",
            source_product_id="mock-001",
            fetch_mode=FetchMode.HTTP,
        )

    def build_fetch_request(self, product: DiscoveredProduct) -> FetchRequest:
        return FetchRequest(url=product.canonical_url, fetch_mode=product.fetch_mode)

    def parse(self, content: bytes) -> ParsedObservation:
        title = HTMLParser(content).css_first("title")
        text = title.text(strip=True) if title else ""
        name_match = re.match(r"(?P<name>[^0-9]+)", text)
        name = name_match.group("name").strip() if name_match else "Unknown"
        memory_match = re.search(r"(?P<memory>\d+)\s*GB", text, flags=re.IGNORECASE)
        storage_match = re.search(r"(?P<storage>\d+)\s*TB", text, flags=re.IGNORECASE)
        specifications: dict[str, str] = {}
        if memory_match:
            specifications["memory"] = memory_match.group("memory") + "GB"
        if storage_match:
            specifications["storage"] = storage_match.group("storage") + "TB"
        return ParsedObservation(
            name=name,
            model_number=None,
            variants=(ParsedVariant(source_sku=None, specifications=specifications),),
        )
