from __future__ import annotations

import hashlib
from html.parser import HTMLParser
from urllib.parse import urljoin

from ..jd_brand_rules import get_rule
from .models import JdCatalogItem, JdStore, VerificationStatus

KEEP_TERMS = ("笔记本", "轻薄本", "游戏本", "商务本", "二合一")
EXCLUDE_TERMS = ("配件", "内存条", "硬盘", "扩展坞", "鼠标", "显示器", "延保", "二手", "服务")


class _CatalogParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("data-product-id") and values.get("data-sku-id"):
            self.items.append({key: value or "" for key, value in values.items()})


def _is_laptop(title: str, brand: str) -> bool:
    lowered = title.lower()
    rule = get_rule(brand)
    return (
        any(term in lowered for term in KEEP_TERMS)
        and not any(term in lowered for term in EXCLUDE_TERMS)
        and any(alias.lower() in lowered for alias in rule.PRODUCT_ALIASES)
    )


def discover_catalog(html: str, store: JdStore) -> list[JdCatalogItem]:
    if store.verification_status is not VerificationStatus.VERIFIED:
        raise RuntimeError(f"JD store is not verified: {store.store_id}")
    parser = _CatalogParser()
    parser.feed(html)
    results: list[JdCatalogItem] = []
    seen: set[tuple[str, str]] = set()
    for item in parser.items:
        title = item.get("data-title", "").strip()
        key = (item["data-product-id"], item["data-sku-id"])
        if key in seen or not _is_laptop(title, store.brand):
            continue
        seen.add(key)
        url = urljoin("https://item.jd.com/", item.get("href", ""))
        page_hash = hashlib.sha256(title.encode("utf-8")).hexdigest()
        results.append(JdCatalogItem(store.store_id, key[0], key[1], title, url, page_hash=page_hash))
    return results
