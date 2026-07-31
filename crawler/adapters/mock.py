import json
from collections.abc import AsyncIterator

from selectolax.parser import HTMLParser

from crawler.adapters.base import (
    DiscoveredProduct,
    FetchRequest,
    ParsedObservation,
    ParsedOffer,
    ParsedVariant,
    SourceManifest,
)
from crawler.contracts.jobs import FetchMode, SourceType


class MockAdapter:
    manifest = SourceManifest(
        source_id="mock-lenovo-official",
        brand="Lenovo",
        source_type=SourceType.OFFICIAL_WEBSITE,
        allowed_domains=("fixture.local",),
        parser_version="mock-1",
        normalizer_version="1",
    )

    async def discover(self) -> AsyncIterator[DiscoveredProduct]:
        yield DiscoveredProduct(
            canonical_url="https://fixture.local/lenovo/xiaoxin-pro-16",
            source_product_id="83XX-32-1TB",
            fetch_mode=FetchMode.HTTP,
        )

    def build_fetch_request(self, product: DiscoveredProduct) -> FetchRequest:
        return FetchRequest(url=product.canonical_url, fetch_mode=product.fetch_mode)

    def parse(self, content: bytes) -> ParsedObservation:
        document = HTMLParser(content)
        node = document.css_first("script#product-data")
        if node is None:
            raise ValueError("mock fixture is missing product-data")
        data = json.loads(node.text())
        specifications = {
            key: str(value)
            for key, value in data["variant"].items()
            if key != "source_sku" and value is not None
        }
        return ParsedObservation(
            name=data["product"]["name"],
            model_number=data["product"]["model_number"],
            variants=(
                ParsedVariant(
                    source_sku=data["variant"]["source_sku"],
                    specifications=specifications,
                    offers=(
                        ParsedOffer(
                            price_text=str(data["offer"]["sale_price"]),
                            availability_text=data["offer"]["availability"],
                        ),
                    ),
                ),
            ),
        )
