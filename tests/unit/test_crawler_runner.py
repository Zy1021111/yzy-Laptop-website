from dataclasses import dataclass

import httpx

from crawler.adapters.base import ProductObservation, SourceManifest
from crawler.contracts.jobs import SourceType
from crawler.runtime.runner import CrawlerRunner
from crawler.scheduling.source_catalog import SourceCatalogEntry


@dataclass
class FakeAdapter:
    manifest: SourceManifest = SourceManifest(
        source_id="fake-source",
        brand="Lenovo",
        source_type=SourceType.OFFICIAL_WEBSITE,
        allowed_domains=("example.test",),
    )

    def discover(self, list_html: str, base_url: str) -> list[str]:
        assert "listing" in list_html
        return [f"{base_url}/product-1"]

    def parse(self, detail_html: str, source_url: str) -> dict[str, object]:
        assert "detail" in detail_html
        return {"name": "Demo Laptop", "model_number": "M1", "official_url": source_url, "memory": "16GB", "price": "5999"}

    def normalize(self, raw: dict[str, object]) -> ProductObservation:
        return ProductObservation(
            source_id=self.manifest.source_id,
            brand=self.manifest.brand,
            name=str(raw["name"]),
            official_url=str(raw["official_url"]),
            model_number=str(raw["model_number"]),
            memory={"memory_gb": 16},
            price_raw=str(raw["price"]),
        )


async def test_runner_fetches_robots_listing_and_one_detail():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if request.url.path == "/listing":
            return httpx.Response(200, text="listing", headers={"content-type": "text/html"})
        if request.url.path == "/listing/product-1":
            return httpx.Response(200, text="detail", headers={"content-type": "text/html"})
        return httpx.Response(404)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True)
    entry = SourceCatalogEntry(
        "fake-source", "Lenovo", SourceType.OFFICIAL_WEBSITE, "https://example.test/listing", ("example.test",), request_interval_seconds=0
    )
    try:
        report = await CrawlerRunner(client=client).run_source(entry, FakeAdapter(), max_products=10, max_details=3)
    finally:
        await client.aclose()
    assert report.discovered_count == 1
    assert report.parsed_count == 1
    assert report.observations[0].name == "Demo Laptop"
