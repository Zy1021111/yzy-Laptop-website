from crawler.adapters.base import SourceAdapter


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, SourceAdapter] = {}

    def register(self, adapter: SourceAdapter) -> None:
        source_id = adapter.manifest.source_id
        if source_id in self._adapters:
            raise ValueError(f"duplicate source_id: {source_id}")
        self._adapters[source_id] = adapter

    def get(self, source_id: str) -> SourceAdapter:
        try:
            return self._adapters[source_id]
        except KeyError as exc:
            raise KeyError(f"unknown source_id: {source_id}") from exc

    def enabled(self) -> tuple[SourceAdapter, ...]:
        return tuple(adapter for adapter in self._adapters.values() if adapter.manifest.enabled)

    def source_ids(self) -> tuple[str, ...]:
        return tuple(self._adapters)


def build_default_registry() -> AdapterRegistry:
    from crawler.adapters.acer_cn import AcerCnAdapter
    from crawler.adapters.asus_cn import AsusCnAdapter
    from crawler.adapters.dell_cn import DellCnAdapter
    from crawler.adapters.hp_cn import HpCnAdapter
    from crawler.adapters.lenovo_cn import LenovoCnAdapter

    registry = AdapterRegistry()
    for adapter in (LenovoCnAdapter(), AsusCnAdapter(), HpCnAdapter(), DellCnAdapter(), AcerCnAdapter()):
        registry.register(adapter)  # type: ignore[arg-type]
    return registry
