from __future__ import annotations

from ..html import extract_fields
from .models import Availability, JdProductPage
from .price_parser import parse_prices


def _availability(value: str) -> Availability:
    if value in {"有货", "现货", "in_stock"}:
        return Availability.IN_STOCK
    if value in {"无货", "售罄", "out_of_stock"}:
        return Availability.OUT_OF_STOCK
    return Availability.UNKNOWN


def parse_product(html: str, product_url: str) -> JdProductPage:
    fields = extract_fields(html)
    images = tuple(item.strip() for item in fields.get("images", "").split(",") if item.strip())
    spec_keys = ("model-number", "source-sku", "cpu", "memory", "storage", "screen")
    specs = {key: fields.get(f"spec-{key}", "") for key in spec_keys}
    return JdProductPage(
        platform="jd",
        store_id=fields.get("store-id", ""),
        product_id=fields.get("product-id", ""),
        sku_id=fields.get("sku-id", ""),
        title=fields.get("title", ""),
        product_url=product_url,
        store_name=fields.get("store-name", ""),
        price=parse_prices(fields),
        availability=_availability(fields.get("availability", "")),
        spec_text=specs,
        images=images,
    )

