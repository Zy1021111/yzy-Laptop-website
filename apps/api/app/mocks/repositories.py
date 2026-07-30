from datetime import UTC, datetime
from typing import Final

from app.schemas.brand import BrandSummary
from app.schemas.laptop import LaptopDetail, LaptopSummary

DEMO_BRAND: Final = BrandSummary(id="brand-1", name="联想", slug="lenovo")
DEMO_LAPTOP: Final = LaptopDetail(
    id="product-1",
    slug="demo-laptop",
    name="Demo Laptop",
    brand=DEMO_BRAND,
    category="轻薄本",
    status="published",
    image_urls=[],
    variants=[],
    updated_at=datetime(2026, 7, 29, 4, 0, tzinfo=UTC),
)


class MockCatalogRepository:
    async def list_laptops(
        self, *, page: int, page_size: int, q: str | None, sort: str
    ) -> tuple[list[LaptopSummary], int]:
        if q and q.lower() not in DEMO_LAPTOP.name.lower():
            return [], 0
        return [DEMO_LAPTOP], 1

    async def get_laptop(self, slug: str) -> LaptopDetail | None:
        return DEMO_LAPTOP if slug == DEMO_LAPTOP.slug else None

    async def list_brands(self) -> list[BrandSummary]:
        return [DEMO_BRAND]
