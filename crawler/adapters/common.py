"""Shared mechanics; brand packages still own selectors and adapters."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from .base import ProductObservation, SourceManifest
from .html import extract_fields, extract_product_urls
from ..quality.normalizer import normalize_observation


def discover_urls(
    list_html: str, base_url: str, manifest: SourceManifest
) -> list[str]:
    allowed = tuple(domain.lower() for domain in manifest.allowed_domains)
    return [
        url
        for url in extract_product_urls(list_html, base_url)
        if (urlparse(url).hostname or "").lower().endswith(allowed)
    ]


def parse_fields(
    detail_html: str,
    source_url: str,
    manifest: SourceManifest,
    selectors: dict[str, str],
) -> dict[str, Any]:
    fields = extract_fields(detail_html)
    raw = {key: fields.get(selector, "") for key, selector in selectors.items()}
    raw.update({"source_id": manifest.source_id, "brand": manifest.brand, "official_url": source_url})
    raw["raw_fields"] = fields
    return raw


def normalize_fields(raw: dict[str, Any], manifest: SourceManifest) -> ProductObservation:
    return normalize_observation(raw, manifest)

