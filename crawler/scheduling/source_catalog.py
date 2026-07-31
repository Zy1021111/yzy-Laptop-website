from __future__ import annotations

from dataclasses import dataclass

from crawler.contracts.jobs import FetchMode, SourceType


@dataclass(frozen=True, slots=True)
class SourceCatalogEntry:
    source_id: str
    brand: str
    source_type: SourceType
    landing_url: str
    allowed_domains: tuple[str, ...]
    fetch_mode: FetchMode = FetchMode.HTTP
    request_interval_seconds: int = 4


def default_source_catalog() -> tuple[SourceCatalogEntry, ...]:
    return (
        SourceCatalogEntry(
            "lenovo-cn-official",
            "Lenovo",
            SourceType.OFFICIAL_WEBSITE,
            "https://www.lenovo.com.cn/",
            ("lenovo.com.cn",),
            request_interval_seconds=4,
        ),
        SourceCatalogEntry(
            "asus-cn-official",
            "ASUS",
            SourceType.OFFICIAL_WEBSITE,
            "https://www.asus.com.cn/laptops/",
            ("asus.com.cn",),
            request_interval_seconds=4,
        ),
        SourceCatalogEntry(
            "hp-cn-official",
            "HP",
            SourceType.OFFICIAL_WEBSITE,
            "https://www.hp.com/cn-zh/shop/laptops-tablets/personal-laptops.html",
            ("hp.com",),
            request_interval_seconds=5,
        ),
        SourceCatalogEntry(
            "dell-cn-official",
            "Dell",
            SourceType.OFFICIAL_WEBSITE,
            "https://www.dell.com/zh-cn/shop/laptops-2-in-1-pcs/scr/laptops",
            ("dell.com",),
            request_interval_seconds=5,
        ),
        SourceCatalogEntry(
            "acer-cn-official",
            "Acer",
            SourceType.OFFICIAL_WEBSITE,
            "https://www.acer.com.cn/laptops",
            ("acer.com.cn",),
            request_interval_seconds=4,
        ),
        SourceCatalogEntry(
            "jd-public-catalog",
            "JD",
            SourceType.OFFICIAL_STORE,
            "https://list.jd.com/list.html?cat=670,671,672",
            ("jd.com",),
            request_interval_seconds=5,
        ),
    )
