"""Deterministic conversion from source text to the shared product schema."""

from __future__ import annotations

import re
from typing import Any

from ..adapters.base import ProductObservation, SourceManifest

_MEMORY_RE = re.compile(r"(?P<gb>\d+(?:\.\d+)?)\s*(?:G|GB)", re.I)
_STORAGE_RE = re.compile(r"(?P<tb>\d+(?:\.\d+)?)\s*TB|(?P<gb>\d+(?:\.\d+)?)\s*GB", re.I)
_SCREEN_RE = re.compile(r"(?P<size>\d+(?:\.\d+)?)\s*(?:英寸|inch|\")", re.I)
_RESOLUTION_RE = re.compile(r"\b(\d{3,5}\s*[x×]\s*\d{3,5})\b", re.I)
_REFRESH_RE = re.compile(r"(\d{2,3})\s*Hz", re.I)


def _raw_text(value: Any) -> str:
    return str(value or "").strip()


def _component(text: str, known_brands: tuple[str, ...]) -> dict[str, Any] | None:
    text = _raw_text(text)
    if not text:
        return None
    brand = next((item for item in known_brands if item.lower() in text.lower()), None)
    model = text
    if brand:
        model = text[text.lower().find(brand.lower()) + len(brand) :].strip(" :-")
    return {"brand": brand, "model": model or None, "raw_text": text}


def _memory(text: str) -> dict[str, Any] | None:
    text = _raw_text(text)
    if not text:
        return None
    match = _MEMORY_RE.search(text)
    result: dict[str, Any] = {"memory_gb": float(match.group("gb")) if match else None,
                              "memory_type": None, "raw_text": text}
    for memory_type in ("LPDDR5X", "LPDDR5", "DDR5", "DDR4"):
        if memory_type.lower() in text.lower():
            result["memory_type"] = memory_type
            break
    return result


def _storage(text: str) -> dict[str, Any] | None:
    text = _raw_text(text)
    if not text:
        return None
    match = _STORAGE_RE.search(text)
    size_gb = None
    if match:
        size_gb = float(match.group("tb")) * 1024 if match.group("tb") else float(match.group("gb"))
    storage_type = "SSD" if "ssd" in text.lower() else None
    return {"storage_gb": size_gb, "storage_type": storage_type, "raw_text": text}


def _screen(text: str) -> dict[str, Any] | None:
    text = _raw_text(text)
    if not text:
        return None
    size_match = _SCREEN_RE.search(text)
    resolution_match = _RESOLUTION_RE.search(text)
    refresh_match = _REFRESH_RE.search(text)
    return {
        "size_inch": float(size_match.group("size")) if size_match else None,
        "resolution": resolution_match.group(1).replace(" ", "") if resolution_match else None,
        "refresh_rate_hz": int(refresh_match.group(1)) if refresh_match else None,
        "panel_type": "OLED" if "oled" in text.lower() else None,
        "raw_text": text,
    }


def normalize_observation(raw: dict[str, Any], manifest: SourceManifest) -> ProductObservation:
    warnings: list[str] = []
    fields = dict(raw.get("raw_fields", {}))
    name = _raw_text(raw.get("name"))
    if not name:
        warnings.append("missing product name")
    model_number = _raw_text(raw.get("model_number")) or None
    if not model_number:
        warnings.append("missing model number")
    if not _raw_text(raw.get("price")) and not _raw_text(raw.get("availability")):
        warnings.append("missing price or availability")
    memory = _memory(raw.get("memory"))
    storage = _storage(raw.get("storage"))
    screen = _screen(raw.get("screen"))
    return ProductObservation(
        source_id=manifest.source_id,
        brand=manifest.brand,
        name=name,
        official_url=_raw_text(raw.get("official_url")),
        model_number=model_number,
        source_sku=_raw_text(raw.get("source_sku")) or None,
        cpu=_component(_raw_text(raw.get("cpu")), ("Intel", "AMD", "Apple", "Qualcomm")),
        gpu=_component(_raw_text(raw.get("gpu")), ("NVIDIA", "AMD", "Intel")),
        memory=memory,
        storage=storage,
        screen=screen,
        price_raw=_raw_text(raw.get("price")) or None,
        availability=_raw_text(raw.get("availability")) or None,
        image_url=_raw_text(raw.get("image_url")) or None,
        raw_fields=fields,
        warnings=tuple(warnings),
    )

