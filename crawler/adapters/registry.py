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
