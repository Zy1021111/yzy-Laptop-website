import pytest

from crawler.adapters.mock import MockAdapter
from crawler.adapters.registry import AdapterRegistry


def test_registry_rejects_duplicate_source_id() -> None:
    registry = AdapterRegistry()
    registry.register(MockAdapter())
    with pytest.raises(ValueError, match="duplicate source_id"):
        registry.register(MockAdapter())


def test_registry_returns_only_enabled_adapters() -> None:
    registry = AdapterRegistry()
    adapter = MockAdapter()
    registry.register(adapter)
    assert registry.get("mock-lenovo-official") is adapter
    assert [item.manifest.source_id for item in registry.enabled()] == ["mock-lenovo-official"]
def test_default_source_catalog_contains_official_sites_and_jd():
    from crawler.scheduling.source_catalog import default_source_catalog

    ids = {entry.source_id for entry in default_source_catalog()}
    assert {
        "lenovo-cn-official",
        "asus-cn-official",
        "hp-cn-official",
        "dell-cn-official",
        "acer-cn-official",
        "jd-public-catalog",
    } <= ids
