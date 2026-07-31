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
