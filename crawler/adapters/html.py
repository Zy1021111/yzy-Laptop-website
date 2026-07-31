"""Small stdlib HTML helpers used by fixture-backed adapters."""

from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin


class _FieldParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.fields: dict[str, list[str]] = {}
        self.links: list[str] = []
        self.marked_links: list[str] = []
        self._field_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        field = attributes.get("data-field")
        if field:
            self._field_stack.append(field)
            self.fields.setdefault(field, [])
        if tag == "a":
            href = attributes.get("href")
            if href:
                self.links.append(href)
                if attributes.get("data-product-url"):
                    self.marked_links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if self._field_stack:
            self._field_stack.pop()

    def handle_data(self, data: str) -> None:
        if self._field_stack and data.strip():
            self.fields[self._field_stack[-1]].append(data.strip())


def extract_fields(html: str) -> dict[str, str]:
    parser = _FieldParser()
    parser.feed(html)
    return {key: " ".join(values).strip() for key, values in parser.fields.items()}


def extract_product_urls(html: str, base_url: str) -> list[str]:
    parser = _FieldParser()
    parser.feed(html)
    urls: list[str] = []
    candidates = parser.marked_links or parser.links
    for href in candidates:
        canonical = urljoin(base_url, href).split("#", 1)[0]
        if canonical not in urls:
            urls.append(canonical)
    return urls

