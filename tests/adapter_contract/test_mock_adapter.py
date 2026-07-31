from pathlib import Path

import pytest

from crawler.adapters.mock import MockAdapter


@pytest.mark.asyncio
async def test_mock_adapter_discovers_and_parses_fixture() -> None:
    adapter = MockAdapter()
    products = [item async for item in adapter.discover()]
    assert products[0].source_product_id == "83XX-32-1TB"
    request = adapter.build_fetch_request(products[0])
    parsed = adapter.parse(
        (
            Path(__file__).parents[2] / "crawler/tests/fixtures/mock_lenovo/xiaoxin-pro-16.html"
        ).read_bytes()
    )
    assert request.fetch_mode.value == "http"
    assert parsed.name == "小新 Pro 16"
    assert parsed.model_number == "83XX"
    assert parsed.variants[0].source_sku == "83XX-32-1TB"


def test_mock_manifest_is_compliant() -> None:
    manifest = MockAdapter().manifest
    assert manifest.source_id == "mock-lenovo-official"
    assert manifest.allowed_domains == ("fixture.local",)
