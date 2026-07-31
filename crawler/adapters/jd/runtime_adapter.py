from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin

from crawler.adapters.base import ProductObservation
from crawler.adapters.common import normalize_fields

from .manifest import JD_MANIFEST


class _ListingParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        title = values.get("data-title") or values.get("title") or ""
        href = values.get("href") or ""
        if href and title and any(term in title.lower() for term in ("笔记本", "游戏本", "轻薄本", "laptop")):
            self.items.append((title.strip(), href))


class JdRuntimeAdapter:
    manifest = JD_MANIFEST

    def discover(self, list_html: str, base_url: str) -> list[str]:
        parser = _ListingParser()
        parser.feed(list_html)
        urls: list[str] = []
        for _, href in parser.items:
            url = urljoin(base_url, href).split("#", 1)[0]
            if (url.startswith("https://item.jd.com/") or url.startswith("https://mall.jd.com/")) and url not in urls:
                urls.append(url)
        return urls

    def parse(self, detail_html: str, source_url: str) -> dict[str, object]:
        from crawler.adapters.html import extract_fields

        fields = extract_fields(detail_html)
        return {
            "name": fields.get("title", ""),
            "model_number": fields.get("model-number", ""),
            "source_sku": fields.get("source-sku", ""),
            "cpu": fields.get("cpu", ""),
            "memory": fields.get("memory", ""),
            "storage": fields.get("storage", ""),
            "screen": fields.get("screen", ""),
            "price": fields.get("display-price", ""),
            "availability": fields.get("availability", ""),
            "official_url": source_url,
            "raw_fields": fields,
        }

    def normalize(self, raw: dict[str, object]) -> ProductObservation:
        normalized = normalize_fields(raw, JD_MANIFEST)
        if normalized.brand == "JD":
            return ProductObservation(
                source_id=normalized.source_id,
                brand="JD",
                name=normalized.name,
                official_url=normalized.official_url,
                model_number=normalized.model_number,
                source_sku=normalized.source_sku,
                cpu=normalized.cpu,
                gpu=normalized.gpu,
                memory=normalized.memory,
                storage=normalized.storage,
                screen=normalized.screen,
                price_raw=normalized.price_raw,
                availability=normalized.availability,
                image_url=normalized.image_url,
                raw_fields=normalized.raw_fields,
                warnings=normalized.warnings,
            )
        return normalized
