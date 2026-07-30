import pytest

from crawler.adapters.mock import MockAdapter


@pytest.mark.asyncio
async def test_mock_adapter_discovers_and_parses_fixture() -> None:
    adapter = MockAdapter()
    products = [item async for item in adapter.discover()]
    assert products[0].source_product_id == "mock-001"
    request = adapter.build_fetch_request(products[0])
    parsed = adapter.parse(b"<html><title>Demo 16GB 1TB</title></html>")
    assert request.fetch_mode.value == "http"
    assert parsed.name == "Demo"


def test_mock_manifest_is_compliant() -> None:
    manifest = MockAdapter().manifest
    assert manifest.source_id == "mock-official"
    assert manifest.allowed_domains == ("example.test",)
